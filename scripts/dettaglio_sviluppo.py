#!/usr/bin/env python3
"""Compare V3.3 with V2 family sampling on development v2.2, seed by seed.

Besides the usual comparison, it counts loops in answers whose reference
solution has none, and splits the results by length of the reference solution.
"""

import json
from pathlib import Path

from confronta_modelli import compare
from valuta_cobol import SPLITS, split_labels

ROOT = Path(__file__).resolve().parents[1]
SEEDS = {1337: "famiglie", 1338: "famiglie-s1338", 1339: "famiglie-s1339"}
# The V2 answers were generated with the first version of miniple_sft.py. The
# second one only lets the caller choose the training folder, so the prompts
# and the chat format are the same and the comparison is fair.
SAME_CHAT = {
    "c95933f604e9eeec342b61c61567e66a395312cc64a7d9441e806978484d81e1",
    "d6852353022c4afc632bb235717660f6ec0230bcc1f41611a4b2a1e8d6354367",
}
SHORT = 8


def rows(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def lines(text):
    return sum(bool(line.strip()) for line in text.splitlines())


def details(report, answers, dev):
    tasks = {task["task_id"]: task for task in report["exercises"]}
    solutions = {key: row["messages"][1]["content"] for key, row in dev.items()}
    no_loop = [key for key, text in solutions.items() if "PERFORM" not in text]
    result = {
        "passed": report["passed"],
        "passed_outside_dec_add": sum(
            task["passed"] and dev[key]["family_id"] != "F-DEC-ADD-001"
            for key, task in tasks.items()
        ),
        "steps": report["metrics"]["steps"],
        "loops_where_reference_has_none": [
            sum("PERFORM" in answers[key]["completion"] for key in no_loop),
            len(no_loop),
        ],
        "answers_stopped_by_length": sum(
            answer["stop"] == "limit" for answer in answers.values()
        ),
    }
    for name, short in (("short_reference", True), ("longer_reference", False)):
        group = [
            tasks[key] for key, text in solutions.items() if (lines(text) <= SHORT) == short
        ]
        result[name] = {
            "tasks": len(group),
            "compiled": sum(task["compiled"] for task in group),
            "passed": sum(task["passed"] for task in group),
        }
    return result


def main():
    dev = {
        row["task_id"]: row
        for row in rows(ROOT / "dati/preparazione/sviluppo-v2.1/dev.jsonl")
    }
    labels = split_labels("dev-v2.2", SPLITS["dev-v2.2"][2])
    output = {}
    for seed, v2 in SEEDS.items():
        folder = ROOT / f"runs/v33/famiglie-v33-s{seed}-dev"
        new = json.loads((folder / "dev-v22.json").read_text(encoding="utf-8"))
        old = json.loads(
            (ROOT / f"runs/v33/dev-v2.2-modelli-v2/{v2}.json").read_text(encoding="utf-8")
        )
        generation = new["generation"][0], old["generation"][0]
        if {item["chat_sha256"] for item in generation} != SAME_CHAT:
            raise ValueError("Unexpected version of the chat format")
        generation[1]["chat_sha256"] = generation[0]["chat_sha256"]
        output[seed] = {
            "comparison": compare(new, old, labels)["overall"],
            "v33": details(
                new, {row["task_id"]: row for row in rows(folder / "dev.jsonl")}, dev
            ),
            "v2": details(
                old,
                {row["task_id"]: row for row in rows(ROOT / f"runs/{v2}-dev/dev.jsonl")},
                dev,
            ),
        }
    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()
