"""Train a small byte-level language model using only RIDPy.

Run from an installed RIDPy environment:
    python examples/rid_ai/train_bytes.py corpus.txt --epochs 3
"""
from __future__ import annotations

import argparse
from pathlib import Path

from rid_v3 import TensorEngine
from rid_v3.language_model import CausalLanguageModel, causal_cross_entropy
from rid_v3.optim import Adam
from rid_v3.text import make_next_token_dataset
from rid_v3.training_system import DataLoader, NativeTrainer, save_checkpoint


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("corpus", type=Path, help="UTF-8 training text file")
    parser.add_argument("--epochs", type=int, default=3)
    parser.add_argument("--sequence-length", type=int, default=32)
    parser.add_argument("--stride", type=int, default=16)
    parser.add_argument("--batch-size", type=int, default=4)
    parser.add_argument("--model-dim", type=int, default=16)
    parser.add_argument("--layers", type=int, default=1)
    parser.add_argument("--heads", type=int, default=2)
    parser.add_argument("--learning-rate", type=float, default=0.001)
    parser.add_argument("--memory-mib", type=int, default=512)
    parser.add_argument("--seed", type=int, default=17)
    parser.add_argument("--checkpoint", type=Path, default=Path("rid-ai-byte-model.ridckpt"))
    args = parser.parse_args()

    if args.epochs <= 0 or args.batch_size <= 0 or args.memory_mib <= 0:
        parser.error("epochs, batch-size, and memory-mib must be positive")
    if args.model_dim <= 0 or args.heads <= 0 or args.model_dim % args.heads:
        parser.error("model-dim must be positive and divisible by heads")

    corpus = args.corpus.read_text(encoding="utf-8")
    engine = TensorEngine(args.memory_mib * 1024 * 1024)
    dataset = make_next_token_dataset(
        corpus, engine, args.sequence_length, stride=args.stride,
    )
    loader = DataLoader(dataset, args.batch_size, shuffle=True, seed=args.seed)
    model = CausalLanguageModel(
        vocabulary_size=256,
        model_dim=args.model_dim,
        num_layers=args.layers,
        num_heads=args.heads,
        max_sequence_length=args.sequence_length,
        engine=engine,
        seed=args.seed,
    )
    optimizer = Adam(model.parameters(), learning_rate=args.learning_rate)
    trainer = NativeTrainer(model, optimizer, causal_cross_entropy)

    print(
        f"RID AI byte model: {len(dataset)} windows, "
        f"{len(model.parameters())} parameter tensors, "
        f"{sum(parameter.tensor.numel for parameter in model.parameters())} parameters"
    )
    for epoch in range(args.epochs):
        loader.set_epoch(epoch)
        losses = [trainer.train_batch(inputs, targets) for inputs, targets in loader]
        if not losses:
            raise RuntimeError("training loader produced no batches")
        mean_loss = sum(losses) / len(losses)
        print(f"epoch {epoch + 1}/{args.epochs}: train_loss={mean_loss:.6f}")

    checkpoint = save_checkpoint(
        model, optimizer, epoch=args.epochs, step=trainer.history.steps,
        sampler=loader.sampler,
    )
    args.checkpoint.write_bytes(checkpoint)
    print(f"checkpoint saved: {args.checkpoint}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
