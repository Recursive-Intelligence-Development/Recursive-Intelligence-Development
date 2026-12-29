# RID — Recursive Intelligence Development

**Learn. Improve. Evolve.**

RID is a research and engineering programme focused on how learning systems can represent, retain, transfer, and improve knowledge in a controlled and measurable way.

## RIDPy 3.0.0

**RIDPy is RID's native Python framework for building, training, evaluating, and running AI models.** Version 3.0.0 is the stable V3 release.

| Item | Status |
|---|---|
| Current provider | RIDPy V3 Core |
| Stable distribution | `ridpy==3.0.0` |
| Compatibility provider | `ridpy-v2==2.0.0`, installed separately |
| Python import | `ridpy` |
| Qualified Python versions | 3.10–3.14 |
| Required numerical/autodiff runtime | None — standard-library core |
| Primary execution backend | Native CPU |

### Install

```bash
python -m pip install ridpy==3.0.0
```

To install the latest stable version instead:

```bash
python -m pip install ridpy
```

The earlier `rid-v3-core==0.1.1` distribution used a separate historical package name. It is not the current V3 distribution. The separately named `ridpy-v2` package preserves V2 compatibility and can coexist with V3.

When both providers are installed, the version manager selects the highest installed stable provider by default. Select V2 explicitly before accessing the API if needed:

```python
import ridpy

ridpy.use("2.0.0")
```

Version selection is local; it does not download packages or invoke pip.

## What RIDPy can do today

RIDPy provides a native development path for real neural-network and AI model workloads that fit its CPU implementation and the available hardware.

- **Tensor computation:** RID-owned CPU tensor storage, typed operations, views, indexing, reductions, and batched linear algebra.
- **Differentiation:** reverse-mode autodiff, forward-mode JVP, and explicitly supported higher-order derivative paths.
- **Neural networks:** native parameters and modules, trainable layers, activations, losses, normalization, embeddings, and transformer encoder/decoder and attention components.
- **Optimization:** SGD, Adam and other supported optimizers, gradient clipping, schedulers, and micro-batch accumulation.
- **Training:** deterministic datasets and batching, training loops, validation, early stopping, checkpointing, and epoch-boundary resume.
- **Model lifecycle:** export/import for supported architectures, integrity-checked inference bundles, and bounded in-process inference serving.
- **Engineering foundations:** local process execution, authenticated remote worker transport, candidate evaluation, and multimodal tensor batching/fusion primitives.

A practical workflow is to define a model, prepare tensor datasets, train with a RIDPy optimizer and differentiable loss, evaluate validation metrics, checkpoint the model, and export supported architectures for inference.

The stable 3.0.0 compatibility guarantee covers the documented top-level API. Advanced neural-network, transformer, training, distributed, governance, serving, and multimodal modules have their own documented scope and qualification boundaries.

### Important boundaries

- The required runtime has no dependency on PyTorch, TensorFlow, NumPy, JAX, or SciPy.
- The scalar CPU reference backend defines correctness. The optional native CPU extension accelerates only documented operations.
- The optional CUDA adapter is not integrated into general TensorEngine dispatch; RIDPy does not claim a general GPU backend.
- Distributed execution features are foundations, not a production cluster scheduler.
- Inference serving is in-process; there is no built-in network listener.
- Process workers are not an OS security sandbox.
- Large foundation-model training and production-scale distributed training are not turnkey capabilities.

## Independent projects built with RIDPy

Projects and AI models created to demonstrate, exercise, or prove the capabilities of RIDPy are **independent projects**. They are not components of the RID repository, are not included in the RIDPy distribution, and must not be treated as part of RID Architecture or the RIDPy framework itself.

Their source code, datasets, model weights, training runs, releases, issues, and project documentation belong in their own repositories or project locations. This repository remains focused on RID Architecture documentation and the RIDPy framework implementation, tests, and official documentation. A demonstration project may depend on RIDPy and provide practical evidence of its capabilities, but that does not make the demonstration project part of RID.

## RID AI demonstration

RID AI is an independent model-development project built using RIDPy to demonstrate that the framework can be used to construct and train a real language model. It is developed separately from this repository. Its model implementation, training code, datasets, checkpoints, and evaluation results belong with the RID AI project, not inside the RID repository.

The purpose is to provide practical evidence of RIDPy's model-building and training capabilities. Results must be reported from actual runs, including training configuration, corpus details, validation metrics, and generation examples. Passing RIDPy's software tests alone does not prove language-model quality, convergence, or foundation-model-scale capability.

## RID architecture

RID Architecture is the research identity behind the framework. Its direction includes structural knowledge evolution, adaptation, transfer, retention, and controlled improvement. RIDPy is the software implementation and provides the computational tools on which RID AI and future RID capabilities can be built.

RID is not presented as a complete autonomous recursive self-improvement system. Passing software tests does not establish scientific superiority or validate broader research hypotheses.

## Development and qualification

Run from the repository root:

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

The release qualification workflow targets Python 3.10–3.14 and checks package boundaries, tests, clean wheel/source installations, dependency and license evidence, SBOMs, and release artifacts. A passing branch test run alone is not a release or production-readiness claim.

## Project documents

- [RIDPy package guide](packages/rid-v3-core/README.md)
- [Master architecture](docs/rid-v3/MASTER_ARCHITECTURE.md)
- [Tensor semantics](docs/rid-v3/TENSOR_SEMANTICS.md)
- [Tensor API contract](docs/rid-v3/TENSOR_API_CONTRACT.md)
- [Stable 3.0.0 release qualification](docs/rid-v3/STABLE_3_0_0_RELEASE_QUALIFICATION.md)
- [Versioning policy](docs/rid-v3/VERSIONING.md)
- [Threat model](docs/rid-v3/THREAT_MODEL.md)
- [CUDA adapter limitations](docs/rid-v3/CUDA_BACKEND.md)
- [Changelog](CHANGELOG.md)

## Security and governance

For vulnerability reporting and security boundaries, see the [security policy](SECURITY.md). Project governance is documented in [GOVERNANCE.md](GOVERNANCE.md).
## License

Apache-2.0. See [LICENSE](LICENSE).
