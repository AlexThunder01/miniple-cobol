"""Label the evaluation tasks by type of logic for the grouped scores.

The labels use the V3.3 training rules, which read the reference solution. They
group results after scoring and never reach the model.
"""

import argparse
import json
from pathlib import Path

import genera_v33 as v33

TEST = v33.base.ROOT / "dati/test-finale/v2/riferimenti.jsonl"


def labels():
    for row in v33.base.read(v33.base.DEV / "dev.jsonl"):
        yield dict(
            split="dev",
            task_id=row["task_id"],
            family_id=row["family_id"],
            logic_category=v33.logic(row),
        )
    for row in v33.base.read(TEST):
        # The final test has one task per family and no family IDs.
        reference = dict(
            row,
            family_id=row["task_id"],
            messages=[{"content": row["prompt"]}, {"content": row["completion"]}],
        )
        yield dict(
            split="finale",
            task_id=row["task_id"],
            logic_category=v33.logic(reference),
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists():
        parser.error("The output file already exists")
    with args.out.open("w", encoding="utf-8", newline="\n") as file:
        for row in labels():
            file.write(json.dumps(row) + "\n")


if __name__ == "__main__":
    main()
