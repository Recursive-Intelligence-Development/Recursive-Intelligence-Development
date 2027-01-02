# RIDPy 3.3.0 — release qualification checklist

**Current candidate:** `ridpy==3.3.0`  
**Public import namespace:** `rid.*`  
**Historical experimental distribution:** `rid-v3-core==0.1.1` (registry availability is not a release prerequisite)  
**Publication status:** candidate only; not tagged or published

This checklist is governed by the [3.3.0 qualification contract](docs/rid-v3/STABLE_3_3_0_RELEASE_QUALIFICATION.md) and [versioning policy](docs/rid-v3/VERSIONING.md). It contains objective, machine-verifiable release conditions. There is no human-review gate.

## Repository and package boundary

- [ ] Exact-head release audit passes with no legacy root Python package, root packaging metadata, retired language packages, or legacy publishers.
- [ ] The V3 `ridpy` distribution exposes the public `rid.*` namespace; the separately named `ridpy-v2` compatibility provider remains isolated and passes coexistence tests.
- [ ] Prototype sources are retained only as reference/conformance material and are not included as a second runtime distribution.
- [ ] Package module inventory and source-parity checks pass.
- [ ] No mandatory third-party numerical or autodiff runtime is introduced.

## Stable API

- [ ] The public `rid.*` module and signature contracts match their qualification tests.
- [ ] Parameter names/order, defaults, and keyword-only markers match the signature snapshot tests.
- [ ] Tensor dtype, shape, broadcasting, views, memory accounting, autodiff, serialization, and error semantics pass their documented tests.
- [ ] Advanced training, distributed, governance, serving, multimodal, CUDA, and other submodule APIs remain explicitly experimental and outside the 3.x top-level compatibility guarantee.
- [ ] Deprecation and semantic-versioning policy is documented.

## Exact-source CI and artifacts

- [ ] Python 3.10, 3.11, 3.12, 3.13, and 3.14 qualification passes on the exact candidate SHA.
- [ ] Full retained V3 prototype, package, storage, integration, and regression suites pass.
- [ ] Wheel and source distribution build successfully and pass artifact-boundary audits.
- [ ] Clean environments install and smoke-test both built artifacts.
- [ ] Dependency audit, license inventory, CycloneDX SBOM generation/verification, and build provenance checks pass.
- [ ] Benchmarks and resource evidence are attached to the exact candidate SHA.
- [ ] CodeQL and the required repository security checks pass.

## Release identity and publisher

- [ ] Package metadata, citation, changelog, README, tag, GitHub Release, and SBOM agree on `3.3.0`.
- [ ] The protected publisher accepts only `v3.x.y` tags and verifies exact-source qualification.
- [ ] The active default-branch ruleset requires the current V3 contexts: all five `Package qualification (Python 3.10–3.14)` jobs, `Standard-library storage comparison`, and `Analyze Python with CodeQL`; obsolete root-package status contexts are removed.
- [ ] The branch ruleset has zero required approving reviews, zero required reviewers, no last-push or unattributed-change approval gate, strict checks, thread resolution, and no bypass actors. The active tag ruleset protects `refs/tags/v*`, blocks updates/deletion, and has no bypass actors; the stable publisher itself accepts only `v3.x.y`.
- [ ] The exact `v3.3.0` tag is reachable from protected `main`.
- [ ] The publisher's environment, Trusted Publishing identity, and required permissions are configured.
- [ ] The exact-tag qualification workflow completes successfully before any upload.

## Explicit limitations

Passing this checklist establishes the stable top-level software API and artifact qualification only. It does not establish a complete autonomous recursive self-improvement system, foundation-model platform, production cluster scheduler, general GPU acceleration, or scientific superiority. CUDA is not a general TensorEngine backend. Serving remains in-process. Process workers are not a security sandbox. HMAC authentication does not encrypt remote transport. Multimodal support is limited to documented containers, batching, masks, and simple fusion.

## Historical PyPI artifacts

The published `0.1.0` and `0.1.1` RID V3 Core releases remain experimental. This repository change does not delete or yank PyPI artifacts. PyPI deletion is permanent and can disrupt pinned downstream installations; yanking is a separate, non-destructive action. See the [PyPI yanking policy](https://docs.pypi.org/project-management/yanking/) and [deletion guidance](https://docs.pypi.org/project-management/troubleshooting/).

No merge, tag, GitHub Release, PyPI upload, yank, or deletion is performed by this checklist. Such external release actions require explicit authorization.
