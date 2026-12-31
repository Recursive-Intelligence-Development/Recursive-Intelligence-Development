"""WebAssembly kernel parity tests; arithmetic runs inside Wasmtime when installed."""
import pytest

wasmtime = pytest.importorskip("wasmtime")

from rid_v3 import DType, TensorEngine
from rid_v3.ops import slice_view
from rid_v3.backends.wasm import WasmBackend
from rid_v3.kernels import ReferenceCPUBackend


def test_wasm_dot_and_matmul_match_cpu_reference():
    engine = TensorEngine(8_000_000)
    left = engine.tensor([1.25, -2.0, 3.5, 4.0, 0.5, -1.0], (2, 3), dtype=DType.FLOAT64)
    right = engine.tensor([2.0, 1.0, -3.0, 0.5, 4.0, -2.0], (3, 2), dtype=DType.FLOAT64)
    vector_a = engine.tensor([1.25, -2.0, 3.5], (3,), dtype=DType.FLOAT64)
    vector_b = engine.tensor([-1.0, 0.5, 2.0], (3,), dtype=DType.FLOAT64)

    cpu = ReferenceCPUBackend()
    wasm = WasmBackend()
    assert wasm.dot(vector_a, vector_b) == pytest.approx(cpu.dot(vector_a, vector_b), rel=1e-12, abs=1e-12)
    assert list(wasm.matmul(left, right, 2, 3, 2)) == pytest.approx(
        list(cpu.matmul(left, right, 2, 3, 2)), rel=1e-12, abs=1e-12,
    )


def test_wasm_backend_handles_strided_views_and_empty_contractions():
    engine = TensorEngine(8_000_000)
    base = engine.tensor([1.0, 90.0, 2.0, 90.0, 3.0, 90.0], (6,), dtype=DType.FLOAT64)
    view = slice_view(base, slice(None, None, 2))
    other = engine.tensor([4.0, 5.0, 6.0], (3,), dtype=DType.FLOAT64)
    wasm = WasmBackend()
    cpu = ReferenceCPUBackend()
    assert wasm.dot(view, other) == pytest.approx(cpu.dot(view, other))
    empty_left = engine.tensor([], (2, 0), dtype=DType.FLOAT64)
    empty_right = engine.tensor([], (0, 3), dtype=DType.FLOAT64)
    assert list(wasm.matmul(empty_left, empty_right, 2, 0, 3)) == [0.0] * 6


def test_wasm_backend_uses_reference_for_integer_dtypes():
    engine = TensorEngine(8_000_000)
    left = engine.tensor([1, 2, 3, 4], (2, 2), dtype=DType.INT64)
    right = engine.tensor([5, 6, 7, 8], (2, 2), dtype=DType.INT64)
    wasm = WasmBackend()
    cpu = ReferenceCPUBackend()
    assert list(wasm.matmul(left, right, 2, 2, 2)) == list(cpu.matmul(left, right, 2, 2, 2))


def test_wasm_registry_selects_real_wasm_backend():
    from rid_v3.kernels import enable_wasm_backend, get_backend, select_backend

    previous = select_backend("reference")
    try:
        enable_wasm_backend()
        assert get_backend().name == "wasm"
    finally:
        select_backend(previous)


def test_wasm_backend_rejects_dimensions_outside_wasm32_range():
    engine = TensorEngine(1024)
    huge = engine.tensor([], (2**31, 0), dtype=DType.FLOAT64)
    empty = engine.tensor([], (0, 0), dtype=DType.FLOAT64)
    with pytest.raises(ValueError, match="i32 index range"):
        list(WasmBackend().matmul(huge, empty, 2**31, 0, 0))
