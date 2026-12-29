"""Public import namespace smoke tests."""

from ridpy import Adam, DType, Linear, MSELoss, ReLU, Sequential, TensorEngine


def test_ridpy_exports_native_trainable_model_api():
    engine = TensorEngine(memory_limit_bytes=1024 * 1024)
    model = Sequential(
        Linear(2, 4, engine=engine, seed=7),
        ReLU(),
        Linear(4, 1, engine=engine, seed=11),
    )
    inputs = engine.tensor([[0.0, 1.0], [1.0, 0.0]], (2, 2), dtype=DType.FLOAT64)
    targets = engine.tensor([[1.0], [0.0]], (2, 1), dtype=DType.FLOAT64)

    prediction = model(inputs)
    loss = MSELoss()(prediction, targets)
    loss.backward()

    optimizer = Adam(model.parameters(), learning_rate=0.01)
    optimizer.step()

    assert prediction.shape == (2, 1)
    assert loss.shape == ()
    assert optimizer.step_count == 1
