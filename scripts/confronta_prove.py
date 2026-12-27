#!/usr/bin/env python3
"""Compare V2, V3.3 and the three controlled tests on development v2.2.

It prints one row per seed and the mean of each recipe, from saved results.
"""

from collections import Counter
from statistics import mean

from diagnosi_v33 import DATA, DECIMAL, RUNS, SEEDS, direct, load, one_operation, rows, seen, solution

COLUMNS = (
    "passed", "compiled", "right_start", "additions", "other_passed",
    "other_beats_trivial", "other_compiled", "family_pass_rate", "one_operation_examples",
)


def measure(run, answers, report, dev, data):
    texts = {row["task_id"]: row["completion"] for row in rows(answers)}
    report = load(report)
    tasks = {task["task_id"]: task for task in report["exercises"]}
    short = [key for key, row in dev.items() if direct(solution(row))]
    other = [key for key, row in dev.items() if row["family_id"] not in DECIMAL]
    operations = Counter(map(one_operation, seen(run, data)))
    return (
        report["passed"],
        sum(task["compiled"] for task in tasks.values()),
        sum(direct(texts[key]) for key in short),
        sum(tasks[key]["passed"] for key in dev if dev[key]["family_id"] == "F-DEC-ADD-001"),
        sum(tasks[key]["passed"] for key in other),
        sum(tasks[key]["steps"]["beats_trivial"] for key in other),
        sum(tasks[key]["compiled"] for key in other),
        100 * report["metrics"]["family_pass_rate"],
        sum(count for kind, count in operations.items() if kind),
    )


def main():
    dev = {row["task_id"]: row for row in rows(DATA / "sviluppo-v2.1/dev.jsonl")}
    v2 = {row["task_id"]: row for row in rows(DATA / "v2/train.jsonl")}
    v33 = {row["task_id"]: row for row in rows(DATA / "v3.3/train.jsonl")}
    recipes = {
        "V2 family": [
            (name, RUNS / f"{name}-dev/dev.jsonl", RUNS / f"v33/dev-v2.2-modelli-v2/{name}.json", v2)
            for name in SEEDS.values()
        ]
    }
    for label, name in (
        ("V3.3", "famiglie-v33"), ("A, more short", "prova-short"), ("B, only older", "prova-older"),
        ("C, random", "prova-random"), ("D, 3 epochs", "prova-epoche3"),
    ):
        recipes[label] = [
            (f"v33/{name}-s{seed}", RUNS / f"v33/{name}-s{seed}-dev/dev.jsonl",
             RUNS / f"v33/{name}-s{seed}-dev/dev-v22.json", v33)
            for seed in SEEDS
        ]
    print("Columns:", ", ".join(COLUMNS))
    for label, runs in recipes.items():
        values = [measure(run, answers, report, dev, data) for run, answers, report, data in runs]
        for seed, row in zip(SEEDS, values):
            print(f"{label:14} {seed}", *(f"{value:6.1f}" for value in row))
        print(f"{label:14} mean", *(f"{mean(column):6.1f}" for column in zip(*values)))


if __name__ == "__main__":
    main()
