import math

from rid_v3 import DType, TensorEngine
from rid_v3.language_model import CausalLanguageModel, causal_cross_entropy


def _small_model():
    engine = TensorEngine(64 * 1024 * 1024)
    model = CausalLanguageModel(
        vocabulary_size=32, model_dim=8, num_layers=1, num_heads=2,
        max_sequence_length=8, feedforward_dim=16, engine=engine, seed=17,
    )
    return engine, model


def test_causal_language_model_forward_and_native_backward():
    engine, model = _small_model()
    tokens = engine.tensor([1, 2, 3, 4, 5, 6], (2, 3), dtype=DType.INT64)
    targets = engine.tensor([2, 3, 4, 6, 7, 8], (2, 3), dtype=DType.INT64)

    logits = model(tokens)
    assert logits.shape == (2, 3, 32)
    assert all(math.isfinite(value) for value in logits.to_flat_list())

    loss = causal_cross_entropy(logits, targets)
    assert loss.rank == 0
    assert math.isfinite(float(loss.item()))
    loss.backward()
    parameters = model.parameters()
    assert parameters
    assert all(parameter.grad is not None for parameter in parameters)
    assert all(
        math.isfinite(value)
        for parameter in parameters
        for value in parameter.grad.to_flat_list()
    )


def test_causal_language_model_cannot_see_future_tokens():
    engine, model = _small_model()
    model.eval()
    first = engine.tensor([1, 2, 3, 4], (1, 4), dtype=DType.INT64)
    changed_future = engine.tensor([1, 2, 29, 30], (1, 4), dtype=DType.INT64)

    first_logits = model(first).to_flat_list()
    changed_logits = model(changed_future).to_flat_list()
    # The first two positions have identical visible context in both inputs.
    for position in range(2):
        start = position * 32
        for index in range(32):
            assert math.isclose(
                first_logits[start + index], changed_logits[start + index],
                rel_tol=1e-10, abs_tol=1e-10,
            )


def test_causal_cross_entropy_rejects_out_of_range_targets():
    engine, _ = _small_model()
    logits = engine.tensor([0.0] * 12, (1, 2, 6))
    targets = engine.tensor([1, 6], (1, 2), dtype=DType.INT64)
    try:
        causal_cross_entropy(logits, targets)
    except ValueError as error:
        assert "outside" in str(error)
    else:
        raise AssertionError("out-of-range target should be rejected")
