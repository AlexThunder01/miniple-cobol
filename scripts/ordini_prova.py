#!/usr/bin/env python3
"""Write the training orders of the two controlled tests on V3.3.

Both use only V3.3 exercises and read 3,500 examples, as the V3.3 runs did.

  short: exercises whose solution starts directly with PROCEDURE DIVISION are
         repeated until they are 30% of the examples. They replace new
         exercises chosen at random. The other exercises rotate the families,
         as in V3.3, and the short ones are spread evenly among them.
  older: only the exercises that V3.3 kept from V2, in repeated full passes.
         Each pass rotates the families, as in V3.3.
"""

import argparse
import hashlib
import json
import random
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TRAIN = ROOT / "dati/preparazione/v3.3/train.jsonl"
SEEDS = (1337, 1338, 1339)
EXAMPLES = 3500
DIRECT = 1050
NEW = ("F-V3-", "F-V32-", "F-V33-")


def direct(row):
    return row["messages"][1]["content"].lstrip().startswith("PROCEDURE")


def is_new(row):
    return row["family_id"].startswith(NEW)


def rotate(rows, rng):
    """Take one example per family each round, like train_sft.plan_one_pass."""
    families = defaultdict(list)
    for row in rows:
        families[row["family_id"]].append(row)
    groups = list(families.values())
    for group in groups:
        rng.shuffle(group)
    result = []
    while groups:
        rng.shuffle(groups)
        result.extend(group.pop() for group in groups)
        groups = [group for group in groups if group]
    return result


def passes(rows, count, rng):
    """Repeat full passes over the rows until the count is reached."""
    result = []
    while len(result) < count:
        result += rotate(rows, rng)
    return result[:count]


def order(test, rows, seed):
    rng = random.Random(f"{test}-{seed}")
    older = [row for row in rows if not is_new(row)]
    if test == "older":
        return passes(older, EXAMPLES, rng)
    short = [row for row in rows if direct(row)]
    longer = [row for row in older if not direct(row)]
    new = [row for row in rows if is_new(row) and not direct(row)]
    chosen = rng.sample(new, EXAMPLES - DIRECT - len(longer))
    repeated = iter(passes(short, DIRECT, rng))
    others = iter(rotate(longer + chosen, rng))
    places = set(rng.sample(range(EXAMPLES), DIRECT))
    return [next(repeated if k in places else others) for k in range(EXAMPLES)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", type=Path, required=True)
    args = parser.parse_args()
    rows = [json.loads(line) for line in TRAIN.open(encoding="utf-8")]
    args.out_dir.mkdir(parents=True, exist_ok=True)
    sums = []
    for test in ("short", "older"):
        for seed in SEEDS:
            result = order(test, rows, seed)
            data = "".join(row["task_id"] + "\n" for row in result).encode()
            path = args.out_dir / f"{test}-{seed}.txt"
            path.write_bytes(data)
            sums.append(f"{hashlib.sha256(data).hexdigest()}  {path.name}\n")
            share = [
                f"{sum(map(direct, result[k : k + 500])) / 500:.0%}"
                for k in range(0, EXAMPLES, 500)
            ]
            print(
                f"{path.name}: {len(result)} examples, {len(set(data.split()))} different,"
                f" {sum(map(is_new, result))} new, {sum(map(direct, result)) / len(result):.0%}"
                f" direct, {sum(row['input_tokens'] for row in result)} input positions,"
                f" {sum(row['assistant_targets'] for row in result)} targets,"
                f" direct by 500: {' '.join(share)}"
            )
    (args.out_dir / "SHA256SUMS").write_bytes("".join(sums).encode())


if __name__ == "__main__":
    main()
