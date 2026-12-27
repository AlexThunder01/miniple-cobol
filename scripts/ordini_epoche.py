#!/usr/bin/env python3
"""Write the training orders for three epochs of V3.3 in random order.

Each epoch reads the 3,500 exercises once, in a new random order. The first epoch
has the same order as test C, the one-epoch run with the same seed.

    python scripts/ordini_epoche.py --out-dir dati/preparazione/epoche-v3.3
"""

import argparse
import hashlib
import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TRAIN = ROOT / "dati/preparazione/v3.3/train.jsonl"
SEEDS = (1337, 1338, 1339)
EPOCHS = 3


def order(tasks, seed):
    rng = random.Random(seed)
    result = []
    for _ in range(EPOCHS):
        # Start from the file order each time, as train_sft.plan_one_pass does.
        epoch = list(tasks)
        rng.shuffle(epoch)
        result += epoch
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", type=Path, required=True)
    args = parser.parse_args()
    rows = [json.loads(line) for line in TRAIN.open(encoding="utf-8")]
    args.out_dir.mkdir(parents=True)
    sums = []
    for seed in SEEDS:
        result = order([row["task_id"] for row in rows], seed)
        once = (ROOT / f"runs/v33/prova-random-s{seed}/ordine.txt").read_text(encoding="utf-8").split()
        if result[: len(rows)] != once:
            raise ValueError(f"The first epoch differs from test C, seed {seed}")
        data = "".join(task + "\n" for task in result).encode()
        name = f"random-{EPOCHS}-{seed}.txt"
        (args.out_dir / name).write_bytes(data)
        sums.append(f"{hashlib.sha256(data).hexdigest()}  {name}\n")
        print(f"{name}: {len(result)} examples, {len(set(result))} different")
    (args.out_dir / "SHA256SUMS").write_bytes("".join(sums).encode())


if __name__ == "__main__":
    main()
