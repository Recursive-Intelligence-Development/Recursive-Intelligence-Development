from ridpy import (
    ByteTokenizer, DType, RIDGPT, TensorEngine, language_model_loss,
)


def test_byte_tokenizer_round_trip():
    tokenizer = ByteTokenizer()
    source = "RID learns. Καλημέρα. नमस्ते."
    assert tokenizer.decode(tokenizer.encode(source)) == source


def test_rid_gpt_forward_loss_backward_and_generation():
    engine = TensorEngine(memory_limit_bytes=256 * 1024 * 1024)
    model = RIDGPT(
        engine=engine,
        width=8,
        heads=2,
        layers=1,
        context_length=4,
        dropout=0.0,
        seed=17,
    )
    tokens = engine.tensor([1, 40, 41, 42], (1, 4), dtype=DType.INT64)
    targets = engine.tensor([40, 41, 42, 43], (1, 4), dtype=DType.INT64)

    logits = model(tokens)
    assert logits.shape == (1, 4, ByteTokenizer.VOCABULARY_SIZE)
    assert model.parameter_count() > 0

    loss = language_model_loss(logits, targets)
    assert loss.shape == ()
    assert loss.to_flat_list()[0] > 0.0
    loss.backward()

    assert any(parameter.grad is not None for parameter in model.parameters())

    generated = model.generate(tokens, max_new_tokens=1, seed=9)
    assert generated.shape == (1, 5)


def test_language_model_rejects_invalid_token_shape():
    engine = TensorEngine(memory_limit_bytes=64 * 1024 * 1024)
    model = RIDGPT(
        engine=engine, width=8, heads=2, layers=1,
        context_length=4, dropout=0.0,
    )
    invalid = engine.tensor([1, 2, 3], (3,), dtype=DType.INT64)
    try:
        model(invalid)
    except ValueError as error:
        assert "shape" in str(error)
    else:
        raise AssertionError("rank-one token input must be rejected")
