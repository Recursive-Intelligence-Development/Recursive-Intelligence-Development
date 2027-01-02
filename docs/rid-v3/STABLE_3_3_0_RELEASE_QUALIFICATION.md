# RIDPy 3.3.0 Stable Release Qualification Contract

**Status:** qualification contract; not evidence of release readiness  
**Applies to:** `packages/rid-v3-core` (distribution `ridpy`, import namespace `rid.*`)  
**Target:** compatible RIDPy V3 release, `3.3.0`  
**Current candidate:** `ridpy==3.3.0` (not yet tagged or published). The previously published stable release is `ridpy==3.2.0`; `0.1.1` remains historical experimental.  
**Repository policy:** RID V3 is the primary release line and uses the public `rid.*` API. RIDPy V2 remains a separately packaged compatibility provider; its coexistence and historical regression checks must pass. Internal versioned implementation namespaces are not public APIs.

This document defines objective, machine-verifiable conditions for qualifying the RIDPy 3.3.0 release. It does not create a tag, publish an artifact, or authorize a release. Historical experimental evidence remains historical and must not be relabelled as 3.3.0 evidence.

## 1. Release identity and isolation

All conditions must pass on one immutable 64-character Git commit SHA that is reachable from protected `main` and is the target of the protected `v3.3.0` tag.

- [ ] Package metadata is exactly `ridpy==3.3.0`; public import namespace is `rid.*`.
- [ ] The V3 distribution contains the public `rid` package and `ridpy` dispatcher only; no internal `rid_v3` package or retired root-level distribution metadata leaks into release artifacts.
- [ ] The separately named `ridpy-v2` compatibility provider remains isolated from the V3 distribution, and its coexistence plus historical regression checks pass. No V3 public API or user-facing example imports internal versioned namespaces.
- [ ] V3 has no mandatory third-party runtime dependencies and imports no legacy RID package, NumPy, PyTorch, TensorFlow, JAX, SciPy, or other external numerical/autodiff runtime.
- [ ] Package module inventory, source parity, license inventory, and artifact contents match the release source.
- [ ] Wheel and sdist metadata, file inventories, and hashes agree; both artifacts install in clean isolated environments.

## 2. Supported runtime and platform claims

The support matrix is Python 3.10, 3.11, 3.12, 3.13, and 3.14 on Linux x86_64 for the release qualification baseline.

- [ ] The complete package qualification suite passes on each supported Python version.
- [ ] A clean wheel install and a clean sdist install pass on each supported Python version.
- [ ] Native extension build and fallback-to-reference installation are both exercised; reference semantics remain the correctness oracle.
- [ ] Other operating systems and architectures are not advertised as qualified unless equivalent CI evidence exists.
- [ ] CUDA is not advertised as TensorEngine acceleration. Any CUDA claim requires dedicated hardware-backed tests and an explicit supported-operation matrix.

## 3. Public API and compatibility

The stable API must be explicit rather than inferred from whichever names happen to be importable.

- [ ] A versioned public API contract identifies supported top-level exports and supported submodule APIs.
- [ ] Experimental, internal, backend-specific, and unsupported APIs are clearly marked and excluded from compatibility promises.
- [ ] Public signatures, accepted dtypes/shapes/strides, error behavior, gradient behavior, serialization formats, and backend semantics are documented.
- [ ] Compatibility tests snapshot public exports and signatures; intentional breaking changes require a major-version change.
- [ ] Deprecations specify replacement APIs and a removal policy.
- [ ] README, package metadata, examples, and release notes consistently distinguish guaranteed behavior from research extensions.

## 4. Numerical and autodiff correctness

Passing tests must establish numerical behavior, not merely importability or successful execution.

- [ ] Tensor creation, shape/stride/view/indexing, broadcasting, dtype conversion, reductions, and matrix operations have boundary and invalid-input coverage.
- [ ] Floating-point kernels are checked against independent scalar/reference calculations with documented tolerances for each dtype and operation.
- [ ] Integer operations, overflow behavior, and unsupported dtype combinations have explicit tests and documented behavior.
- [ ] Reverse-mode gradients are checked against analytic results and finite differences across representative scalar, vector, matrix, batched, view, and indexing cases.
- [ ] Forward-mode JVP and higher-order graph-building paths are tested against independent derivatives; unsupported derivative paths fail closed.
- [ ] Custom VJP/JVP registration, graph retention, repeated backward, gradient accumulation, and graph lifecycle behavior have explicit tests.
- [ ] Optimizer updates (SGD/Adam), parameter registration, zeroing, clipping, accumulation, and checkpoint-resume equivalence have deterministic regression tests.
- [ ] Transformer primitives have reference tests for masks, causal behavior, padding, shapes, deterministic seeded behavior, and gradients where supported.
- [ ] Tests include NaN/Inf, empty and singleton dimensions, non-contiguous views, invalid shapes, and numerical edge cases where the API accepts them.

## 5. Serialization, training, and inference

- [ ] Every supported serialization format has round-trip, corruption, truncation, incompatible-version, and resource-bound tests.
- [ ] Model export/import validates architecture identity, tensor metadata, integrity, and malformed input.
- [ ] Training checkpoints resume deterministically at the documented boundary and reject incompatible or corrupted state.
- [ ] Inference bundle loading is integrity checked and has explicit size/resource limits.
- [ ] Serving tests cover batching, deadlines, overload, version snapshots, failure isolation, and SLO metric correctness.
- [ ] The documentation states that serving is in-process and does not provide a network listener or network authentication.

## 6. Distributed execution and security boundaries

- [ ] Process-worker scheduling, failure handling, timeout, cancellation, and checkpoint recovery are tested with deterministic fault injection.
- [ ] Remote JSON-RPC tests cover authentication, replay rejection, malformed/oversized frames, task allowlists, and failure behavior.
- [ ] Documentation states that process workers are not a security sandbox and HMAC does not encrypt transport; TLS or a trusted network is required.
- [ ] No test or documentation describes the package as a production cluster scheduler or security isolation boundary.
- [ ] Dependency and artifact audits report no unexpected runtime dependencies or bundled third-party code.

## 7. Reproducible artifacts and provenance

- [ ] Exact-SHA CI is green for Python compatibility, complete tests/benchmarks, package build, CodeQL, supply-chain/SBOM, storage/integration, and five-version V3 package qualification.
- [ ] Optional GCN-GAT is not a release gate; it may remain skipped when its optional dependencies or lab conditions are absent.
- [ ] All five qualification evidence artifacts are present, unexpired, and bound to the same exact source SHA.
- [ ] Each Python-version artifact includes wheel, sdist, dependency snapshot, license inventory, SBOM, and memory benchmark evidence.
- [ ] SBOM root component and package metadata match the built wheel; artifact hashes verify.
- [ ] Publisher independently verifies the protected tag, approved release SHA, exact-SHA workflow conclusions, evidence artifacts, and provenance before requesting PyPI publication.
- [ ] Build output is reproducible to the extent supported by the build system; any non-reproducible fields are identified and excluded from equivalence checks with rationale.

## 8. Performance and resource behavior

- [ ] Benchmarks use fixed workloads, documented hardware/runtime details, warm-up policy, repeated samples, and machine-readable output.
- [ ] Performance claims identify exact operations, dtype, shape, backend, platform, and comparison baseline.
- [ ] Memory-budget tests establish logical reservation limits and failure behavior; documentation must not equate logical accounting with process RSS.
- [ ] No performance or accelerator claim is inferred from the existence of a backend adapter alone.
- [ ] Regressions against the recorded baseline are either fixed or explicitly bounded by a documented, testable acceptance threshold before release.

## 9. Documentation and user-facing release package

- [ ] README has stable installation instructions and a concise supported-feature / unsupported-feature matrix.
- [ ] API reference and runnable examples cover the stable surface; examples run in CI.
- [ ] Changelog records user-visible changes, compatibility guarantees, known limitations, and migration from 0.1.x research releases.
- [ ] License, attribution, security reporting, and support/contact information are present and consistent.
- [ ] Release notes do not describe the package as a complete autonomous recursive self-improvement system, foundation-model platform, production cluster, or generally GPU-accelerated runtime.

## 10. Final machine-verifiable decision

A release qualification report must be generated from the exact candidate commit and contain:

1. candidate version and full source SHA;
2. Python/platform matrix and all workflow run IDs/conclusions;
3. test counts and failure/skip counts;
4. artifact filenames, sizes, SHA-256 digests, and wheel/sdist metadata;
5. dependency, license, SBOM, source-parity, and provenance audit results;
6. numerical and API compatibility test results;
7. benchmark and logical-memory evidence;
8. explicit list of unqualified platforms and unsupported capabilities.

The release is **not qualified** if any required check is missing, stale, failed, or tied to a different SHA. There is no manual or human-review gate in this contract: the release decision is determined by the published, reproducible evidence and the explicit scope above.

## Current status

This contract defines the conditions for the 3.3.0 candidate; it does not treat the previously published 0.1.1 experimental artifacts as stable evidence. The candidate must not be tagged or published until the V3 package boundary, V2 coexistence checks, stable public API contract, compatibility tests, exact-head release evidence, and protected publisher checks all pass.
