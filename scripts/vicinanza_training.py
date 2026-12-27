#!/usr/bin/env python3
"""Compare what the models solve with how close each task is to their training data.

The closeness of a development task is the highest overlap between its reference
solution and any training solution that the model had seen at the chosen checkpoint.
Names of variables do not count, so two programs with the same code and other names
have closeness 1. Overlap means shared runs of four symbols over all runs (Jaccard).

It reads saved orders, answers and scores, so it needs no model or GPU:

    python scripts/vicinanza_training.py

The report explains the results: docs/REPORT_V33.md.
"""

import re
from collections import Counter, defaultdict
from statistics import mean, median

from diagnosi_v33 import DATA, RUNS, load, rows, solution

ADDITIONS = "F-DEC-ADD-001"
BATCH = 16
# Name, training order, training export, greedy answers, their score, Pass@k folder, final test.
MODELS = (
    ("V2 family", "famiglie", "v2", "famiglie-dev/dev", "v33/dev-v2.2-modelli-v2/famiglie",
     "famiglie", "famiglie-v2"),
    ("V3.3, random order", "v33/prova-random-s1337", "v3.3", "v33/prova-random-s1337-dev/dev",
     "v33/prova-random-s1337-dev/dev-v22", "prova-random-s1337", "random-v33"),
)
BANDS = ((0, 0.5), (0.5, 0.8), (0.8, 1), (1, 1.01))
SYMBOL = re.compile(
    r"\"[^\"]*\"|'[^']*'|[A-Z](?:[A-Z0-9-]*[A-Z0-9])?|\d+(?:\.\d+)?|\*\*|<=|>=|[^\sA-Z0-9]"
)
# Names declared by the prompt or by the answer. Every other word is part of COBOL.
NAME = re.compile(r"(?:L|WS|W|LS|WK)-[A-Z0-9-]+")
DECLARED = re.compile(r"^\s*\d{1,2}\s+([A-Z][A-Z0-9-]*)", re.MULTILINE)


def symbols(code):
    """Split a completion into symbols, with each name replaced by its order of appearance."""
    lines = [line[7:72] for line in code.upper().splitlines() if line[6:7] not in ("*", "/")]
    body = "\n".join(lines).split("END PROGRAM")[0]
    declared = set(DECLARED.findall(body))
    names, out = {}, []
    for symbol in SYMBOL.findall(body):
        if symbol in declared or NAME.fullmatch(symbol):
            symbol = names.setdefault(symbol, f"name{len(names)}")
        if symbol != ".":
            out.append(symbol)
    return tuple(out)


def runs_of_four(code):
    return Counter(zip(*(code[i:] for i in range(4))))


class Training:
    """The solutions one model had seen, indexed by their runs of four symbols."""

    def __init__(self, solutions):
        self.exact = set(solutions)
        self.sizes, self.index = [], defaultdict(list)
        for number, code in enumerate(self.exact):
            parts = runs_of_four(code)
            self.sizes.append(sum(parts.values()))
            for part, count in parts.items():
                self.index[part].append((number, count))

    def closeness(self, code):
        if code in self.exact:
            return 1.0
        parts = runs_of_four(code)
        size, shared = sum(parts.values()), Counter()
        for part, count in parts.items():
            for number, other in self.index.get(part, ()):
                shared[number] += min(count, other)
        best = max((n / (size + self.sizes[i] - n) for i, n in shared.items()), default=0)
        # Two different programs can have the same runs in another order.
        return min(best, 0.999)


def seen_solutions(run, export):
    train = {row["task_id"]: row for row in rows(DATA / export / "train.jsonl")}
    order = (RUNS / run / "ordine.txt").read_text(encoding="utf-8").split()
    step = load(RUNS / run / "result.json")["best"]["step"]
    return [symbols(solution(train[task])) for task in set(order[: step * BATCH])]


def outcomes(path):
    return {task["task_id"]: task for task in load(path)["exercises"]}


def main():
    dev = {row["task_id"]: row for row in rows(DATA / "sviluppo-v2.1/dev.jsonl")}
    reference = {task: symbols(solution(row)) for task, row in dev.items()}
    short = median(len(code) for code in reference.values())
    for name, run, export, answers, score, sampled, final in MODELS:
        training = Training(seen_solutions(run, export))
        close = {task: training.closeness(code) for task, code in reference.items()}
        greedy = outcomes(RUNS / f"{score}.json")
        tries = [outcomes(RUNS / f"v33/pass-k/{sampled}/score-{i:02}.json") for i in range(10)]
        print(f"\n{name}: development tasks by closeness to the training solutions")
        for label, keep in (
            ("all tasks", lambda task: True),
            ("without the additions", lambda task: dev[task]["family_id"] != ADDITIONS),
            (f"without them, at most {short:.0f} symbols",
             lambda task: dev[task]["family_id"] != ADDITIONS and len(reference[task]) <= short),
        ):
            print(f"  {label}")
            for low, high in BANDS:
                tasks = [task for task in dev if keep(task) and low <= close[task] < high]
                if tasks:
                    print(
                        f"    {low:.1f} to {min(high, 1):.1f}: {len(tasks):3} tasks in "
                        f"{len({dev[t]['family_id'] for t in tasks}):2} families, solved "
                        f"{sum(greedy[t]['passed'] for t in tasks):2} with one answer, "
                        f"{sum(any(r[t]['passed'] for r in tries) for t in tasks):2} within 10, "
                        f"mean length {mean(len(reference[t]) for t in tasks):.0f}"
                    )
        tests = (
            ("development", RUNS / f"{answers}.jsonl", greedy),
            ("final test V3", RUNS / f"v33/finale-v3/{final}.jsonl",
             outcomes(RUNS / f"v33/finale-v3/{final}.json")),
        )
        hidden = [
            training.closeness(symbols(row["completion"]))
            for row in rows(DATA.parent / "test-finale/v3/riferimenti.jsonl")
        ]
        print(f"  Final test V3: {sum(value < 0.5 for value in hidden)} of {len(hidden)} tasks below 0.5")
        print("  Wrong answers that copy a training solution, apart from the names")
        for label, path, result in tests:
            codes = {row["task_id"]: symbols(row["completion"]) for row in rows(path)}
            wrong = [task for task in codes if not result[task]["passed"]]
            copies = [task for task in wrong if codes[task] in training.exact]
            print(
                f"    {label}: {len(copies)} of {len(wrong)}, "
                f"{sum(len(codes[t]) > 40 for t in copies)} of them longer than 40 symbols"
            )


if __name__ == "__main__":
    main()
