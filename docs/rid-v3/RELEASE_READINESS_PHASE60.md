# RID v3 release-readiness evidence ledger

**Assessment: CPU qualification passed on commit `280473d8721add52ee17834423759f7c3f8e2882a3285f046bfe50fc62a80eb2`; release-tree audit enforcement has now been added to CI and must pass on the resulting new exact head.** This ledger distinguishes a CPU-only experimental prerelease from any CUDA hardware claim. It is not approval to merge, publish, or make a stable-release claim.

## Scope and isolation

- Target package: `packages/rid-v3-core`, import namespace `rid_v3`, experimental version `0.1.0`.
- RIDPy v2.0.0 root packaging, manifests, required dependencies, and release workflow remain out of scope and must remain unchanged.
- No mandatory PyTorch, TensorFlow, NumPy, CuPy, JAX, or external autodiff runtime.
- CPU TensorEngine remains the default execution path.
- No merge, tag, publish, or release is authorized by this evidence document.

## Implementation evidence

| Area | Current implementation | Evidence state |
|---|---|---|
| Streaming recovery | Stable source identity, indexed batches, acknowledged cursor, replay from committed boundary (Phase 55 / PR #332). | Integrated storage workflow passed on exact head `280473d8721add52ee17834423759f7c3f8e2882a3285f046bfe50fc62a80eb2` (run `51924738638`). |
| Distributed streaming transaction | Streaming replica group, commit callback after optimizer update and replica broadcast, cursor included in the same durable checkpoint (Phase 56 / PR #333). | Integrated storage workflow passed on the exact head; see run `51924738638`. |
| Native neural-network modules | Sigmoid, LeakyReLU, GELU approximation, Flatten; existing Linear, ReLU, Tanh, Module, Sequential, MSELoss and native optimizers (Phase 57 / PR #334). | Package matrix passed on Python 3.10–3.14 (run `51924738556`); full storage/integration workflow passed (run `51924738638`). |
| Transformer stack | Existing embeddings, positional encoding, layer norm, attention and encoder; added cross-attention, causal decoder layer and decoder stack (Phase 58 / PR #335). | Package matrix passed on Python 3.10–3.14 (run `51924738556`); full storage/integration workflow passed (run `51924738638`). Numerical parity and performance remain research-reference scope. |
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
9. Confirm root RIDPy v2.0.0 packaging and mandatory dependency set are unchanged.
10. Produce a final evidence bundle with commit SHAs, workflow run IDs, per-version outcomes, artifact hashes, dependency/SBOM reports, and known limitations.

## Explicit remaining limitations

- The native neural-network API is not yet feature-complete parity with PyTorch or another mature framework.
- The transformer implementation is a native research/reference encoder-decoder stack; no generation KV cache, fused attention kernels, broad benchmark suite, or production performance guarantee is claimed.
- CUDA currently exposes low-level vector kernels with host/device copies. It is not a device-backed TensorEngine and does not automatically accelerate existing RID operations.
- A green CPU CI matrix cannot substitute for real CUDA hardware qualification.

## Final decision

**CPU-only experimental release candidate: conditional qualification.** The three integrated workflows passed on the recorded exact head: Python compatibility run `51924738551` (5/5), package qualification run `51924738556` (5/5, clean wheel/sdist installs and installed-wheel suite; Python 3.14 reported 842 passed), and storage/integration run `51924738638` (success). Package artifacts were uploaded for all five Python versions. `pip-audit` reported no known vulnerabilities in the audited build/test requirements. The release-tree audit has now been added as a required package-CI step in commit `5f4b7e87f4024e417a7dd0f3c2dc4ea51b121becbda5989c0f1eb0f04b7e4754`; this new exact head must pass before this ledger can be upgraded. CUDA remains outside the qualified release scope. Do not merge, publish, tag, or claim stable status from this ledger.



## Phase 60 stack-integrity update

The implementation PR stack has been restacked in dependency order so each phase is based on the immediately preceding phase's current head:

- Phase 55 → Phase 56 → Phase 57 → Phase 58 → Phase 59 → Phase 60.
- The Phase 57–60 branches were rebuilt from their current parent trees while retaining only each phase's own changed files.
- This repairs the earlier stale-parent divergence. It does not itself constitute test evidence or approval to merge.
- Release status remains **HOLD / NOT RELEASE READY** until exact-head CI, artifact/build qualification, dependency and SBOM audits, clean-install tests, recovery fault-injection, and CUDA hardware limitations are resolved and documented.


## Final cumulative qualification trigger

The Phase 60 branch is the cumulative integration head. Its integrated workflows passed on the recorded exact head, and the release-tree contract audit is now enforced by the package workflow. Re-run all relevant checks on the latest branch head before changing the decision. The branch intentionally remains a draft; no merge, tag, or publication is authorized.


## Phase 61 exact-head evidence addendum

- Python compatibility workflow `51924738551`: completed successfully, 5/5 Python versions (3.10–3.14).
- V3 package qualification workflow `51924738556`: completed successfully, 5/5 Python versions (3.10–3.14); clean wheel and sdist installs, installed-wheel suite, source parity, dependency boundary, artifact audit, license inventory, CycloneDX SBOM verification, Ruff correctness lint, and `pip-audit` all completed in the workflow.
- Storage/integration workflow `51924738638`: completed successfully, including the process, remote-worker, streaming, serving, memory, training, and model-lifecycle checks and benchmark artifacts.
- Package evidence artifacts exist for Python 3.10, 3.11, 3.12, 3.13, and 3.14.
- These results are for exact commit `280473d8721add52ee17834423759f7c3f8e2882a3285f046bfe50fc62a80eb2`. Commit `5f4b7e87f4024e417a7dd0f3c2dc4ea51b121becbda5989c0f1eb0f04b7e4754` adds the release-tree audit to package CI; the new head must be qualified before final status changes.
- CUDA hardware is not a blocker for a CPU-only experimental prerelease, but CUDA remains unqualified and unsupported for release claims until real hardware validation.
