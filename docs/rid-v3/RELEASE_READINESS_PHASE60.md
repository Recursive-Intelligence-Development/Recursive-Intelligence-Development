# RID v3 release-readiness evidence ledger

**Historical evidence ledger:** This record concerns the original 0.1.0 experimental prerelease qualification. Its statement that it is not approval to publish applies to that historical assessment; rid-v3-core==0.1.1 was later separately qualified and published. It remains an experimental, non-production package.


**Assessment: CPU-only experimental prerelease qualification passed on exact head `d64c56182f1eb6eaa987a9a44f94176a689feff323209b41e19cfa127d951f74`.** This ledger distinguishes a CPU-only experimental prerelease from any CUDA hardware claim. It is not approval to merge, publish, or make a stable-release claim.

## Scope and isolation

- Target package: `packages/rid-v3-core`, import namespace `rid_v3`, experimental version `0.1.0`.
- The historical root package and its publisher are not part of the current V3-only repository; this old qualification predates their removal.
- No mandatory PyTorch, TensorFlow, NumPy, CuPy, JAX, or external autodiff runtime.
- CPU TensorEngine remains the default execution path.
- No merge, tag, publish, or release is authorized by this evidence document.

## Implementation evidence

| Area | Current implementation | Evidence state |
|---|---|---|
| Streaming recovery | Stable source identity, indexed batches, acknowledged cursor, replay from committed boundary (Phase 55 / PR #332). | Integrated storage workflow passed on exact head `d64c56182f1eb6eaa987a9a44f94176a689feff323209b41e19cfa127d951f74` (run `51990581918`). |
| Distributed streaming transaction | Streaming replica group, commit callback after optimizer update and replica broadcast, cursor included in the same durable checkpoint (Phase 56 / PR #333). | Integrated storage workflow passed on the exact head; see run `51990581918`. |
| Native neural-network modules | Sigmoid, LeakyReLU, GELU approximation, Flatten; existing Linear, ReLU, Tanh, Module, Sequential, MSELoss and native optimizers (Phase 57 / PR #334). | Package matrix passed on Python 3.10–3.14 (run `51990581928`); full storage/integration workflow passed (run `51990581918`). |
| Transformer stack | Existing embeddings, positional encoding, layer norm, attention and encoder; added cross-attention, causal decoder layer and decoder stack (Phase 58 / PR #335). | Package matrix passed on Python 3.10–3.14 (run `51990581928`); full storage/integration workflow passed (run `51990581918`). Numerical parity and performance remain research-reference scope. |
| Optional GPU | Standard-library CUDA Driver API adapter with explicit float64 vector-add/multiply PTX kernels (Phase 59 / PR #336). | CPU import/contract qualification passed as part of package matrix. No CUDA hardware result is claimed. This adapter is explicitly outside the supported CPU-only experimental release claims; hardware validation is required only before advertising or supporting CUDA execution. |

## Required release gates

1. All stacked PRs must have green exact-head package qualification on Python 3.10, 3.11, 3.12, 3.13 and 3.14.
2. Storage comparison and source-parity checks must complete successfully; cancelled or skipped jobs do not count as passing.
3. Wheel and sdist must build; contents, dependency audit, provenance, license inventory and CycloneDX SBOM must be verified.
4. Install the wheel and sdist in clean environments and run the complete installed-package suite.
5. Distributed recovery must pass process interruption/fault injection before and after the commit boundary, including worker failure, replica broadcast failure, checkpoint write failure, resume, and cursor replay.
6. Streaming recovery must reject source/shard/config drift and must require immutable source identity for durable distributed replay.
7. Transformer and neural-network additions must pass numerical, shape, gradient and invalid-input tests across the supported Python matrix.
8. CPU-only experimental prerelease qualification does not require CUDA hardware. The CUDA adapter must remain explicitly experimental/unqualified, must not be advertised as supported GPU acceleration, and must not be used as release evidence. Any future CUDA support claim requires actual compatible NVIDIA hardware tests, device lifecycle/race tests, numerical parity, and performance evidence.
9. Confirm the V3-only repository boundary audit passes and no legacy root package or publisher remains.
10. Produce a final evidence bundle with commit SHAs, workflow run IDs, per-version outcomes, artifact hashes, dependency/SBOM reports, and known limitations.

## Explicit remaining limitations

- The native neural-network API is not yet feature-complete parity with PyTorch or another mature framework.
- The transformer implementation is a native research/reference encoder-decoder stack; no generation KV cache, fused attention kernels, broad benchmark suite, or production performance guarantee is claimed.
- CUDA currently exposes low-level vector kernels with host/device copies. It is not a device-backed TensorEngine and does not automatically accelerate existing RID operations.
- A green CPU CI matrix cannot substitute for real CUDA hardware qualification.

## Final decision

**CPU-only experimental prerelease candidate: qualified.** On exact head `d64c56182f1eb6eaa987a9a44f94176a689feff323209b41e19cfa127d951f74`: Python compatibility workflow `51990581911` passed 5/5; package qualification workflow `51990581928` passed 5/5, including the release-tree audit, clean wheel/sdist installs, installed-wheel suites, source parity, dependency boundaries, artifact audit, license inventory, CycloneDX SBOM verification, Ruff correctness lint, and `pip-audit`; storage/integration workflow `51990581918` passed. Package evidence artifacts were uploaded for all five Python versions. The full repository test suite, process/remote worker tests, recovery and streaming tests, serving, memory, training, and model lifecycle checks passed. The additional replica-failure drain and bounded-timeout replay regression tests passed. The audited build/test requirements had no known vulnerabilities. CUDA remains an unqualified optional adapter and is excluded from supported release claims; no hardware pass is claimed. RID v3 remains experimental `0.1.0`, not stable or production-ready. No merge, tag, publication, or release was performed.



## Phase 60 stack-integrity update

The implementation PR stack has been restacked in dependency order so each phase is based on the immediately preceding phase's current head:

- Phase 55 → Phase 56 → Phase 57 → Phase 58 → Phase 59 → Phase 60.
- The Phase 57–60 branches were rebuilt from their current parent trees while retaining only each phase's own changed files.
- This repairs the earlier stale-parent divergence. It does not itself constitute approval to merge.
- The CPU-only experimental prerelease qualification is recorded below. CUDA remains explicitly unqualified and outside the supported release surface.


## Final cumulative qualification trigger

The Phase 60 branch is the cumulative integration head. Its integrated workflows passed on the recorded exact head, and the release-tree contract audit is now enforced by the package workflow. The exact-head compatibility, package, and storage workflows passed; the release-tree contract audit is enforced in package CI. The branch intentionally remains a draft; no merge, tag, or publication is authorized.


## Phase 61 exact-head evidence addendum

- Exact code head: `d64c56182f1eb6eaa987a9a44f94176a689feff323209b41e19cfa127d951f74`.
- Python compatibility workflow `51990581911`: completed successfully, 5/5 Python versions (3.10–3.14).
- V3 package qualification workflow `51990581928`: completed successfully, 5/5 Python versions (3.10–3.14); release-tree audit, source parity, runtime dependency boundary, complete package suites, wheel/sdist builds and audits, clean installs, SBOM/license checks, static correctness lint, and `pip-audit` all passed.
- Storage/integration workflow `51990581918`: completed successfully, all 58 workflow steps passed, including full repository tests, storage comparison, process and remote worker tests, streaming, serving, memory, training, model lifecycle, release-readiness and release-governance checks, and benchmark artifact uploads.
- The new process-training failure-drain and bounded-timeout/replay regressions passed in the package matrix.
- The audited build/test requirements had no known vulnerabilities. Package evidence artifacts were uploaded for Python 3.10–3.14.
- PR #338 was qualified before the V3-only repository transition. Its CI evidence is historical and does not replace exact-head qualification after the cleanup.
- CUDA hardware is not a blocker for this CPU-only experimental prerelease. CUDA remains unqualified and excluded from supported release claims until real hardware validation.

## Phase 62 exact-head requalification addendum

**Current cumulative implementation head:** `6f7b6d21d38bda345af664b3b41293a4562caba47ee50b7281f0d2b4d5e8de56` (the implementation tree). **Exact PR head used for the latest full three-workflow requalification:** `e7f21d09f85db06188654624cf780229dec8b51348c6e8b5f1f41f4aab619e32` (documentation-only commits after the implementation head).

The three required GitHub Actions workflows were rerun on the exact PR head `e7f21d09f85db06188654624cf780229dec8b51348c6e8b5f1f41f4aab619e32` on 2026-12-26/27 and all completed successfully:

- RID Python compatibility — run `51990993347`, all five Python jobs (3.10–3.14) passed.
- RID V3 Core Package Qualification — run `51990993358`, all five Python jobs (3.10–3.14) passed. Each job completed source parity, runtime dependency boundary, release-tree audit, package tests, wheel/sdist build and audit, clean wheel/sdist installs, installed-wheel qualification suite, Ruff correctness lint, pip-audit, and evidence upload.
- RID v3 Storage Prototype — run `51990993348`, the storage/integration job and all listed steps passed, including full repository tests, streaming, process and remote workers, serving, recovery, memory, training, model lifecycle, and benchmark uploads.

Package evidence artifacts for Python 3.10–3.14 and ten storage/serving/training/benchmark evidence artifacts were uploaded and were not expired at verification time. This exact-head rerun supersedes earlier workflow IDs in this ledger for current qualification status.

**Current qualification decision:** CPU-only experimental prerelease candidate remains qualified for release-candidate review. This is not a stable or production-ready release declaration. CUDA remains optional, unqualified, and excluded from the supported release surface; no hardware pass is claimed. The package remains version `0.1.0`, is not published to PyPI, and has no publishing workflow or release credentials configured. PR #338 remains open and draft. No merge, tag, publication, or release was performed.

## Phase 63 release-governance hardening

The following repository-level checks were performed after the Phase 62 qualification:

- Added `.github/workflows/rid-v3-codeql.yml`, using the official CodeQL Action v4.39.6 commit pin (`819595899d1cfe1cc8699600736abce75d59edb3`). It analyzes Python on pushes, pull requests targeting `main` or `rid-v3/**`, and a weekly schedule. The initial analysis completed successfully on the Phase 63 exact head (run `51992816358`); SARIF upload and processing completed successfully. The connector cannot read the resulting alert inventory, so no zero-alert claim is made.
- Added a dedicated Dependabot pip update target for `/packages/rid-v3-core/tools`, so the isolated package's build/test requirements are explicitly included in weekly dependency-update monitoring. This is configuration evidence, not proof that all alerts are clear.
- Verified the repository exposes two active rulesets. The default-branch ruleset requires strict status checks, conversation resolution, deletion/force-push protection, and has no bypass actors. It currently lists the repository's existing V2/core status contexts; it does not yet list the three RID v3 qualification workflow names.
- Verified the active `refs/tags/v*` ruleset blocks tag updates and deletion and has no bypass actors.
- PR #338 currently targets the staging branch `rid-v3/recoverable-process-tasks-phase44a`, while the active branch ruleset applies only to `~DEFAULT_BRANCH`. Therefore the default-branch protection does not govern merging PR #338 into its current base. Any eventual promotion to `main` must occur through the protected default-branch path and satisfy its applicable checks.
- The connected GitHub integration cannot read the branch-protection endpoint or the code-scanning/Dependabot alert inventories. No claim of zero alerts or independently verified branch-protection settings is made. The ruleset records above were read directly from the repository rulesets API.
- At the time of this historical record, the root Python publisher targeted the former package and V3 remained unpublished at `0.1.0`. The current repository has since removed that root package and uses the protected V3 stable publisher.

**Governance status:** improved but not fully closed. CodeQL must complete successfully and its findings must be triaged; alert inventories need an authorized read; the final promotion path must use protected `main`. These are explicit release-governance gates, not CPU/CUDA hardware requirements.

### Phase 63 exact-head CI evidence

**Exact head:** `820521e4201638a015a414a683f35be41ce4a4bafcb2bd94f79c3285a1b828e5`.

All four workflows completed successfully on this exact head:

- RID Python compatibility — run `51992816371`, all five Python versions passed.
- RID v3 Storage Prototype — run `51992816364`, all 57 workflow steps completed successfully, including full repository tests, process/remote workers, storage, streaming, serving, recovery, memory, training and benchmark artifact uploads.
- RID V3 Core Package Qualification — run `51992816415`, all five Python 3.10–3.14 jobs passed. The five per-version package evidence artifacts were uploaded and were not expired at verification time.
- RID v3 CodeQL security analysis — run `51992816358`, completed successfully; analysis results were successfully uploaded and processed by GitHub.

This closes the workflow-execution gate for CodeQL setup and exact-head CPU/package/storage qualification. It does not close alert triage: the connected integration cannot retrieve the code-scanning alert inventory. Dependabot monitoring configuration is present for root manifests and the V3 build/test requirements, but the live Dependabot alert inventory remains unverified.

## Phase 64 exact-head requalification

**Exact implementation and governance head:** `3c80a83ab246a0e8ccd883f7b8442db5cda80e120779fbe4fec99483a8e7304c`.

The release-tree contract audit was strengthened to require:
- a pull-request-capable Python CodeQL workflow with `security-events: write` and SHA-pinned init/analyze actions;
- a dedicated Dependabot pip target for `packages/rid-v3-core/tools`;
- an explicit check that the former root Python publisher remains isolated from the V3 release path.

All required workflows passed on this exact head:

- RID Python compatibility — run `51993308188`, 5/5 Python versions passed.
- RID V3 Core Package Qualification — run `51993308154`, 5/5 Python versions passed, including the expanded release-tree audit, wheel/sdist clean installs, installed-wheel suite, dependency audit, SBOM, and license checks.
- RID v3 Storage Prototype — run `51993308173`, all 58 workflow steps passed; ten storage, memory, CPU-kernel, native CPU, training, model-lifecycle, and serving evidence artifacts were uploaded.
- RID v3 CodeQL security analysis — PR run `51993308234` and push run `51993300557` both passed; analysis upload and processing succeeded.

All five per-version package evidence artifacts were uploaded and were not expired at verification time. The audit requirements are now enforced by package CI, not merely described in this ledger.

**Status:** exact-head CPU/package/storage/CodeQL workflow qualification is green. This remains a CPU-only experimental release-candidate qualification, not a stable or production-ready declaration. The live code-scanning/Dependabot alert inventories remain unavailable through the connected integration, so alert triage and zero-alert status are not claimed. PR #338 remains draft and targets the staging branch; default-branch protection does not apply to that staging base. Any future promotion to `main` must use the active default-branch ruleset and satisfy the required checks. No merge, tag, publication, or release was performed.
