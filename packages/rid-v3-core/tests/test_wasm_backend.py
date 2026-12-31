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



def test_cpu_and_wasm_match_transformer_logits_and_greedy_generation():
    from rid_v3.autograd import no_grad
    from rid_v3.kernels import enable_wasm_backend, select_backend
    from rid_v3.nn import Linear
    from rid_v3.transformer import Embedding, TransformerDecoder

    engine = TensorEngine(64 * 1024 * 1024)
    embedding = Embedding(16, 8, engine=engine, seed=47)
    decoder = TransformerDecoder(
        1, 8, 2, engine=engine, seed=53, feedforward_dim=16,
    )
    projection = Linear(8, 16, engine=engine, seed=59)
    memory_ids = engine.tensor([1, 2, 3], (1, 3), dtype=DType.INT64)
    memory = embedding(memory_ids)
    tokens = [1, 2, 3, 4, 5]

    def forward(token_ids):
        ids = engine.tensor(token_ids, (1, len(token_ids)), dtype=DType.INT64)
        hidden = decoder(embedding(ids), memory)
        return projection(hidden).to_flat_list()

    previous = select_backend("reference")
    try:
        with no_grad():
            cpu_logits = forward(tokens)
        enable_wasm_backend(select=False)
        select_backend("wasm")
        with no_grad():
            wasm_logits = forward(tokens)
        assert wasm_logits == pytest.approx(cpu_logits, rel=1e-8, abs=1e-8)

        def greedy_generate(backend_name):
            select_backend(backend_name)
            result = list(tokens)
            with no_grad():
                for _ in range(5):
                    logits = forward(result[-8:])
                    last = logits[-16:]
                    result.append(max(range(len(last)), key=last.__getitem__))
            return result

        assert greedy_generate("wasm") == greedy_generate("reference")
    finally:
        select_backend(previous)
