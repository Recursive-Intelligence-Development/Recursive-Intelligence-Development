# RID V3 WebAssembly backend

## Scope of this milestone

RID's optional `wasm` backend compiles and executes RID-owned WebAssembly
kernels through Wasmtime. The first qualified slice runs floating-point
`dot` and rank-two `matmul` operations in WebAssembly linear memory.

This is a real WebAssembly execution path, not a CPU implementation labelled
as WASM. The current backend is deliberately hybrid: generic unary/binary
callbacks, reductions, contractions, and non-floating dtypes use the
deterministic RID CPU reference backend. Do not describe this milestone as a
fully device-resident or all-operator WASM inference engine.

## Install and select

The core RIDPy installation remains dependency-free. Install the optional
runtime only when WASM execution is wanted:

```bash
python -m pip install --upgrade "ridpy[wasm]"
```

For a source checkout:

```bash
python -m pip install --upgrade ".[wasm]"
```

Select the backend in the current execution context:

```python
from rid_v3.kernels import enable_wasm_backend, backend_info

enable_wasm_backend()
print(backend_info())
```

The backend is registered lazily. Importing `rid_v3` or the normal CPU tensor
path does not import Wasmtime or require the optional package.

## Numerical and memory contract

- Inputs are read in logical tensor order, so strided views are supported.
- Floating-point values are marshalled as little-endian IEEE-754 binary64.
- Dot and matrix multiplication execute in the compiled WebAssembly module.
- Integer and boolean contraction operations retain CPU reference semantics.
- Generic scalar callback kernels remain on the CPU reference path.
- A single invocation is limited to 256 MiB of WebAssembly linear memory.
- The first implementation is deterministic and single-store serialized.
- CPU ↔ WASM parity tests use strict floating-point tolerances and include
  strided views, zero-inner-dimension matmul, and integer fallback.

The host-to-WASM copy is intentional in this first version. It is a portable
correctness milestone, not a claim of lower latency than the CPU reference.
Benchmarks must include marshalling and invocation overhead.

## CPU reference benchmark

Run the parity-first benchmark after installing the optional extra:

```bash
python benchmarks/rid_v3/benchmark_wasm_kernels.py \
  --sizes 16 32 64 128 \
  --iterations 5 \
  --output wasm-kernel-benchmark.json
```

The report records CPU-reference median time, WASM median time including
host-to-WASM marshalling, speedup, maximum absolute error, and parity status.
Do not omit marshalling from performance claims.

## Qualification status

The package qualification workflow installs Wasmtime and runs the actual
module-execution parity tests across the supported Python matrix. This backend
must pass those tests before it is treated as a released RIDPy capability.

WebGPU is a separate future backend and is not implemented by this document.
