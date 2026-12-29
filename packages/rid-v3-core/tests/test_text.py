import pytest

from rid_v3 import DType, TensorEngine
from rid_v3.text import ByteTokenizer, make_next_token_dataset


def test_byte_tokenizer_round_trips_ascii_and_unicode():
    tokenizer = ByteTokenizer()
    text = "RID learns: മലയാളം 🚀"
    token_ids = tokenizer.encode(text)

    assert tokenizer.vocabulary_size == 256
    assert token_ids == list(text.encode("utf-8"))
    assert tokenizer.decode(token_ids) == text


def test_byte_tokenizer_rejects_invalid_ids_and_types():
    tokenizer = ByteTokenizer()

    with pytest.raises(TypeError):
        tokenizer.encode(b"not text")
    with pytest.raises(TypeError):
        tokenizer.decode("123")
    with pytest.raises(TypeError):
        tokenizer.decode([65, True])
    with pytest.raises(ValueError):
        tokenizer.decode([256])
    with pytest.raises(UnicodeDecodeError):
        tokenizer.decode([255])


def test_next_token_dataset_has_shifted_targets_and_expected_shapes():
    engine = TensorEngine(8 * 1024 * 1024)
    dataset = make_next_token_dataset("abcdefghij", engine, 3, stride=2)

    assert len(dataset) == 4
    inputs, targets = dataset.tensors
    assert inputs.shape == (4, 3)
    assert targets.shape == (4, 3)
    assert inputs.dtype is DType.INT64
    assert targets.dtype is DType.INT64
    assert inputs.to_flat_list() == list(b"abc") + list(b"cde") + list(b"efg") + list(b"ghi")
    assert targets.to_flat_list() == list(b"bcd") + list(b"def") + list(b"fgh") + list(b"hij")


def test_next_token_dataset_defaults_to_non_overlapping_windows():
    engine = TensorEngine(8 * 1024 * 1024)
    dataset = make_next_token_dataset("abcdefghij", engine, 3)

    assert len(dataset) == 3
    assert dataset.tensors[0].to_flat_list() == list(b"abc") + list(b"def") + list(b"ghi")


def test_next_token_dataset_rejects_short_text_and_invalid_configuration():
    engine = TensorEngine(8 * 1024 * 1024)

    with pytest.raises(ValueError, match="sequence_length"):
        make_next_token_dataset("abc", engine, 3)
    with pytest.raises(ValueError, match="sequence_length"):
        make_next_token_dataset("abcdef", engine, 0)
    with pytest.raises(ValueError, match="stride"):
        make_next_token_dataset("abcdef", engine, 2, stride=0)
    with pytest.raises(TypeError, match="TensorEngine"):
        make_next_token_dataset("abcdef", object(), 2)
