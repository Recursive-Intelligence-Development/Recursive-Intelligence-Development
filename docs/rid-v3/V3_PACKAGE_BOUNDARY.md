# RID V3 Core package boundary

**Previously published experimental distribution:** `rid-v3-core==0.1.1`  
**Current published distribution:** `ridpy==3.2.0`  
**Release candidate:** `ridpy==3.3.0` (not yet tagged or published)  
**Public import namespace:** `rid.*`  
**Source root:** `packages/rid-v3-core/src/rid`

RID V3 is the primary Python implementation of the RID AI model-development framework. The separately named `ridpy-v2` distribution preserves the V2 compatibility provider. The V3 package owns its build metadata, public `rid.*` source inventory, tests, license, dependency audit, artifact audit, SBOM, license inventory, and protected release workflow.

## Runtime boundary

The package has no mandatory third-party runtime dependencies. Its implementation must not import legacy RID modules or external numerical/autodiff runtimes such as NumPy, PyTorch, TensorFlow, JAX, SciPy, Keras, scikit-learn, or PyTorch Geometric.

The scalar CPU reference backend defines semantics. The optional native CPU extension is a limited optimization for documented operations; it is not a separate numerical runtime. The optional CUDA adapter is not integrated into TensorEngine storage or general operator dispatch and is not a supported general GPU backend.

## Source and artifact qualification

The reviewed-copy strategy from the ten-module `prototypes/rid_v3` baseline is recorded in `SOURCE_MANIFEST.json`. The parity checker verifies source blobs against the declared provenance commit and verifies permitted namespace rewrites and additive package extensions.

The package qualification workflow builds and audits wheel and source distributions on Python 3.10–3.14, installs artifacts in clean environments, checks the runtime import boundary, runs the installed-package qualification suite, and generates license and SBOM evidence. Exact-tag release qualification additionally verifies artifact hashes, signed build provenance, and all five Python-version evidence bundles.

## Scope limitations

RIDPy V3 provides the native implementation of the RID AI model-development framework; it is not a complete autonomous recursive self-improvement system or production AI platform. Distributed execution is an engineering foundation, not a production cluster scheduler. Process workers are not a security sandbox. Remote HMAC authentication does not encrypt transport; TLS or a trusted network is required. Serving is in-process and does not expose a network listener. Multimodal support is limited to typed containers, padded batches, masks, and simple fusion foundations. Memory budgets track logical RID-managed payload reservations, not process RSS.

The first stable release was 3.0.0. The 3.3.0 release candidate aligns the published distribution with the public `rid.*` namespace. The historical 0.1.1 package and its evidence must not be relabelled as stable-release evidence.
