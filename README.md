# RID — Recursive Intelligence Development

**Learn. Improve. Evolve.**

RID is an AI systems development initiative focused on building software for tensor computation, automatic differentiation, neural-network construction, model training, evaluation, and deployment.

## RIDPy 3.0.0

**RIDPy 3.0.0 is published.** The current RIDPy distribution provides the RID V3 Core implementation through the `ridpy` namespace. The separately distributed `ridpy-v2` package preserves the V2 compatibility provider.

| Item | Status |
|---|---|
| Current distribution | `ridpy` |
| Current release | **3.0.0** |
| Python import | `ridpy` |
| V2 compatibility distribution | `ridpy-v2==2.0.0` |
| Qualified Python versions | 3.10–3.14 |
| Required numerical/autodiff runtime | None; standard-library core |

Install the published release:

```bash
python -m pip install ridpy==3.0.0
```

Or install the latest available version:

```bash
python -m pip install ridpy
```

The historical `rid-v3-core==0.1.1` distribution was an earlier pre-release package under a different name. Historical `ridpy` 1.x releases belong to the retired implementation.

### Version selection and V2 compatibility

When both providers are installed, the dispatcher selects the highest installed stable version by default. Select V2 before accessing the public API if legacy compatibility is required:

```bash
python -m pip install ridpy==3.0.0 ridpy-v2==2.0.0
```

```python
import ridpy

ridpy.use("2.0.0")
print(ridpy.__version__)
```

Version selection is local; it does not download packages or invoke pip. Selection locks after public API or submodule access to prevent mixing provider types and runtime state.

### Minimal example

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

## What RIDPy can do

RID V3 Core includes:

- RID-owned CPU tensor storage, typed operations, views, indexing, reductions, and batched linear algebra.
- Reverse-mode autodiff, forward-mode JVP, and explicitly bounded higher-order derivative paths.
- Native parameters, modules, activations, losses, optimizers, and transformer reference components.
- Training orchestration, deterministic data pipelines, checkpointing, and model export/import.
- In-process inference serving and distributed-execution foundations.
- Evaluation, candidate governance, and multimodal tensor batching/fusion foundations.

The stable 3.0.0 compatibility guarantee covers the documented top-level API in `ridpy.__all__`. Additional training, transformer, serving, distributed, governance, multimodal, and backend modules are available through their documented submodules; APIs still under development are identified in their module documentation.

### This is achievable with RIDPy today

Building and training an AI model with RIDPy is a practical, supported use of the framework—not just a future ambition. The current codebase already contains the essential pieces of a complete model-development workflow:

1. **Define a model:** compose native layers or implement a custom module.
2. **Prepare data:** create datasets and deterministic batches with the data-loading tools.
3. **Train:** calculate a loss, run autodiff, and update parameters with supported optimizers.
4. **Measure progress:** evaluate the model and track training metrics.
5. **Save and use it:** checkpoint training, export supported model architectures, and run inference.

This workflow can be used now for learning projects, prototypes, and workloads that fit the native CPU implementation and its documented feature limits. You do not need to wait for a future release to start building and training models.

The ambition is larger: make RIDPy a framework in which developers can create, train, evaluate, improve, and deploy increasingly capable AI systems using RID's own computational stack. Larger models, accelerator support, and production-scale distributed training are engineering milestones to build and qualify—not capabilities we claim are already complete.

## Runtime, security, and operational boundaries

- The core does not require PyTorch, TensorFlow, NumPy, JAX, or SciPy.
- The scalar CPU reference backend defines correctness. The optional native CPU extension accelerates only its documented operations.
- The optional CUDA adapter is not integrated into general TensorEngine dispatch and is not a general GPU backend.
- Serving is in-process; it does not expose a built-in network listener.
- Process workers are not an operating-system security sandbox.
- Remote worker transport authenticates requests with HMAC, validates task IDs/nonces and server process identity, and applies bounded frame-read and TLS-handshake deadlines. HMAC does **not** encrypt traffic; use TLS or a trusted network.
- Remote clients must pin the server identity out-of-band. Construct a client with the server's advertised identity:
  
  ```python
  from rid_v3.remote_workers import RemoteWorkerClient, RemoteWorkerServer

  server = RemoteWorkerServer(registry, token=TOKEN, server_id="worker-a")
  client = RemoteWorkerClient(
      *server.address,
      token=TOKEN,
      server_identity=server.identity,
  )
  ```

  The identity includes a process epoch. After a server restart, obtain and distribute its new identity before reconnecting clients. Treat the token and identity as secrets/configuration and deliver them through a trusted channel.
- Model artifacts, distributed checkpoints, and governance ledgers support optional HMAC authentication when configured with an externally managed key of at least 32 bytes. Keep keys outside artifacts and source control. Unsigned SHA-256 hashes detect accidental corruption but do not authenticate an artifact against a malicious editor.
- Model architecture limits and estimated memory are checked before model parameter allocation. Engine memory budgets still account for logical RID-managed payload reservations, not process RSS or all interpreter overhead.
- Higher-order autodiff and multimodal capabilities are limited to explicitly implemented paths.

RIDPy can be used to build and train neural networks and other custom AI models using its native tensor, autodiff, neural-network, optimizer, and training components. It is not a one-command foundation-model service or a production cluster scheduler: large-scale training, accelerator integration, and distributed deployment require additional infrastructure and qualification. Passing software tests does not by itself establish model quality or suitability for a particular workload.

## Development and qualification

Run from the repository root. Install the repository's qualification-tool dependencies, then run the relevant checks:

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

The release qualification workflow targets Python 3.10–3.14 and checks package boundaries, tests, clean wheel/source installations, dependency and license evidence, SBOMs, and release artifacts. Stable publication uses protected tag qualification, verified artifact hashes, and provenance. A passing branch test run alone is not a release qualification.

## Project documents

- [Package guide](packages/rid-v3-core/README.md)
- [Master architecture](docs/rid-v3/MASTER_ARCHITECTURE.md)
- [Tensor semantics](docs/rid-v3/TENSOR_SEMANTICS.md)
- [Tensor API contract](docs/rid-v3/TENSOR_API_CONTRACT.md)
- [Stable 3.0.0 qualification contract](docs/rid-v3/STABLE_3_0_0_RELEASE_QUALIFICATION.md)
- [V3 semantic versioning policy](docs/rid-v3/VERSIONING.md)
- [Threat model](docs/rid-v3/THREAT_MODEL.md)
- [CUDA adapter limitations](docs/rid-v3/CUDA_BACKEND.md)
- [Security and reliability audit](docs/rid-v3/SECURITY_AND_RELIABILITY_AUDIT_PHASE61.md)

## License

Licensed under [Apache-2.0](LICENSE).

## Community and contributing

RID welcomes focused bug fixes, tests, documentation, and engineering and documentation contributions. Please read the [contributing guidelines](CONTRIBUTING.md) before opening a pull request and follow the [Code of Conduct](CODE_OF_CONDUCT.md).

- [Support and questions](SUPPORT.md)
- [Project governance](GOVERNANCE.md)
- [Security policy and vulnerability reporting](SECURITY.md)
- [Changelog](CHANGELOG.md)
- [Apache License 2.0](LICENSE)
