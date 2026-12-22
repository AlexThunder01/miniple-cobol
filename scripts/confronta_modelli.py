"""Compare two models task by task from their score reports.

The main use is V3.3 against V2 family on the new final test. Both reports must
come from the same scorer, cases and generation settings. The interval and the
p-value treat tasks as independent, which holds poorly on development, where
many tasks share a family. Results by group are exploratory.
"""

import argparse
import hashlib
import json
from math import comb, sqrt
from pathlib import Path

from valuta_cobol import SPLITS, grouped_by_label, mean, split_labels

Z95 = 1.959964


def interval(wins, losses, total):
    """95% interval for the difference between two paired pass rates.

    Wald interval with the Bonett-Price (2012) adjustment, which adds one win
    and one loss. It stays usable when a model has no wins or no losses.
    """
    n = total + 2
    won, lost = (wins + 1) / n, (losses + 1) / n
    margin = Z95 * sqrt((won + lost - (won - lost) ** 2) / n)
    return [max(-1, won - lost - margin), min(1, won - lost + margin)]


def exact_p(wins, losses):
    """Two-sided exact McNemar p-value."""
    n = wins + losses
    tail = sum(comb(n, k) for k in range(min(wins, losses) + 1)) / 2**n
    return min(1.0, 2 * tail)


def paired(pairs):
    """Summarize (new, old) outcomes of the same tasks."""
    wins = [new["task_id"] for new, old in pairs if new["passed"] > old["passed"]]
    losses = [new["task_id"] for new, old in pairs if new["passed"] < old["passed"]]
    both = sum(new["passed"] and old["passed"] for new, old in pairs)
    total = len(pairs)
    low, high = interval(len(wins), len(losses), total)
    # Excluded tasks are the same for both models: they depend on the cases only.
    eligible = [pair for pair in pairs if pair[0]["adjusted_pass_rate"] is not None]
    rates = [mean([pair[i]["adjusted_pass_rate"] for pair in eligible]) for i in (0, 1)]
    return dict(
        total=total,
        new_passed=both + len(wins),
        old_passed=both + len(losses),
        wins=len(wins),
        losses=len(losses),
        ties=total - len(wins) - len(losses),
        ties_both_passed=both,
        difference_pp=100 * (len(wins) - len(losses)) / total,
        interval_95_pp=[100 * low, 100 * high],
        exact_mcnemar_p=exact_p(len(wins), len(losses)),
        new_adjusted_pass_rate=rates[0],
        old_adjusted_pass_rate=rates[1],
        adjusted_tasks=len(eligible),
        adjusted_excluded=total - len(eligible),
        tasks_won=wins,
        tasks_lost=losses,
    )


def compare(new, old, labels):
    for field in ("split", "scorer_sha256", "labels_sha256", "cases_sha256", "compiler"):
        if new[field] != old[field]:
            raise ValueError(f"The reports differ in {field}")
    for report in (new, old):
        if len(report["generation"]) != 1:
            raise ValueError("A report mixes generation settings or checkpoints")
    first, second = new["generation"][0], old["generation"][0]
    if first["checkpoint_sha256"] == second["checkpoint_sha256"]:
        raise ValueError("Both reports score the same checkpoint")
    different = {
        field: [first[field], second[field]]
        for field in first
        if field != "checkpoint_sha256" and first[field] != second[field]
    }
    # A new generator version, or a setting that older versions did not record,
    # is reported. Any other difference makes the comparison unfair.
    unfair = [
        field
        for field, values in different.items()
        if field != "generator_sha256" and None not in values
    ]
    if unfair:
        raise ValueError(f"Generation settings differ: {', '.join(unfair)}")
    pairs = list(zip(new["exercises"], old["exercises"], strict=True))
    for a, b in pairs:
        if any(a[k] != b[k] for k in ("task_id", "cases_total", "trivial_passed")):
            raise ValueError("The reports cover different tasks or cases")
    previous = {b["task_id"]: b for _, b in pairs}
    groups = grouped_by_label(new["exercises"], labels)
    groups.pop("family_id", None)
    return dict(
        split=new["split"],
        different_settings=different,
        overall=paired(pairs),
        exploratory_groups={
            view: {
                name: paired([(r, previous[r["task_id"]]) for r in members])
                for name, members in named.items()
            }
            for view, named in groups.items()
        },
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--new", type=Path, required=True)
    parser.add_argument("--old", type=Path, required=True)
    parser.add_argument("--etichette", type=Path, help="Default: the split's labels")
    args = parser.parse_args()
    new, old = (
        json.loads(path.read_text(encoding="utf-8")) for path in (args.new, args.old)
    )
    path = args.etichette or SPLITS[new["split"]][2]
    if new["labels_sha256"] != hashlib.sha256(path.read_bytes()).hexdigest():
        parser.error("The label file is not the one used for scoring")
    labels = split_labels(new["split"], path)
    print(json.dumps(compare(new, old, labels), indent=2))


if __name__ == "__main__":
    main()
