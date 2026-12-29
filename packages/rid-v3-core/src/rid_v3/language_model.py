"""RID-native decoder-only Transformer language model and byte tokenizer."""
from __future__ import annotations

import builtins
import json
import math
import random
from pathlib import Path

from .dtype import DType
from .nn import Linear, Module
from .ops import mean, multiply, reshape, sum
from .tensor import Tensor, TensorEngine
from .transformer import Embedding, LayerNorm, LogSoftmax, PositionalEncoding, TransformerEncoder


class ByteTokenizer:
    """Deterministic UTF-8 byte tokenizer with dedicated BOS/EOS/PAD IDs."""

    PAD = 0
    BOS = 1
    EOS = 2
    OFFSET = 3
    VOCABULARY_SIZE = 259

    def encode(self, text: str, *, add_special_tokens: bool = True) -> list[int]:
        if not isinstance(text, str):
            raise TypeError("text must be a string")
        tokens = [byte + self.OFFSET for byte in text.encode("utf-8")]
        return [self.BOS, *tokens, self.EOS] if add_special_tokens else tokens

    def decode(self, tokens, *, skip_special_tokens: bool = True) -> str:
        values = []
        for token in tokens:
            token = int(token)
            if token in (self.PAD, self.BOS, self.EOS):
                if skip_special_tokens:
                    continue
                raise ValueError("special tokens cannot be decoded as UTF-8 bytes")
            if not self.OFFSET <= token < self.VOCABULARY_SIZE:
                raise ValueError(f"token ID {token} is outside the byte vocabulary")
            values.append(token - self.OFFSET)
        return bytes(values).decode("utf-8", errors="replace")


class RIDGPT(Module):
    """GPT-style decoder-only Transformer with native RID parameters/autograd."""

    def __init__(
        self,
        *,
        engine: TensorEngine,
        vocabulary_size: int = ByteTokenizer.VOCABULARY_SIZE,
        width: int = 256,
        heads: int = 8,
        layers: int = 6,
        context_length: int = 256,
        feedforward_dim: int | None = None,
        dropout: float = 0.1,
        seed: int = 1337,
    ) -> None:
        super().__init__()
        if not isinstance(engine, TensorEngine):
            raise TypeError("engine must be a TensorEngine")
        if min(vocabulary_size, width, heads, layers, context_length) <= 0:
            raise ValueError("model dimensions must be positive")
        if width % heads:
            raise ValueError("width must be divisible by heads")
        if type(seed) is not int:
            raise TypeError("seed must be an integer")
        self.engine = engine
        self.vocabulary_size = vocabulary_size
        self.width = width
        self.heads = heads
        self.layer_count = layers
        self.context_length = context_length
        self.dropout_probability = float(dropout)
        self.feedforward_dim = feedforward_dim
        self.seed = seed
        self.embedding = Embedding(
            vocabulary_size, width, engine=engine, seed=seed,
        )
        self.position = PositionalEncoding(
            context_length, width, engine=engine,
        )
        self.decoder = TransformerEncoder(
            layers, width, heads, engine=engine, seed=seed + 100,
            feedforward_dim=feedforward_dim, dropout=dropout,
        )
        self.final_norm = LayerNorm(width, engine=engine)
        self.lm_head = Linear(
            width, vocabulary_size, engine=engine, seed=seed + 10000,
        )
        self.log_softmax = LogSoftmax()

    def forward(self, token_ids: Tensor) -> Tensor:
        if not isinstance(token_ids, Tensor) or token_ids.engine is not self.engine:
            raise ValueError("token_ids must be a Tensor owned by this model's TensorEngine")
        if token_ids.dtype not in (DType.INT32, DType.INT64):
            raise TypeError("token_ids must use INT32 or INT64 dtype")
        if token_ids.rank != 2:
            raise ValueError("token_ids must have shape (batch, sequence)")
        if token_ids.shape[1] <= 0 or token_ids.shape[1] > self.context_length:
            raise ValueError("sequence length is outside the configured context")
        hidden = self.embedding(token_ids)
        hidden = self.position(hidden)
        hidden = self.decoder(hidden, is_causal=True)
        return self.lm_head(self.final_norm(hidden))

    def parameter_count(self) -> int:
        return builtins.sum(parameter.tensor.numel for parameter in self.parameters())

    def generate(
        self,
        prompt: Tensor,
        *,
        max_new_tokens: int = 64,
        temperature: float = 1.0,
        seed: int = 0,
    ) -> Tensor:
        """Autoregressively sample tokens; generation runs without gradient recording."""
        from .autograd import no_grad
        if not isinstance(prompt, Tensor) or prompt.engine is not self.engine or prompt.rank != 2:
            raise ValueError("prompt must be a rank-two Tensor on the model engine")
        if type(max_new_tokens) is not int or max_new_tokens < 0:
            raise ValueError("max_new_tokens must be a non-negative integer")
        if type(temperature) not in (int, float) or temperature <= 0:
            raise ValueError("temperature must be positive")
        if type(seed) is not int:
            raise TypeError("seed must be an integer")
        rng = random.Random(seed)
        generated = [int(value) for value in prompt.to_flat_list()]
        batch, initial_length = prompt.shape
        if batch != 1:
            raise ValueError("generate currently supports one prompt at a time")
        if initial_length <= 0 or initial_length > self.context_length:
            raise ValueError("prompt length must be within the configured context")
        length = initial_length
        was_training = self.training
        self.eval()
        try:
            with no_grad():
                for _ in range(max_new_tokens):
                    context = generated[-min(length, self.context_length):]
                    context_tensor = self.engine.tensor(context, (1, len(context)), dtype=DType.INT64)
                    logits = self(context_tensor)
                    row = logits.to_flat_list()[-self.vocabulary_size:]
                    scaled = [float(value) / float(temperature) for value in row]
                    maximum = max(scaled)
                    weights = [math.exp(value - maximum) for value in scaled]
                    threshold = rng.random() * math.fsum(weights)
                    cumulative = 0.0
                    selected = len(weights) - 1
                    for index, weight in enumerate(weights):
                        cumulative += weight
                        if cumulative >= threshold:
                            selected = index
                            break
                    generated.append(selected)
                    length += 1
                    if selected == ByteTokenizer.EOS:
                        break
        finally:
            self.train(was_training)
        return self.engine.tensor(generated, (1, len(generated)), dtype=DType.INT64)


def language_model_loss(logits: Tensor, targets: Tensor) -> Tensor:
    """Mean next-token negative log likelihood for (batch, time, vocab) logits."""
    if not isinstance(logits, Tensor) or not isinstance(targets, Tensor):
        raise TypeError("logits and targets must be Tensors")
    if logits.rank != 3 or targets.rank != 2:
        raise ValueError("expected logits (batch,time,vocab) and targets (batch,time)")
    if logits.shape[:2] != targets.shape:
        raise ValueError("target shape must match logits batch and time dimensions")
    if logits.engine is not targets.engine:
        raise ValueError("logits and targets must share a TensorEngine")
    rows, vocabulary = targets.numel, logits.shape[-1]
    log_probabilities = LogSoftmax()(reshape(logits, (rows, vocabulary)))
    target_values = tuple(int(value) for value in targets.to_flat_list())
    if any(value < 0 or value >= vocabulary for value in target_values):
        raise ValueError("target token is outside the vocabulary")
    one_hot = [0.0] * (rows * vocabulary)
    for row, target in enumerate(target_values):
        one_hot[row * vocabulary + target] = 1.0
    labels = Tensor.from_flat(
        one_hot, (rows, vocabulary), engine=logits.engine, dtype=logits.dtype,
    )
    per_token = sum(multiply(log_probabilities, labels), axis=1)
    return multiply(mean(per_token), Tensor.from_flat(
        [-1.0], (), engine=logits.engine, dtype=logits.dtype,
    ))


def save_checkpoint(path: str | Path, model: RIDGPT, *, step: int = 0) -> None:
    """Save architecture metadata and model parameters as portable JSON."""
    if not isinstance(model, RIDGPT):
        raise TypeError("model must be RIDGPT")
    payload = {
        "format": "rid-gpt-checkpoint-v1",
        "step": int(step),
        "config": {
            "vocabulary_size": model.vocabulary_size,
            "width": model.width,
            "heads": model.heads,
            "layers": model.layer_count,
            "context_length": model.context_length,
            "feedforward_dim": model.feedforward_dim,
            "dropout": model.dropout_probability,
            "seed": model.seed,
        },
        "parameters": [parameter.tensor.to_flat_list() for parameter in model.parameters()],
    }
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_suffix(destination.suffix + ".tmp")
    temporary.write_text(json.dumps(payload, separators=(",", ":")), encoding="utf-8")
    temporary.replace(destination)


def load_checkpoint(path: str | Path, *, engine: TensorEngine) -> tuple[RIDGPT, int]:
    """Reconstruct a model and restore its parameter values from a RID checkpoint."""
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    if payload.get("format") != "rid-gpt-checkpoint-v1":
        raise ValueError("unsupported RID-GPT checkpoint format")
    model = RIDGPT(engine=engine, **payload["config"])
    parameters = model.parameters()
    values = payload.get("parameters", [])
    if len(values) != len(parameters):
        raise ValueError("checkpoint parameter count does not match reconstructed model")
    for parameter, flat in zip(parameters, values, strict=True):
        current = parameter.tensor
        if len(flat) != current.numel:
            raise ValueError("checkpoint parameter shape does not match reconstructed model")
        parameter._tensor = Tensor.from_flat(
            flat, current.shape, requires_grad=True, engine=engine, dtype=current.dtype,
        )
        parameter._grad = None
    return model, int(payload.get("step", 0))


__all__ = (
    "ByteTokenizer", "RIDGPT", "language_model_loss", "save_checkpoint",
    "load_checkpoint",
)
