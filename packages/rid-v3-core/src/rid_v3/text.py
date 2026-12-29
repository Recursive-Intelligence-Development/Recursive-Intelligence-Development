"""Byte-level text tokenization and next-token dataset construction for RID AI.

The tokenizer is deliberately small and deterministic: every UTF-8 byte maps
to exactly one token ID in [0, 255]. No vocabulary training, external tokenizer,
pretrained asset, or third-party numerical runtime is required.
"""
from __future__ import annotations

from collections.abc import Iterable

from .dtype import DType
from .tensor import TensorEngine
from .training_system import TensorDataset


class ByteTokenizer:
    """Reversible UTF-8 byte tokenizer with a fixed 256-token vocabulary."""

    vocabulary_size = 256

    def encode(self, text: str) -> list[int]:
        """Encode text as UTF-8 byte IDs."""
        if not isinstance(text, str):
            raise TypeError("text must be a string")
        return list(text.encode("utf-8"))

    def decode(self, token_ids: Iterable[int]) -> str:
        """Decode byte IDs as UTF-8, rejecting invalid IDs and invalid UTF-8."""
        if isinstance(token_ids, (str, bytes, bytearray)):
            if isinstance(token_ids, str):
                raise TypeError("token_ids must be an iterable of integer IDs")
            values = bytes(token_ids)
        else:
            try:
                iterator = iter(token_ids)
            except TypeError as exc:
                raise TypeError("token_ids must be an iterable of integer IDs") from exc
            decoded = bytearray()
            for index, token_id in enumerate(iterator):
                if type(token_id) is not int:
                    raise TypeError(f"token ID at index {index} must be an integer")
                if not 0 <= token_id < self.vocabulary_size:
                    raise ValueError(f"token ID at index {index} is outside the byte vocabulary")
                decoded.append(token_id)
            values = bytes(decoded)
        return values.decode("utf-8", errors="strict")


def make_next_token_dataset(
    text: str,
    engine: TensorEngine,
    sequence_length: int,
    *,
    stride: int | None = None,
    tokenizer: ByteTokenizer | None = None,
) -> TensorDataset:
    """Create overlapping (context, next-token targets) windows from text.

    Each sample contains exactly sequence_length input bytes and the same
    number of targets shifted one byte to the right. A stride equal to the
    sequence length produces non-overlapping context windows; smaller strides
    create overlapping windows. Incomplete trailing windows are discarded.
    """
    if not isinstance(engine, TensorEngine):
        raise TypeError("engine must be a TensorEngine")
    if type(sequence_length) is not int or sequence_length <= 0:
        raise ValueError("sequence_length must be a positive integer")
    selected_stride = sequence_length if stride is None else stride
    if type(selected_stride) is not int or selected_stride <= 0:
        raise ValueError("stride must be a positive integer")
    selected_tokenizer = ByteTokenizer() if tokenizer is None else tokenizer
    if not isinstance(selected_tokenizer, ByteTokenizer):
        raise TypeError("tokenizer must be a ByteTokenizer")

    token_ids = selected_tokenizer.encode(text)
    if len(token_ids) <= sequence_length:
        raise ValueError(
            "text must contain at least sequence_length + 1 UTF-8 bytes"
        )

    starts = range(0, len(token_ids) - sequence_length, selected_stride)
    input_values: list[int] = []
    target_values: list[int] = []
    sample_count = 0
    for start in starts:
        end = start + sequence_length
        input_values.extend(token_ids[start:end])
        target_values.extend(token_ids[start + 1:end + 1])
        sample_count += 1

    inputs = engine.tensor(
        input_values, (sample_count, sequence_length), dtype=DType.INT64,
    )
    targets = engine.tensor(
        target_values, (sample_count, sequence_length), dtype=DType.INT64,
    )
    return TensorDataset(inputs, targets)


__all__ = ("ByteTokenizer", "make_next_token_dataset")
