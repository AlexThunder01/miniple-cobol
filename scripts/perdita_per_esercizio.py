#!/usr/bin/env python3
"""Measure a checkpoint's loss on each development task and on short training tasks.

The short training tasks are the ones of V3.3 with a solution of at most 8
lines, chosen with a fixed seed. Comparing checkpoints of the same run shows
whether a model forgets them while training goes on.
"""

import argparse
import json
import random
from pathlib import Path

import torch
from miniple_sft import Chat, examples, load_model, mean_loss

ROOT = Path(__file__).resolve().parents[1]
V33 = ROOT / "dati/preparazione/v3.3"


def short_training_tasks(limit):
    rows = [json.loads(line) for line in (V33 / "train.jsonl").open(encoding="utf-8")]
    names = sorted(
        row["task_id"]
        for row in rows
        if sum(bool(x.strip()) for x in row["messages"][1]["content"].splitlines()) <= 8
    )
    return set(random.Random(2026).sample(names, limit))


@torch.no_grad()
def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkpoint", type=Path, required=True)
    parser.add_argument("--device", choices=["cpu", "cuda"], default="cpu")
    parser.add_argument("--short", type=int, default=60)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    chat = Chat()
    chosen = short_training_tasks(args.short)
    rows = [("dev", row) for row in examples(chat, "dev")] + [
        ("train", row)
        for row in examples(chat, "train", train_dir=V33)
        if row.task in chosen
    ]
    model = load_model(args.checkpoint, args.device).eval()
    result = [
        dict(
            split=split,
            task_id=row.task,
            family_id=row.family,
            targets=row.targets,
            loss=mean_loss(model, row, args.device).item(),
        )
        for split, row in rows
    ]
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result), encoding="utf-8")


if __name__ == "__main__":
    main()
