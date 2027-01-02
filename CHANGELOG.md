# Changelog

## RIDPy 3.3.0 — release candidate

This candidate aligns the published RIDPy distribution with the unified public `rid.*` namespace. It is not yet tagged or published.

- Moves the V3 implementation surface behind public modules such as `rid.nn`, `rid.tensor`, `rid.autograd`, `rid.optim`, `rid.ops`, and `rid.linalg`.
- Rewrites V3 internal imports and package metadata so built artifacts expose `rid.*`, not internal versioned namespaces.
- Adds clean wheel-install qualification for public imports and checks that internal `rid_v3` modules do not leak into release artifacts.
- Preserves the separately packaged RIDPy V2 compatibility provider and verifies V2/V3 coexistence.
- Aligns the protected publishing workflow's package-root validation with the public `rid.*` artifact layout.
- Keeps the canonical installation command `pip install ridpy`.

## RIDPy 3.1.0 — release candidate

This release adds the validated `rid.tools` function-tool API and public `rid.tools` package surface, with V2/V3 coexistence preserved. Publication remains gated on exact-tag qualification and provenance.

- Adds an explicit function-tool registry with provider-neutral JSON Schema declarations, validated argument dispatch, bounded batches, and structured results.
- Documents the security boundary: registered functions are trusted application code; the registry is not a sandbox and does not execute generated Python.
- Adds the package artifact inventory and cross-version qualification coverage for the new tool module.
- Adds the application-facing function-tool registration, validation, dispatch, and structured result API under `rid.tools`.
- Preserves the V2 compatibility provider and the version manager's provider-selection boundary.
- Keeps the canonical installation command `pip install ridpy`.

## RIDPy 3.0.0 — stable release

- Publishes the stable `ridpy==3.0.0` distribution and the `rid_v3` implementation namespace.
- Defines the stable top-level tensor API and its compatibility contract.
- Provides native CPU tensor operations, autodiff, neural-network and transformer primitives, optimizers, training orchestration, model lifecycle, inference serving, and distributed execution foundations.
- Preserves the separately packaged RIDPy V2 compatibility provider.

## RID V3 Core 0.1.1 — historical pre-release

- Published the isolated `rid-v3-core==0.1.1` distribution with the `rid_v3` import namespace before the stable `ridpy` distribution.
- Qualified wheel and source-distribution builds on Python 3.10–3.14.
- Added native CPU tensor operations, autodiff, neural-network and transformer components, optimizers, training orchestration, model lifecycle, in-process serving, distributed execution foundations, candidate governance, and multimodal batching/fusion foundations.
- Added artifact-boundary auditing, dependency/import auditing, CycloneDX SBOM generation and verification, license inventory, and exact-source build provenance.
- Preserved explicit limitations: CPU reference semantics, no general GPU acceleration, no network-facing serving listener, no production cluster scheduler, and bounded higher-order autodiff/multimodal support.

The 0.1.1 distribution is historical and is not the current `ridpy` package.
