from rid_v3 import TensorEngine
from rid_v3.language_model import CausalLanguageModel, causal_cross_entropy
from rid_v3.optim import Adam
from rid_v3.text import make_next_token_dataset
from rid_v3.training_system import DataLoader, NativeTrainer


def test_byte_language_model_completes_native_training_step():
    engine = TensorEngine(64 * 1024 * 1024)
    dataset = make_next_token_dataset(
        "abababababababababababababababab", engine, 4, stride=2,
    )
    loader = DataLoader(dataset, batch_size=2, shuffle=False)
    model = CausalLanguageModel(
        vocabulary_size=256,
        model_dim=4,
        num_layers=1,
        num_heads=1,
        max_sequence_length=4,
        feedforward_dim=8,
        engine=engine,
        seed=23,
    )
    optimizer = Adam(model.parameters(), learning_rate=0.001)
    trainer = NativeTrainer(model, optimizer, causal_cross_entropy)

    inputs, targets = next(iter(loader))
    before = [parameter.tensor.to_flat_list() for parameter in model.parameters()]
    initial_loss = float(causal_cross_entropy(model(inputs), targets).item())

    trained_loss = trainer.train_batch(inputs, targets)

    after = [parameter.tensor.to_flat_list() for parameter in model.parameters()]
    assert initial_loss > 0.0
    assert trained_loss > 0.0
    assert optimizer.step_count == 1
    assert trainer.history.steps == 1
    assert any(old != new for old, new in zip(before, after, strict=True))
    assert all(parameter.grad is not None for parameter in model.parameters())
