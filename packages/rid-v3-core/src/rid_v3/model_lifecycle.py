"""Data-only native model export, reconstruction, validation, and inference bundles.

The format is canonical JSON with bounded RIDT tensor payloads and SHA-256
integrity checks. It never imports classes from serialized input or uses pickle.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import math
import re
from dataclasses import dataclass
from typing import Mapping

from .autograd import no_grad
from .nn import Linear, Module, ReLU, Sequential, Tanh
from .serialization import deserialize_tensor, serialize_tensor
from .tensor import Tensor, TensorEngine
from .training_system import DataLoader, TensorDataset

MODEL_FORMAT = "RIDV3-MODEL-1"
BUNDLE_FORMAT = "RIDV3-INFERENCE-1"
MAX_MODEL_BYTES = 64 * 1024 * 1024
MAX_METADATA_BYTES = 64 * 1024
_VERSION = re.compile(r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)(?:-[0-9A-Za-z.-]+)?$")


class ModelFormatError(ValueError):
    """Invalid, incompatible, or corrupted native model artifact."""


@dataclass(frozen=True)
class ModelMetadata:
    name: str
    version: str
    description: str = ""
    attributes: Mapping[str, str] | None = None

    def __post_init__(self):
        if not isinstance(self.name, str) or not self.name.strip() or len(self.name) > 256:
            raise ValueError("model name must be a non-empty string of at most 256 characters")
        if not isinstance(self.version, str) or not _VERSION.fullmatch(self.version):
            raise ValueError("model version must use semantic major.minor.patch notation")
        if not isinstance(self.description, str) or len(self.description) > 4096:
            raise ValueError("model description must be a string of at most 4096 characters")
        attrs = dict(self.attributes or {})
        if len(attrs) > 128 or any(
            not isinstance(k, str) or not k or len(k) > 128
            or not isinstance(v, str) or len(v) > 1024 for k, v in attrs.items()
        ):
            raise ValueError("model attributes must be at most 128 bounded string pairs")
        object.__setattr__(self, "attributes", attrs)


def _canonical(value) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode("utf-8")


def _no_duplicate_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ModelFormatError("duplicate JSON object key")
        result[key] = value
    return result


def _parse(data: bytes) -> dict:
    if not isinstance(data, bytes) or len(data) > MAX_MODEL_BYTES:
        raise ModelFormatError("model artifact must be bytes no larger than 64 MiB")
    try:
        result = json.loads(data.decode("utf-8"), object_pairs_hook=_no_duplicate_pairs,
                            parse_constant=lambda _: (_ for _ in ()).throw(
                                ModelFormatError("non-finite JSON number")))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ModelFormatError("invalid model artifact encoding") from exc
    if not isinstance(result, dict):
        raise ModelFormatError("model artifact root must be an object")
    return result


def _validate_integrity_key(integrity_key: bytes | None) -> None:
    if integrity_key is not None and (
        not isinstance(integrity_key, bytes) or len(integrity_key) < 32
    ):
        raise ValueError("integrity_key must contain at least 32 bytes")


def _verified_model_payload(envelope: dict, integrity_key: bytes | None) -> dict:
    _validate_integrity_key(integrity_key)
    if not isinstance(envelope, dict) or not isinstance(envelope.get("payload"), dict):
        raise ModelFormatError("invalid model artifact envelope")
    required = {"payload", "sha256"}
    signed = required | {"hmac_sha256"}
    if set(envelope) not in (required, signed):
        raise ModelFormatError("invalid model artifact envelope fields")
    if ("hmac_sha256" in envelope) != (integrity_key is not None):
        raise ModelFormatError("model artifact integrity key presence mismatch")
    payload = envelope["payload"]
    digest = hashlib.sha256(_canonical(payload)).hexdigest()
    if not isinstance(envelope["sha256"], str) or not hmac.compare_digest(
        digest, envelope["sha256"]
    ):
        raise ModelFormatError("model artifact integrity check failed")
    if integrity_key is not None:
        expected = hmac.new(integrity_key, _canonical(payload), hashlib.sha256).hexdigest()
        if not isinstance(envelope["hmac_sha256"], str) or not hmac.compare_digest(
            expected, envelope["hmac_sha256"]
        ):
            raise ModelFormatError("model artifact HMAC authentication failed")
    return payload


def architecture_config(model: Module) -> dict:
    """Return a reconstructable allow-listed architecture description."""
    if isinstance(model, Linear):
        return {"type": "Linear", "in_features": model.weight.tensor.shape[1],
                "out_features": model.weight.tensor.shape[0], "bias": model.bias is not None}
    if isinstance(model, ReLU):
        return {"type": "ReLU"}
    if isinstance(model, Tanh):
        return {"type": "Tanh"}
    if isinstance(model, Sequential):
        return {"type": "Sequential",
                "layers": [architecture_config(layer) for layer in model.layers]}
    raise TypeError(
        f"architecture export is not registered for {type(model).__name__}; "
        "use a supported native module or provide a future explicit architecture adapter"
    )


def _preflight_architecture(config: Mapping, engine: TensorEngine) -> None:
    """Bound architecture complexity and memory before Linear allocates Python lists."""
    totals = {"modules": 0, "parameters": 0}

    def visit(node: Mapping, depth: int) -> None:
        if depth > 64:
            raise ModelFormatError("model architecture nesting exceeds 64 levels")
        if not isinstance(node, Mapping):
            raise ModelFormatError("architecture nodes must be mappings")
        totals["modules"] += 1
        if totals["modules"] > 10_000:
            raise ModelFormatError("model architecture exceeds the module limit")
        kind = node.get("type")
        if kind == "Linear":
            if set(node) != {"type", "in_features", "out_features", "bias"}:
                raise ModelFormatError("invalid Linear architecture fields")
            in_features, out_features = node["in_features"], node["out_features"]
            if (type(in_features) is not int or type(out_features) is not int
                    or not 1 <= in_features <= 8_000_000
                    or not 1 <= out_features <= 8_000_000
                    or type(node["bias"]) is not bool):
                raise ModelFormatError("Linear dimensions or bias are invalid")
            elements = in_features * out_features + (out_features if node["bias"] else 0)
            totals["parameters"] += elements
            if totals["parameters"] > 8_000_000:
                raise ModelFormatError("model parameter count exceeds the loader limit")
        elif kind in ("ReLU", "Tanh"):
            if set(node) != {"type"}:
                raise ModelFormatError("invalid activation architecture fields")
        elif kind == "Sequential":
            if set(node) != {"type", "layers"}:
                raise ModelFormatError("invalid Sequential architecture fields")
            layers = node["layers"]
            if not isinstance(layers, list) or not 1 <= len(layers) <= 256:
                raise ModelFormatError("Sequential requires 1..256 layers")
            for layer in layers:
                visit(layer, depth + 1)
        else:
            raise ModelFormatError(f"unsupported or malformed architecture type: {kind!r}")

    visit(config, 0)
    # A Linear temporarily holds Python float lists and then copies values into
    # engine-owned storage/Parameter tensors. Use a conservative peak estimate
    # to reject oversized models before those untracked Python allocations.
    estimated_peak = totals["parameters"] * 96
    available = engine.memory_snapshot()["available"]
    if estimated_peak > available:
        raise MemoryError(
            f"model architecture needs an estimated {estimated_peak} bytes before "
            f"allocation, but the TensorEngine has {available} bytes available"
        )


def build_model(config: Mapping, engine: TensorEngine) -> Module:
    """Reconstruct only explicitly allow-listed native module types."""
    if not isinstance(config, Mapping) or not isinstance(engine, TensorEngine):
        raise TypeError("config mapping and TensorEngine are required")
    _preflight_architecture(config, engine)
    kind = config.get("type")
    if kind == "Linear":
        if set(config) != {"type", "in_features", "out_features", "bias"}:
            raise ModelFormatError("invalid Linear architecture fields")
        if type(config["bias"]) is not bool:
            raise ModelFormatError("Linear bias must be boolean")
        return Linear(config["in_features"], config["out_features"],
                      engine=engine, seed=0, bias=config["bias"])
    if kind == "ReLU" and set(config) == {"type"}:
        return ReLU()
    if kind == "Tanh" and set(config) == {"type"}:
        return Tanh()
    if kind == "Sequential" and set(config) == {"type", "layers"}:
        layers = config["layers"]
        if not isinstance(layers, list) or not layers or len(layers) > 256:
            raise ModelFormatError("Sequential requires 1..256 layers")
        return Sequential(*(build_model(item, engine) for item in layers))
    raise ModelFormatError(f"unsupported or malformed architecture type: {kind!r}")


def _layout(model: Module) -> list[dict]:
    return [{"shape": list(p.tensor.shape), "dtype": p.tensor.dtype.value}
            for p in model.parameters()]


def compatibility_fingerprint(model_or_config, layout: list[dict] | None = None) -> str:
    """Hash architecture and parameter topology, excluding learned values."""
    if isinstance(model_or_config, Module):
        config = architecture_config(model_or_config)
        selected_layout = _layout(model_or_config)
    else:
        config, selected_layout = model_or_config, layout
    if not isinstance(selected_layout, list):
        raise TypeError("parameter layout is required")
    return hashlib.sha256(_canonical({
        "format": MODEL_FORMAT, "architecture": config, "parameters": selected_layout,
    })).hexdigest()


def validate_model(model: Module) -> dict:
    """Validate module topology and finite floating parameter payloads."""
    if not isinstance(model, Module):
        raise TypeError("model must be an RID v3 Module")
    modules, parameters = model.modules(), model.parameters()
    if not modules or not parameters:
        raise ValueError("deployable models must contain modules and parameters")
    if len(parameters) > 100_000 or len(modules) > 10_000:
        raise ValueError("model topology exceeds deployment limits")
    for parameter in parameters:
        tensor = parameter.tensor
        if tensor.engine is None or tensor.dtype.value not in ("float32", "float64"):
            raise ValueError("deployable parameters must be engine-owned floating tensors")
        if any(not math.isfinite(float(value)) for value in tensor.to_flat_list()):
            raise ValueError("model parameters must be finite")
    config = architecture_config(model)
    return {"architecture": config, "parameters": _layout(model),
            "fingerprint": compatibility_fingerprint(config, _layout(model)),
            "parameter_count": sum(p.tensor.numel for p in parameters),
            "module_count": len(modules)}


def export_model(
    model: Module, metadata: ModelMetadata, *, integrity_key: bytes | None = None,
) -> bytes:
    """Export model data; optionally HMAC-authenticate it with an external secret."""
    _validate_integrity_key(integrity_key)
    if not isinstance(metadata, ModelMetadata):
        raise TypeError("metadata must be ModelMetadata")
    validation = validate_model(model)
    records = []
    for parameter in model.parameters():
        records.append(base64.b64encode(serialize_tensor(parameter.tensor)).decode("ascii"))
    payload = {
        "format": MODEL_FORMAT,
        "metadata": {"name": metadata.name, "version": metadata.version,
                     "description": metadata.description,
                     "attributes": dict(metadata.attributes or {})},
        "architecture": validation["architecture"],
        "parameters": validation["parameters"],
        "fingerprint": validation["fingerprint"],
        "weights": records,
    }
    digest = hashlib.sha256(_canonical(payload)).hexdigest()
    envelope = {"payload": payload, "sha256": digest}
    if integrity_key is not None:
        envelope["hmac_sha256"] = hmac.new(
            integrity_key, _canonical(payload), hashlib.sha256
        ).hexdigest()
    artifact = _canonical(envelope)
    if len(artifact) > MAX_MODEL_BYTES:
        raise ModelFormatError("model artifact exceeds the 64 MiB limit")
    return artifact


def load_model(
    data: bytes, engine: TensorEngine, *, integrity_key: bytes | None = None,
) -> tuple[Module, ModelMetadata]:
    """Verify and reconstruct a data-only model, requiring its HMAC key if signed."""
    if not isinstance(engine, TensorEngine):
        raise TypeError("engine must be a TensorEngine")
    envelope = _parse(data)
    payload = _verified_model_payload(envelope, integrity_key)
    if payload.get("format") != MODEL_FORMAT:
        raise ModelFormatError("unsupported model format")
    metadata_raw = payload.get("metadata")
    if not isinstance(metadata_raw, dict) or set(metadata_raw) != {
        "name", "version", "description", "attributes"
    }:
        raise ModelFormatError("invalid model metadata")
    metadata = ModelMetadata(**metadata_raw)
    model = build_model(payload.get("architecture"), engine)
    layout = _layout(model)
    if payload.get("parameters") != layout:
        raise ModelFormatError("architecture parameter topology does not match artifact")
    expected = compatibility_fingerprint(payload["architecture"], layout)
    if payload.get("fingerprint") != expected:
        raise ModelFormatError("model compatibility fingerprint mismatch")
    weights = payload.get("weights")
    parameters = model.parameters()
    if not isinstance(weights, list) or len(weights) != len(parameters):
        raise ModelFormatError("model weight count does not match architecture")
    candidates = []
    for encoded, parameter, record in zip(weights, parameters, layout, strict=True):
        if not isinstance(encoded, str) or len(encoded) > MAX_MODEL_BYTES * 2:
            raise ModelFormatError("invalid model weight encoding")
        try:
            raw = base64.b64decode(encoded, validate=True)
            tensor = deserialize_tensor(raw, engine=engine)
        except (ValueError, TypeError) as exc:
            raise ModelFormatError("invalid model tensor payload") from exc
        if list(tensor.shape) != record["shape"] or tensor.dtype.value != record["dtype"]:
            raise ModelFormatError("model tensor metadata mismatch")
        if any(not math.isfinite(float(value)) for value in tensor.to_flat_list()):
            raise ModelFormatError("model weights must be finite")
        candidates.append(tensor)
    # Publish only after every tensor has passed validation.
    for parameter, candidate in zip(parameters, candidates, strict=True):
        parameter._tensor, parameter._grad = candidate, None
    model.eval()
    return model, metadata


def create_inference_bundle(
    model_artifact: bytes, *, integrity_key: bytes | None = None,
) -> bytes:
    """Wrap a verified model artifact in a deployment-oriented data-only bundle."""
    envelope = _parse(model_artifact)
    payload = _verified_model_payload(envelope, integrity_key)
    if payload.get("format") != MODEL_FORMAT:
        raise ModelFormatError("inference bundle requires a native model artifact")
    bundle_payload = {"format": BUNDLE_FORMAT,
                      "model": base64.b64encode(model_artifact).decode("ascii"),
                      "fingerprint": payload.get("fingerprint"),
                      "model_version": payload.get("metadata", {}).get("version")}
    digest = hashlib.sha256(_canonical(bundle_payload)).hexdigest()
    return _canonical({"payload": bundle_payload, "sha256": digest})


def load_inference_bundle(
    data: bytes, engine: TensorEngine, *, integrity_key: bytes | None = None,
) -> tuple[Module, ModelMetadata]:
    envelope = _parse(data)
    payload = envelope.get("payload")
    if not isinstance(payload, dict) or payload.get("format") != BUNDLE_FORMAT:
        raise ModelFormatError("unsupported inference bundle")
    digest = hashlib.sha256(_canonical(payload)).hexdigest()
    if not isinstance(envelope.get("sha256"), str) or not hmac.compare_digest(
        digest, envelope["sha256"]
    ):
        raise ModelFormatError("inference bundle integrity check failed")
    try:
        model_data = base64.b64decode(payload["model"], validate=True)
    except (KeyError, ValueError, TypeError) as exc:
        raise ModelFormatError("invalid bundled model encoding") from exc
    model, metadata = load_model(model_data, engine, integrity_key=integrity_key)
    if payload.get("fingerprint") != compatibility_fingerprint(model):
        raise ModelFormatError("bundle/model compatibility fingerprint mismatch")
    if payload.get("model_version") != metadata.version:
        raise ModelFormatError("bundle/model version mismatch")
    model.eval()
    return model, metadata


def predict_batches(model: Module, inputs: Tensor, batch_size: int) -> tuple[Tensor, ...]:
    """Run bounded, no-grad prediction batches and restore the caller's mode."""
    if not isinstance(model, Module) or not isinstance(inputs, Tensor):
        raise TypeError("predict_batches requires a Module and Tensor inputs")
    if type(batch_size) is not int or batch_size <= 0:
        raise ValueError("batch_size must be a positive integer")
    if inputs.rank < 1 or inputs.shape[0] <= 0:
        raise ValueError("prediction inputs need a non-empty sample dimension")
    if any(parameter.tensor.engine is not inputs.engine for parameter in model.parameters()):
        raise ValueError("model and inputs must share one TensorEngine")
    was_training = tuple((module, module.training) for module in model.modules())
    outputs = []
    try:
        model.eval()
        loader = DataLoader(TensorDataset(inputs, inputs), batch_size, shuffle=False)
        with no_grad():
            for batch, _ in loader:
                result = model(batch)
                if not isinstance(result, Tensor):
                    raise TypeError("model prediction must return a RID Tensor")
                if result.requires_grad:
                    raise RuntimeError("inference unexpectedly constructed an autograd graph")
                outputs.append(result)
    finally:
        for module, training in was_training:
            module.training = training
    return tuple(outputs)
