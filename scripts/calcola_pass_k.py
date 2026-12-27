"""Compute Pass@k from several scored answers per task. No compiler or PyTorch needed.

    python scripts/calcola_pass_k.py --split dev-v2.2 --scores runs/v33/pass-k/famiglie
    python scripts/calcola_pass_k.py --split dev-v2.2 --scores NEW --minus OLD

The second form gives the difference between two models. The folder holds one report of valuta_cobol.py per answer, score-00.json,
score-01.json and so on. Pass@k is the chance that at least one of k answers
passes every case. We estimate it from all n answers with 1 - C(n-c, k) / C(n, k),
where c is the number of correct answers (Chen et al., 2021).
"""

import argparse
import json
import random
from collections import defaultdict
from math import comb
from pathlib import Path
from statistics import mean

from valuta_cobol import SPLITS, split_labels

DRAWS = 2000
ADDITIONS = "F-DEC-ADD-001"
SAME = ("split", "scorer_sha256", "cases_sha256", "generation", "total")


def task_families(split):
    """Return the family of each task. Final test V3 has none, so each task is its own."""
    labels = split_labels(split, SPLITS[split][2])
    return {task: label.get("family_id", task) for task, label in labels.items()}


def pass_at_k(n, correct, k):
    if not 0 <= correct <= n or not 1 <= k <= n:
        raise ValueError(f"Invalid counts: n={n}, correct={correct}, k={k}")
    return 1 - comb(n - correct, k) / comb(n, k)


def read_scores(folder):
    """Return the reports of all answers, after checking that they belong together."""
    reports = [
        json.loads(path.read_text(encoding="utf-8"))
        for path in sorted(folder.glob("score-*.json"))
    ]
    if not reports:
        raise FileNotFoundError(f"No score-*.json in {folder}")
    if len({report["generations_sha256"] for report in reports}) != len(reports):
        raise ValueError("Two reports score the same answers")
    for report in reports:
        if any(report[field] != reports[0][field] for field in SAME):
            raise ValueError("The reports mix settings, models or test cases")
        if report["received"] != report["total"] or len(report["generation"]) != 1:
            raise ValueError("A report has missing answers or mixed settings")
    return reports


def counts(reports, field):
    """Count, for each task, the answers for which the field is true."""
    total = defaultdict(int)
    for report in reports:
        for task in report["exercises"]:
            total[task["task_id"]] += bool(task[field])
    return dict(total)


def estimate(correct, n, k, families, minus=None):
    """Return the mean over tasks and its 95% interval, drawing whole families.

    With minus, the counts of a second model, it is the mean paired difference.
    """
    groups = defaultdict(list)
    for task, c in correct.items():
        value = pass_at_k(n, c, k)
        if minus is not None:
            value -= pass_at_k(n, minus[task], k)
        groups[families[task]].append(value)
    totals = [(sum(values), len(values)) for values in groups.values()]
    rng = random.Random(0)

    def rate(sample):
        return sum(value for value, _ in sample) / sum(size for _, size in sample)

    draws = sorted(rate(rng.choices(totals, k=len(totals))) for _ in range(DRAWS))
    return dict(
        value=rate(totals),
        low=draws[int(DRAWS * 0.025)],
        high=draws[int(DRAWS * 0.975)],
        family_mean=mean(value / size for value, size in totals),
    )


def report(folder, split, ks):
    reports = read_scores(folder)
    n = len(reports)
    if reports[0]["split"] != split:
        raise ValueError(f"The reports belong to {reports[0]['split']}")
    families = task_families(split)
    passed = counts(reports, "passed")
    compiled = counts(reports, "compiled")
    others = {task: c for task, c in passed.items() if families[task] != ADDITIONS}
    return dict(
        split=split,
        answers_per_task=n,
        tasks=len(passed),
        generation=reports[0]["generation"][0],
        solved_at_least_once=sum(c > 0 for c in passed.values()),
        correct_answers=sum(passed.values()),
        **{
            name: {f"@{k}": estimate(values, n, k, families) for k in ks if k <= n}
            for name, values in (
                ("pass", passed),
                ("pass_without_additions", others),
                ("compile", compiled),
            )
        },
        correct_by_task={task: c for task, c in passed.items() if c},
    )


def difference(new, old, split, ks):
    new, old = read_scores(new), read_scores(old)
    settings = [dict(r[0]["generation"][0], checkpoint_sha256=None) for r in (new, old)]
    if settings[0] != settings[1] or len(new) != len(old):
        raise ValueError("The two models were sampled with different settings")
    if any(new[0][f] != old[0][f] for f in SAME if f != "generation"):
        raise ValueError("The two models were scored on different cases")
    families = task_families(split)
    rows = {}
    for name, field, keep in (
        ("pass", "passed", lambda task: True),
        ("pass_without_additions", "passed", lambda task: families[task] != ADDITIONS),
        ("compile", "compiled", lambda task: True),
    ):
        first, second = counts(new, field), counts(old, field)
        first = {task: c for task, c in first.items() if keep(task)}
        rows[name] = {
            f"@{k}": estimate(first, len(new), k, families, second) for k in ks if k <= len(new)
        }
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--split", choices=SPLITS, required=True)
    parser.add_argument("--scores", type=Path, required=True)
    parser.add_argument("--minus", type=Path, help="Scores of the model to subtract")
    parser.add_argument("--k", type=int, nargs="+", default=[1, 5, 10])
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if args.minus:
        result = difference(args.scores, args.minus, args.split, args.k)
    else:
        result = report(args.scores, args.split, args.k)
    if args.out:
        with args.out.open("x", encoding="utf-8", newline="\n") as file:
            print(json.dumps(result, indent=2), file=file)
    for name in ("pass", "pass_without_additions", "compile"):
        for k, row in result[name].items():
            print(
                f"{name}{k}: {row['value']:.1%} ({row['low']:.1%} to {row['high']:.1%}), "
                f"family mean {row['family_mean']:.1%}"
            )
    if not args.minus:
        print(f"Tasks solved at least once: {result['solved_at_least_once']}/{result['tasks']}")


if __name__ == "__main__":
    main()
