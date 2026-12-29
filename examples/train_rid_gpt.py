#!/usr/bin/env python3
"""Train a decoder-only RID-GPT language model from a plain-text corpus.

Example:
  python examples/train_rid_gpt.py --data data/train.txt --steps 2000
"""
from __future__ import annotations

import argparse
import random
import time
from pathlib import Path

from ridpy import (
    AdamW,
    ByteTokenizer,
    DType,
    RIDGPT,
    TensorEngine,
    language_model_loss,
    load_checkpoint,
    save_checkpoint,
)
from ridpy.autograd import no_grad


def parse_args():
    parser = argparse.ArgumentParser(description="Train RID-GPT from scratch.")
    parser.add_argument("--data", type=Path, required=True, help="UTF-8 training text file")
    parser.add_argument("--checkpoint", type=Path, default=Path("checkpoints/rid-gpt.json"))
    parser.add_argument("--steps", type=int, default=2000)
    parser.add_argument("--batch-size", type=int, default=4)
    parser.add_argument("--context-length", type=int, default=128)
    parser.add_argument("--width", type=int, default=256)
    parser.add_argument("--heads", type=int, default=8)
    parser.add_argument("--layers", type=int, default=6)
    parser.add_argument("--learning-rate", type=float, default=3e-4)
    parser.add_argument("--eval-interval", type=int, default=100)
    parser.add_argument("--seed", type=int, default=1337)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--prompt", default="The future of intelligence")
    parser.add_argument("--generate-tokens", type=int, default=120)
    return parser.parse_args()


def sample_batch(tokens, batch_size, context_length, rng):
    span = context_length + 1
    if len(tokens) <= span:
        raise ValueError(
            f"corpus has {len(tokens)} tokens; need more than {span} tokens"
        )
    inputs, targets = [], []
    for _ in range(batch_size):
        start = rng.randrange(0, len(tokens) - span)
        window = tokens[start:start + span]
        inputs.extend(window[:-1])
        targets.extend(window[1:])
    return inputs, targets


def main():
    args = parse_args()
    if args.steps <= 0 or args.batch_size <= 0 or args.context_length <= 0:
        raise SystemExit("steps, batch-size, and context-length must be positive")
    if not args.data.is_file():
        raise SystemExit(f"training corpus not found: {args.data}")

    tokenizer = ByteTokenizer()
    text = args.data.read_text(encoding="utf-8")
    tokens = tokenizer.encode(text)
    split = max(args.context_length + 2, int(len(tokens) * 0.9))
    split = min(split, len(tokens) - 1)
    train_tokens, validation_tokens = tokens[:split], tokens[split:]
    if len(train_tokens) <= args.context_length + 1:
        raise SystemExit("training corpus is too small for the selected context length")
    if len(validation_tokens) <= args.context_length + 1:
        validation_tokens = train_tokens

    rng = random.Random(args.seed)
    engine = TensorEngine(memory_limit_bytes=4 * 1024**3)
    config = dict(
        engine=engine,
        width=args.width,
        heads=args.heads,
        layers=args.layers,
        context_length=args.context_length,
        seed=args.seed,
    )

    if args.resume and args.checkpoint.is_file():
        model, completed_steps = load_checkpoint(args.checkpoint, engine=engine)
        if (model.width, model.heads, model.layer_count, model.context_length) != (
            args.width, args.heads, args.layers, args.context_length
        ):
            raise SystemExit("checkpoint architecture does not match command-line configuration")
        print(f"Resumed model at step {completed_steps}")
    else:
        model = RIDGPT(**config)
        completed_steps = 0

    optimizer = AdamW(model.parameters(), learning_rate=args.learning_rate, weight_decay=0.01)
    print("RID-GPT training from scratch")
    print(f"Parameters: {model.parameter_count():,}")
    print(f"Training tokens: {len(train_tokens):,} | Validation tokens: {len(validation_tokens):,}")
    print(f"Architecture: {args.layers} layers, {args.heads} heads, width {args.width}, context {args.context_length}")
    print("Backend: RID native CPU tensor/autograd runtime")
    print("Note: this reference backend prioritizes correctness over high-throughput training.")

    def evaluate():
        model.eval()
        values = []
        with no_grad():
            for _ in range(3):
                x, y = sample_batch(
                    validation_tokens, args.batch_size, args.context_length, rng
                )
                input_tensor = engine.tensor(
                    x, (args.batch_size, args.context_length), dtype=DType.INT64
                )
                target_tensor = engine.tensor(
                    y, (args.batch_size, args.context_length), dtype=DType.INT64
                )
                values.append(language_model_loss(model(input_tensor), target_tensor).to_flat_list()[0])
        model.train()
        return sum(values) / len(values)

    started = time.monotonic()
    for local_step in range(1, args.steps + 1):
        x, y = sample_batch(train_tokens, args.batch_size, args.context_length, rng)
        input_tensor = engine.tensor(
            x, (args.batch_size, args.context_length), dtype=DType.INT64
        )
        target_tensor = engine.tensor(
            y, (args.batch_size, args.context_length), dtype=DType.INT64
        )
        model.train()
        optimizer.zero_grad()
        logits = model(input_tensor)
        loss = language_model_loss(logits, target_tensor)
        loss.backward()
        optimizer.step()

        global_step = completed_steps + local_step
        if local_step == 1 or local_step % args.eval_interval == 0 or local_step == args.steps:
            train_loss = float(loss.to_flat_list()[0])
            validation_loss = evaluate()
            elapsed = time.monotonic() - started
            print(
                f"step {global_step:7d} | train loss {train_loss:.5f} | "
                f"validation loss {validation_loss:.5f} | {elapsed:.1f}s"
            )
            save_checkpoint(args.checkpoint, model, step=global_step)

    model.eval()
    prompt_ids = tokenizer.encode(args.prompt)
    prompt_tensor = engine.tensor(prompt_ids, (1, len(prompt_ids)), dtype=DType.INT64)
    generated = model.generate(
        prompt_tensor, max_new_tokens=args.generate_tokens, seed=args.seed + 1
    )
    print("\nGenerated sample:")
    print(tokenizer.decode(generated.to_flat_list()))
    print(f"\nCheckpoint saved to {args.checkpoint}")


if __name__ == "__main__":
    main()
