"""Optional WebAssembly kernels executed by the Wasmtime runtime.

The first qualified WASM slice accelerates floating-point dot and matrix
multiplication. Other kernel operations and non-floating dtypes deliberately
delegate to the deterministic RID CPU reference implementation.
"""
from __future__ import annotations

import math
import struct
import threading

from rid_v3.dtype import DType
from rid_v3.kernels import ReferenceCPUBackend
from rid_v3.tensor import Tensor


class WasmUnavailableError(RuntimeError):
    """Raised when the optional Wasmtime runtime is not installed."""


_WAT = r"""
(module
  (memory (export "memory") 1)
  (func (export "dot") (param $a i32) (param $b i32) (param $n i32) (result f64)
    (local $i i32) (local $acc f64)
    (local.set $i (i32.const 0))
    (local.set $acc (f64.const 0))
    (block $done
      (loop $again
        (br_if $done (i32.ge_u (local.get $i) (local.get $n)))
        (local.set $acc
          (f64.add (local.get $acc)
            (f64.mul
              (f64.load (i32.add (local.get $a) (i32.mul (local.get $i) (i32.const 8))))
              (f64.load (i32.add (local.get $b) (i32.mul (local.get $i) (i32.const 8)))))))
        (local.set $i (i32.add (local.get $i) (i32.const 1)))
        (br $again)))
    (local.get $acc))
  (func (export "matmul")
    (param $a i32) (param $b i32) (param $out i32)
    (param $rows i32) (param $inner i32) (param $cols i32)
    (local $i i32) (local $j i32) (local $k i32)
    (local $ai i32) (local $bi i32) (local $oi i32) (local $acc f64)
    (local.set $i (i32.const 0))
    (block $rows_done
      (loop $rows_loop
        (br_if $rows_done (i32.ge_u (local.get $i) (local.get $rows)))
        (local.set $j (i32.const 0))
        (block $cols_done
          (loop $cols_loop
            (br_if $cols_done (i32.ge_u (local.get $j) (local.get $cols)))
            (local.set $k (i32.const 0))
            (local.set $acc (f64.const 0))
            (block $inner_done
              (loop $inner_loop
                (br_if $inner_done (i32.ge_u (local.get $k) (local.get $inner)))
                (local.set $ai
                  (i32.mul
                    (i32.add (i32.mul (local.get $i) (local.get $inner)) (local.get $k))
                    (i32.const 8)))
                (local.set $bi
                  (i32.mul
                    (i32.add (i32.mul (local.get $k) (local.get $cols)) (local.get $j))
                    (i32.const 8)))
                (local.set $acc
                  (f64.add (local.get $acc)
                    (f64.mul
                      (f64.load (i32.add (local.get $a) (local.get $ai))
                      )
                      (f64.load (i32.add (local.get $b) (local.get $bi)))))))
                (local.set $k (i32.add (local.get $k) (i32.const 1)))
                (br $inner_loop)))
            (local.set $oi
              (i32.mul
                (i32.add (i32.mul (local.get $i) (local.get $cols)) (local.get $j))
                (i32.const 8)))
            (f64.store (i32.add (local.get $out) (local.get $oi)) (local.get $acc))
            (local.set $j (i32.add (local.get $j) (i32.const 1)))
            (br $cols_loop)))
        (local.set $i (i32.add (local.get $i) (i32.const 1)))
        (br $rows_loop)))
    )
)"""


class WasmBackend(ReferenceCPUBackend):
    """RID kernel backend using genuine WebAssembly for floating-point contractions.

    The Wasmtime module performs the dot and matmul arithmetic in WebAssembly
    linear memory. Generic scalar callbacks remain on the CPU reference path.
    """

    _MAX_LINEAR_MEMORY = 256 * 1024 * 1024

    def __init__(self) -> None:
        try:
            import wasmtime
        except ImportError as exc:
            raise WasmUnavailableError(
                "install RIDPy with the optional 'wasm' extra to use WebAssembly kernels"
            ) from exc
        self._wasmtime = wasmtime
        self._engine = wasmtime.Engine()
        self._store = wasmtime.Store(self._engine)
        try:
            module = wasmtime.Module(self._engine, _WAT)
            instance = wasmtime.Instance(self._store, module, [])
            exports = instance.exports(self._store)
            self._memory = exports["memory"]
            self._dot = exports["dot"]
            self._matmul = exports["matmul"]
        except Exception as exc:
            raise RuntimeError("failed to compile or instantiate RID WebAssembly kernels") from exc
        self._lock = threading.RLock()

    @property
    def name(self) -> str:
        return "wasm"

    @staticmethod
    def is_available() -> bool:
        try:
            import wasmtime  # noqa: F401
        except ImportError:
            return False
        return True

    @staticmethod
    def _float_values(tensor: Tensor) -> list[float]:
        values = [float(tensor._read_flat(index)) for index in range(tensor.numel)]
        if any(not math.isfinite(value) for value in values):
            raise ValueError("WASM floating-point kernels require finite tensor values")
        return values

    def _ensure_memory(self, required: int) -> None:
        if required > self._MAX_LINEAR_MEMORY:
            raise ValueError("WASM kernel input exceeds the 256 MiB linear-memory limit")
        current = self._memory.data_len(self._store)
        if required > current:
            pages = (required - current + 65535) // 65536
            self._memory.grow(self._store, pages)

    def dot(self, left: Tensor, right: Tensor):
        self._validate_tensor(left)
        self._validate_tensor(right)
        if left.rank != 1 or right.rank != 1 or left.shape != right.shape:
            raise ValueError("dot kernel requires equal-length rank-one tensors")
        if left.engine is not right.engine:
            raise ValueError("contraction operands must share a TensorEngine")
        if left.dtype not in (DType.FLOAT32, DType.FLOAT64) or right.dtype not in (
            DType.FLOAT32, DType.FLOAT64
        ):
            return super().dot(left, right)
        a, b = self._float_values(left), self._float_values(right)
        with self._lock:
            self._ensure_memory((len(a) + len(b)) * 8)
            self._memory.write(self._store, struct.pack(f"<{len(a)}d", *a), 0)
            b_offset = len(a) * 8
            self._memory.write(self._store, struct.pack(f"<{len(b)}d", *b), b_offset)
            return float(self._dot(self._store, 0, b_offset, len(a)))

    def matmul(self, left: Tensor, right: Tensor, rows: int, inner: int, columns: int):
        self._validate_tensor(left)
        self._validate_tensor(right)
        if left.engine is not right.engine:
            raise ValueError("contraction operands must share a TensorEngine")
        if left.rank != 2 or right.rank != 2:
            raise ValueError("matmul kernel requires rank-two tensors")
        if left.shape != (rows, inner) or right.shape != (inner, columns):
            raise ValueError("matmul kernel dimensions do not match operand shapes")
        if any(type(value) is not int or value < 0 or value > 0x7FFFFFFF
               for value in (rows, inner, columns)):
            raise ValueError("WASM matmul dimensions exceed the i32 index range")
        if left.dtype not in (DType.FLOAT32, DType.FLOAT64) or right.dtype not in (
            DType.FLOAT32, DType.FLOAT64
        ):
            return super().matmul(left, right, rows, inner, columns)
        a, b = self._float_values(left), self._float_values(right)
        count_a, count_b, count_out = len(a), len(b), rows * columns
        a_offset, b_offset, out_offset = 0, count_a * 8, (count_a + count_b) * 8
        required = (count_a + count_b + count_out) * 8
        with self._lock:
            self._ensure_memory(required)
            self._memory.write(self._store, struct.pack(f"<{count_a}d", *a), a_offset)
            self._memory.write(self._store, struct.pack(f"<{count_b}d", *b), b_offset)
            self._matmul(self._store, a_offset, b_offset, out_offset, rows, inner, columns)
            raw = self._memory.read(self._store, out_offset, out_offset + count_out * 8)
        return iter(struct.unpack(f"<{count_out}d", raw))
