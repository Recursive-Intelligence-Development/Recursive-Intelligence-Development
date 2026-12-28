# RID — Recursive Intelligence Development

**Learn. Improve. Evolve.**

RID is a research and engineering programme for structural knowledge evolution, adaptation, transfer, retention, and controlled improvement of learning systems.

## RID V3 Core

The sole supported Python implementation is **RID V3 Core**, distributed as `ridpy` and imported as `rid_v3`. The stable `ridpy==3.0.0` release is a candidate and has not yet been published. It is an independently engineered, RID-owned CPU tensor, autodiff, neural-network, transformer, training, inference, serialization, and distributed-execution research core.

The previously published RID V3 experimental package used the separate distribution name `rid-v3-core==0.1.1`. The `ridpy==3.0.0` V3 distribution is not published yet. Earlier `ridpy` 1.x releases belong to the retired implementation and do not provide the `rid_v3` namespace.

To use the current V3 candidate from a source checkout, install it from the repository root:

```bash
python -m pip install ./packages/rid-v3-core
```

```python
from rid_v3 import DType, TensorEngine, add, sum

engine = TensorEngine(memory_limit_bytes=1024 * 1024)
x = engine.tensor([1.0, 2.0], (2,), dtype=DType.FLOAT64, requires_grad=True)
sum(add(x, x)).backward()
print(x.grad.to_flat_list())
```

## Implemented research scope

- RID-owned CPU tensor storage, typed operations, views, indexing, reductions, and batched linear algebra.
- Reverse-mode autodiff, forward-mode JVP, and explicitly bounded higher-order derivative paths.
- Native parameters, modules, activations, losses, optimizers, transformer encoder/decoder reference components, and training orchestration.
- Data pipelines, checkpointing, model export/import, in-process inference serving, and distributed execution foundations.
- Candidate evaluation/governance and multimodal tensor batching/fusion foundations.

## Important limitations

RID V3 Core remains an experimental release candidate until the exact-source qualification and protected release process are complete. The 3.0.0 candidate is not yet published; historical 0.1.x artifacts are not evidence of 3.0.0 readiness. It is not a complete autonomous recursive self-improvement system, foundation-model platform, production cluster scheduler, or general GPU-accelerated runtime.

The scalar CPU reference backend defines correctness. The optional native CPU extension accelerates only documented operations. The CUDA adapter is not integrated into TensorEngine dispatch and is not a general GPU backend. Serving is in-process and has no network listener. Process workers are not a security sandbox. HMAC-authenticated remote worker traffic is not encrypted; use TLS or a trusted network. Memory budgets account for logical RID-managed payload reservations, not process RSS or total interpreter memory. Higher-order autodiff and multimodal capabilities are limited to explicitly implemented paths.

## Development and qualification

From the repository root:

```bash
python -m pip install --disable-pip-version-check -r packages/rid-v3-core/tools/requirements.txt
python packages/rid-v3-core/tools/check_source_parity.py
python packages/rid-v3-core/tools/audit_dependencies.py
python packages/rid-v3-core/tools/release_readiness.py .
cd packages/rid-v3-core
python -m pytest -q tests
python -m build
python tools/audit_artifacts.py dist
python tools/build_sbom.py dist
python tools/verify_sbom.py dist
```

Release qualification runs on Python 3.10–3.14 and verifies clean wheel/source installs, package boundaries, tests, SBOM, license inventory, and artifact provenance.

## Project documents

- [Package guide](packages/rid-v3-core/README.md)
- [Master architecture](docs/rid-v3/MASTER_ARCHITECTURE.md)
- [Tensor semantics](docs/rid-v3/TENSOR_SEMANTICS.md)
- [Tensor API contract](docs/rid-v3/TENSOR_API_CONTRACT.md)
- [Stable 3.0.0 qualification contract](docs/rid-v3/STABLE_3_0_0_RELEASE_QUALIFICATION.md)
- [V3 semantic versioning policy](docs/rid-v3/VERSIONING.md)
- [Threat model](docs/rid-v3/THREAT_MODEL.md)
- [CUDA adapter limitations](docs/rid-v3/CUDA_BACKEND.md)

RID's scientific hypotheses and experimental results must be evaluated on their own evidence. Software implementation and passing tests do not establish scientific superiority or validate the broader research programme.

Licensed under Apache-2.0.
