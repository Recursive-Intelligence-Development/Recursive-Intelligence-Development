# Changelog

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
