# Changelog

## RID V3 Core 3.0.0 — stable release candidate (not published)

- Sets the package version to 3.0.0 and defines the stable top-level tensor API in `rid_v3.__all__`.
- Adds an exact public export and call-signature compatibility snapshot.
- Retains advanced training, distributed, governance, serving, multimodal, CUDA, and other submodule APIs as experimental and outside the 3.x top-level compatibility guarantee.
- Removes the legacy root implementation and non-V3 language/package integrations from the active repository.
- Restricts the protected publisher to stable `v3.x.y` tags. No tag or PyPI publication has been performed.

## RID V3 Core 0.1.1 — experimental release

- Published the isolated `rid-v3-core==0.1.1` distribution with the `rid_v3` import namespace.
- Qualified wheel and source-distribution builds on Python 3.10–3.14.
- Added and qualified native CPU tensor operations, autodiff, neural-network and transformer reference components, optimizers, training orchestration, model lifecycle, in-process serving, distributed execution foundations, candidate governance, and multimodal batching/fusion foundations.
- Added artifact-boundary auditing, dependency/import auditing, CycloneDX SBOM generation and verification, license inventory, and exact-source build provenance.
- Preserved explicit limitations: CPU reference semantics, no general GPU acceleration, no network-facing serving listener, no production cluster scheduler, and bounded higher-order autodiff/multimodal support.

Install:

```bash
python -m pip install "rid-v3-core==0.1.1"
```

This is an experimental research release, not a stable API or production-readiness claim. The first stable release target is 3.0.0 and remains subject to the objective qualification contract.
