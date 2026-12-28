# RIDPy — stable 3.0.0 release candidate

This project builds the sole supported Python distribution in this repository: ridpy. Both the distribution and the public Python import namespace are ridpy. The stable ridpy 3.0.0 release is a candidate and has not yet been published.

## Installation

Install the candidate from the repository root:

```bash
python -m pip install ./packages/rid-v3-core
```

Then use the public package name:

```python
import ridpy

engine = ridpy.TensorEngine(memory_limit_bytes=1024 * 1024)
x = engine.tensor([1.0, 2.0], (2,), dtype=ridpy.DType.FLOAT64, requires_grad=True)
ridpy.sum(ridpy.add(x, x)).backward()
print(x.grad.to_flat_list())
```

The public top-level API is defined by the implementation's stable facade. Experimental submodules are also reachable through the ridpy package namespace, but remain outside the stable top-level compatibility guarantee unless explicitly documented otherwise.

The package has no mandatory third-party numerical or autodiff runtime. It targets Python 3.10–3.14. Stable publication requires exact-tag qualification and verified release provenance; this candidate has not yet been published.

## Runtime and security boundaries

RIDPy is a research core, not a complete autonomous recursive self-improvement system or a production cluster scheduler. Serving is in-process; process workers are not a security sandbox; HMAC-authenticated remote traffic is not encrypted and requires TLS or a trusted network. The optional CUDA adapter is not integrated into general TensorEngine dispatch and no general GPU acceleration is claimed.
