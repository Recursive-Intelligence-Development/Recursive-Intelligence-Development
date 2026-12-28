# RID — Recursive Intelligence Development

**Learn. Improve. Evolve.**

RID is a research and engineering programme exploring structural knowledge evolution, adaptation, transfer, retention, and controlled improvement in learning systems.

## RID V3 Core

**RIDPy provides a version-managed public Python namespace, `ridpy`.** RID V3 Core is the current 3.x provider; the separately packaged RIDPy V2 provider remains available for explicit legacy compatibility.

| Item | Status |
|---|---|
| Default/current provider | RID V3 Core (3.x) |
| Compatibility provider | RIDPy V2 (2.0.0), separately installed |
| Distribution / install name | `ridpy` |
| Python import | `ridpy` |
| Target stable release | `3.0.0` |
| Release status | Qualification candidate; **not yet published** |
| Supported Python qualification matrix | 3.10–3.14 |
| Required numerical/autodiff runtime | None (standard-library core) |

The historical `rid-v3-core==0.1.1` distribution was an experimental V3 package under an earlier distribution name. Historical `ridpy` 1.x releases belong to the retired implementation. The current `ridpy` namespace is a dispatcher that discovers installed providers through the `ridpy.versions` entry-point group; the `ridpy` distribution supplies V3, while `ridpy-v2` supplies the V2 compatibility provider.

### Installation

Once RIDPy 3.x is published, choose either installation command:

**Install the latest published RIDPy version:**

```bash
pip install ridpy
```

**Install exactly RIDPy 3.0.0:**

```bash
pip install ridpy==3.0.0
```

The unpinned command installs the latest version available on the package index. The pinned command installs only version 3.0.0. At present, RIDPy 3.0.0 has not yet been published; the commands above will become the V3 installation paths after release. Until then, install the candidate from a source checkout at the repository root:

```bash
python -m pip install ./packages/rid-v3-core
```

When both providers are installed, the dispatcher selects the highest installed stable version by default. Select V2 explicitly before accessing the API if compatibility is required:

```python
import ridpy

ridpy.use("2.0.0")
```

Version selection is local and does not download or install packages. It becomes locked after public API or submodule access.

Minimal example:

```python
import ridpy

engine = ridpy.TensorEngine(memory_limit_bytes=1024 * 1024)
x = engine.tensor(
    [1.0, 2.0],
    (2,),
    dtype=ridpy.DType.FLOAT64,
    requires_grad=True,
)
ridpy.sum(ridpy.add(x, x)).backward()
print(x.grad.to_flat_list())
```

## Implemented research scope

The V3 core and its explicitly scoped experimental modules include:

- RID-owned CPU tensor storage, typed operations, views, indexing, reductions, and batched linear algebra.
- Reverse-mode autodiff, forward-mode JVP, and bounded higher-order derivative paths.
- Native parameters, modules, activations, losses, optimizers, and transformer encoder/decoder reference components.
- Training orchestration, data pipelines, checkpointing, and model export/import.
- In-process inference serving and distributed-execution foundations.
- Candidate evaluation/governance and multimodal tensor batching/fusion foundations.

The public top-level API is deliberately narrower than the full experimental module surface. Advanced functionality should be treated according to its module-level documentation and qualification status.

## Runtime and security boundaries

- The core does not require PyTorch, TensorFlow, NumPy, JAX, or SciPy.
- The scalar CPU reference backend defines correctness. The optional native CPU extension accelerates only its documented operations.
- The CUDA adapter is not integrated into TensorEngine dispatch and is not a general GPU backend.
- Serving is in-process; there is no built-in remote network listener.
- Process workers are not a security sandbox.
- HMAC-authenticated remote worker traffic is not encrypted. Use TLS or a trusted network.
- Memory budgets account for logical RID-managed payload reservations, not process RSS or total interpreter memory.
- Higher-order autodiff and multimodal capabilities are limited to explicitly implemented paths.

RID V3 is not presented as a complete autonomous recursive self-improvement system, a foundation-model platform, or a production cluster scheduler. Passing software tests does not establish scientific superiority or validate RID's broader research hypotheses.

## Development and qualification

Run commands from the repository root. The tool requirements file contains the dependencies used by the repository's qualification tooling.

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

The release qualification workflow targets Python 3.10–3.14 and checks package boundaries, tests, clean wheel/source installations, dependency and license evidence, SBOMs, and release artifacts. Stable publication additionally requires exact-tag qualification and verified provenance; a passing branch test run alone is not a release.

## Project documents

- [Package guide](packages/rid-v3-core/README.md)
- [Master architecture](docs/rid-v3/MASTER_ARCHITECTURE.md)
- [Tensor semantics](docs/rid-v3/TENSOR_SEMANTICS.md)
- [Tensor API contract](docs/rid-v3/TENSOR_API_CONTRACT.md)
- [Stable 3.0.0 qualification contract](docs/rid-v3/STABLE_3_0_0_RELEASE_QUALIFICATION.md)
- [V3 semantic versioning policy](docs/rid-v3/VERSIONING.md)
- [Threat model](docs/rid-v3/THREAT_MODEL.md)
- [CUDA adapter limitations](docs/rid-v3/CUDA_BACKEND.md)

## License

Licensed under [Apache-2.0](LICENSE).

## Community and contributing

RID welcomes focused bug fixes, tests, documentation, and research contributions. Please read the [contributing guidelines](CONTRIBUTING.md) before opening a pull request and follow the [Code of Conduct](CODE_OF_CONDUCT.md).

- [Support and questions](SUPPORT.md)
- [Project governance](GOVERNANCE.md)
- [Security policy and vulnerability reporting](SECURITY.md)
- [Changelog](CHANGELOG.md)
- [Apache License 2.0](LICENSE)
