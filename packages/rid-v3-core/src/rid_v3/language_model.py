"""Native autoregressive language-model components built on RIDPy tensors.

This compact decoder-only model uses RID-owned embeddings, causal transformer
blocks, autodiff and optimizers. It does not load pretrained weights or delegate
numerical computation to an external framework.
"""
from __future__ import annotations

from .dtype import DType
from .nn import Linear, Module
from .ops import mean, multiply, negate, sum
from .tensor import Tensor, TensorEngine
from .transformer import Embedding, LogSoftmax, PositionalEncoding, TransformerEncoder


class CausalLanguageModel(Module):
    """Compact GPT-style next-token model with causal self-attention.

    Inputs are integer token IDs shaped (batch, sequence). Outputs are
    vocabulary logits shaped (batch, sequence, vocabulary). The causal mask
    prevents each position from attending to later tokens.
    """

    def __init__(
        self, vocabulary_size: int, model_dim: int, num_layers: int,
        num_heads: int, max_sequence_length: int, *, engine: TensorEngine,
        seed: int = 0, feedforward_dim: int | None = None, dropout: float = 0.0,
    ) -> None:
        super().__init__()
        for name, value in (
            ("vocabulary_size", vocabulary_size), ("model_dim", model_dim),
            ("num_layers", num_layers), ("num_heads", num_heads),
            ("max_sequence_length", max_sequence_length),
        ):
            if type(value) is not int or value <= 0:
                raise ValueError(f"{name} must be a positive integer")
        if model_dim % num_heads:
            raise ValueError("num_heads must divide model_dim")
        if not isinstance(engine, TensorEngine):
            raise TypeError("engine must be a TensorEngine")
        if type(seed) is not int:
            raise TypeError("seed must be an integer")
        if not isinstance(dropout, (int, float)) or not 0.0 <= dropout < 1.0:
            raise ValueError("dropout must be in [0, 1)")

        self.vocabulary_size = vocabulary_size
        self.model_dim = model_dim
        self.max_sequence_length = max_sequence_length
        self.token_embedding = Embedding(
            vocabulary_size, model_dim, engine=engine, seed=seed,
        )
        self.position_encoding = PositionalEncoding(
            max_sequence_length, model_dim, engine=engine,
        )
        self.transformer = TransformerEncoder(
            num_layers, model_dim, num_heads, engine=engine, seed=seed + 1,
            feedforward_dim=feedforward_dim, dropout=float(dropout),
        )
        self.language_model_head = Linear(
            model_dim, vocabulary_size, engine=engine, seed=seed + 10_000,
        )
        self._engine = engine

    def forward(self, token_ids: Tensor) -> Tensor:
        if not isinstance(token_ids, Tensor) or token_ids.rank != 2:
            raise ValueError("token_ids must be an integer Tensor shaped (batch, sequence)")
        if token_ids.engine is not self._engine:
            raise ValueError("token_ids must share the model TensorEngine")
        if token_ids.dtype not in (DType.INT32, DType.INT64):
            raise TypeError("token_ids must use INT32 or INT64 dtype")
        batch, sequence = token_ids.shape
        if batch <= 0 or sequence <= 0:
            raise ValueError("token_ids must have non-empty batch and sequence dimensions")
        if sequence > self.max_sequence_length:
            raise ValueError("input sequence exceeds max_sequence_length")
        hidden = self.token_embedding(token_ids)
        hidden = self.position_encoding(hidden)
        hidden = self.transformer(hidden, is_causal=True)
        return self.language_model_head(hidden)


def causal_cross_entropy(logits: Tensor, targets: Tensor) -> Tensor:
    """Mean next-token negative log likelihood for batch/time/vocabulary logits.

    Targets contain one integer token ID per batch/time position. A constant
    one-hot RID tensor selects the correct log-probability; gradients flow
    through native LogSoftmax and tensor operations into model parameters.
    """
    if not isinstance(logits, Tensor) or logits.rank != 3:
        raise ValueError("logits must have shape (batch, sequence, vocabulary)")
    if not isinstance(targets, Tensor) or targets.shape != logits.shape[:2]:
        raise ValueError("targets must have shape (batch, sequence)")
    if targets.engine is not logits.engine or logits.engine is None:
        raise ValueError("logits and targets must share one TensorEngine")
    if targets.dtype not in (DType.INT32, DType.INT64):
        raise TypeError("targets must use INT32 or INT64 dtype")
    if logits.shape[0] <= 0 or logits.shape[1] <= 0 or logits.shape[2] <= 1:
        raise ValueError("logits dimensions must be non-empty and vocabulary must exceed one")

    vocabulary_size = logits.shape[-1]
    one_hot = [0.0] * logits.numel
    for position, token_id in enumerate(targets.to_flat_list()):
        if type(token_id) is not int or not 0 <= token_id < vocabulary_size:
            raise ValueError("target token ID is outside the logits vocabulary")
        one_hot[position * vocabulary_size + token_id] = 1.0
    target_tensor = Tensor.from_flat(
        one_hot, logits.shape, engine=logits.engine, dtype=logits.dtype,
    )
    log_probabilities = LogSoftmax()(logits)
    selected = sum(multiply(log_probabilities, target_tensor), axis=-1)
    return mean(negate(selected))


__all__ = ("CausalLanguageModel", "causal_cross_entropy")
