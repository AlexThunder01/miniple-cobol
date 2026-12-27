#!/usr/bin/env python3
"""Print the numbers behind the check of the seeds and of the exercise order.

It reads saved orders, scores and measurements, so it needs no model or GPU.
The report explains the results: docs/REPORT_V33.md.
"""

import random
from collections import defaultdict
from statistics import mean, median

from diagnosi_v33 import DATA, RUNS, SEEDS, direct, load, rows, solution

ADDITIONS = "F-DEC-ADD-001"
NEW = ("F-V3-", "F-V32-", "F-V33-")
SAMPLES = 2000
RECIPES = (
    ("V3.3", "famiglie-v33"),
    ("A, more short", "prova-short"),
    ("B, only older", "prova-older"),
    ("C, random order", "prova-random"),
    ("D, three epochs", "prova-epoche3"),
)


def outcomes(path):
    return {task["task_id"]: task for task in load(path)["exercises"]}


def interval(new, old, families, field):
    """Difference in points and its 95% interval, drawing whole families again.

    Seeds are averaged first. Tasks of one family are alike, so the family and
    not the task is the unit that counts as independent.
    """
    totals = [
        (
            sum(mean(run[task][field] for run in new) - mean(run[task][field] for run in old) for task in tasks),
            len(tasks),
        )
        for tasks in families
    ]
    rng = random.Random(0)

    def points(sample):
        return 100 * sum(gain for gain, _ in sample) / sum(size for _, size in sample)

    draws = sorted(points(rng.choices(totals, k=len(totals))) for _ in range(SAMPLES))
    low, high = draws[int(SAMPLES * 0.025)], draws[int(SAMPLES * 0.975)]
    return f"{points(totals):+.1f} ({low:+.1f} to {high:+.1f})"


def main():
    dev = {row["task_id"]: row for row in rows(DATA / "sviluppo-v2.1/dev.jsonl")}
    v33 = {row["task_id"]: row for row in rows(DATA / "v3.3/train.jsonl")}
    recipes = {
        "V2 family": [outcomes(RUNS / f"v33/dev-v2.2-modelli-v2/{name}.json") for name in SEEDS.values()]
    }
    for label, name in RECIPES:
        paths = [RUNS / f"v33/{name}-s{seed}-dev/dev-v22.json" for seed in SEEDS]
        if all(path.exists() for path in paths):
            recipes[label] = [outcomes(path) for path in paths]

    additions = [key for key, row in dev.items() if row["family_id"] == ADDITIONS]
    others = [key for key in dev if key not in additions]
    print(f"Tasks solved per seed: {len(additions)} additions, then the other {len(others)}")
    for label, runs in recipes.items():
        print(
            f"  {label:16}", [sum(run[key]["passed"] for key in additions) for run in runs],
            [sum(run[key]["passed"] for key in others) for run in runs],
        )

    families = defaultdict(list)
    for key, row in dev.items():
        families[row["family_id"]].append(key)
    rest = [tasks for name, tasks in families.items() if name != ADDITIONS]
    print("\nDifference in points, with a 95% interval over families: solved, solved without the additions, compiled")
    pairs = [(label, "V2 family") for label in recipes if label != "V2 family"]
    pairs += [(label, "V3.3") for label in recipes if label.startswith(("A", "B", "C"))]
    if {"B, only older", "C, random order"} <= recipes.keys():
        pairs.append(("C, random order", "B, only older"))
    if {"C, random order", "D, three epochs"} <= recipes.keys():
        pairs.append(("D, three epochs", "C, random order"))
    for new, old in pairs:
        a, b = recipes[new], recipes[old]
        print(
            f"  {new} - {old}:", interval(a, b, list(families.values()), "passed"), "|",
            interval(a, b, rest, "passed"), "|", interval(a, b, list(families.values()), "compiled"),
        )

    print("\nChance of the right start: median over the 81 tasks, then over the 26 additions")
    for name, chance in sorted(load(RUNS / "v33/diagnosi/apertura.json")["probability"].items()):
        print(
            f"  {name:34} {median(chance.values()):.2f} {median(chance[key] for key in additions):.2f}"
            f"  above one half: {sum(chance[key] > 0.5 for key in additions)} additions"
        )

    print("\nPer 500 examples: share that starts directly / share of new exercises")
    for label, name in RECIPES:
        for seed in SEEDS:
            path = RUNS / f"v33/{name}-s{seed}/ordine.txt"
            if path.exists():
                order = [v33[key] for key in path.read_text().split()]
                parts = [order[k : k + 500] for k in range(0, len(order), 500)]
                print(f"  {label:16} {seed}", *(
                    f"{mean(direct(solution(row)) for row in part):.0%}/"
                    f"{mean(row['family_id'].startswith(NEW) for row in part):.0%}" for part in parts
                ))


if __name__ == "__main__":
    main()
