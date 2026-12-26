# RID v3 release-readiness evidence ledger

**Assessment: CPU-only experimental prerelease qualification passed on exact head `1d179aa96de19eac9c81ebfeb1991120bfe03592076dcaac824df8a603bac4e2`.** This ledger distinguishes a CPU-only experimental prerelease from any CUDA hardware claim. It is not approval to merge, publish, or make a stable-release claim.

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

**CPU-only experimental prerelease candidate: qualified.** On exact head `1d179aa96de19eac9c81ebfeb1991120bfe03592076dcaac824df8a603bac4e2`: Python compatibility workflow `51989250851` passed 5/5; package qualification workflow `51989250872` passed 5/5, including the release-tree audit, clean wheel/sdist installs, installed-wheel suites, source parity, dependency boundaries, artifact audit, license inventory, CycloneDX SBOM verification, Ruff correctness lint, and `pip-audit`; storage/integration workflow `51989250906` passed. Package evidence artifacts were uploaded for all five Python versions. The full repository test suite, process/remote worker tests, recovery and streaming tests, serving, memory, training, and model lifecycle checks passed. The audited build/test requirements had no known vulnerabilities. CUDA remains an unqualified optional adapter and is excluded from supported release claims; no hardware pass is claimed. RID v3 remains experimental `0.1.0`, not stable or production-ready. No merge, tag, publication, or release was performed.



## Phase 60 stack-integrity update

The implementation PR stack has been restacked in dependency order so each phase is based on the immediately preceding phase's current head:

- Phase 55 → Phase 56 → Phase 57 → Phase 58 → Phase 59 → Phase 60.
- The Phase 57–60 branches were rebuilt from their current parent trees while retaining only each phase's own changed files.
- This repairs the earlier stale-parent divergence. It does not itself constitute approval to merge.
- The CPU-only experimental prerelease qualification is recorded below. CUDA remains explicitly unqualified and outside the supported release surface.


## Final cumulative qualification trigger

The Phase 60 branch is the cumulative integration head. Its integrated workflows passed on the recorded exact head, and the release-tree contract audit is now enforced by the package workflow. The exact-head compatibility, package, and storage workflows passed; the release-tree contract audit is enforced in package CI. The branch intentionally remains a draft; no merge, tag, or publication is authorized.


## Phase 61 exact-head evidence addendum

- Python compatibility workflow `51989250851`: completed successfully, 5/5 Python versions (3.10–3.14).
- V3 package qualification workflow `51989250872`: completed successfully, 5/5 Python versions (3.10–3.14); release-tree audit, source parity, runtime dependency boundary, full package suite, wheel/sdist build and audits, clean installs, SBOM/license checks, static correctness lint, and `pip-audit` all passed.
- Storage/integration workflow `51989250906`: completed successfully, including the full repository suite, storage comparison, process and remote worker tests, streaming, serving, memory, training, model lifecycle, and benchmark artifacts.
- Package evidence artifacts exist for Python 3.10, 3.11, 3.12, 3.13, and 3.14.
- PR #338 changes no root `pyproject.toml`, `MANIFEST.in`, or V2 publication workflow; the V2 package boundary remains intact.
- CUDA hardware is not a blocker for this CPU-only experimental prerelease. CUDA remains unqualified and excluded from supported release claims until real hardware validation.
