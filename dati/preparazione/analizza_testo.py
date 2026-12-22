"""Recompute the text-result audit from the frozen datasets and archived runs."""

import json
import re
from collections import Counter
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent
RUNS = HERE.parents[1] / "runs"
WIDTH = re.compile(r"05 RESULT PIC X(?:\((\d+)\))?\.")
COMPUTE = re.compile(r"\bCOMPUTE\s+RESULT\s*=")


def read(path):
    with path.open() as stream:
        return [json.loads(line) for line in stream]


def prompt(row):
    return row["messages"][0]["content"]


def layout(row):
    return prompt(row).split("01 LINKED-ITEMS.\n")[1].split("\n\n")[0]


def describe(rows, dev):
    answers = [r["messages"][1]["content"] for r in rows]
    layouts = {layout(r) for r in rows}
    return {
        "tasks": len(rows),
        "families": len({r["family_id"] for r in rows}),
        "widths": Counter(WIDTH.search(prompt(r))[1] or "1" for r in rows),
        "same_intro_as_dev": sum(
            prompt(r).split("\n\n")[0] == prompt(dev[0]).split("\n\n")[0] for r in rows
        ),
        "example_marker": sum(">>>" in prompt(r) for r in rows),
        "dev_tasks_with_identical_layout": sum(layout(r) in layouts for r in dev),
        "median_assistant_targets": median(r["assistant_targets"] for r in rows),
        "move_spaces": sum("MOVE SPACES TO RESULT" in a for a in answers),
        "result_slice": sum(bool(re.search(r"RESULT\([^\n]*:", a)) for a in answers),
        "compute_result": sum(bool(COMPUTE.search(a)) for a in answers),
    }


def outcomes(name, ids):
    path = RUNS / f"{name}-dev"
    scores = json.loads((path / "dev.json").read_text())["exercises"]
    tasks = [r for r in scores if r["task_id"] in ids]
    if Counter(r["task_id"] for r in tasks) != Counter(ids):
        raise ValueError(f"Incomplete development scores for {name}")
    result = {
        "tasks": Counter(r["state"] for r in tasks),
        "cases": Counter(c["state"] for r in tasks for c in r["cases"]),
    }
    if name == "famiglie":
        result["compute_result"] = [
            r["task_id"]
            for r in read(path / "dev.jsonl")
            if r["task_id"] in ids and COMPUTE.search(r["completion"])
        ]
        result["numeric_errors"] = [
            r["task_id"]
            for r in tasks
            if r["state"] == "compile_error" and "not numeric" in str(r)
        ]
    return result


def main():
    exports = {
        version: [r for r in read(HERE / version / filename) if WIDTH.search(prompt(r))]
        for version, filename in [
            ("v2", "train.jsonl"),
            ("v3.2.1", "train.jsonl"),
            ("v3.3", "train.jsonl"),
            ("sviluppo-v2.1", "dev.jsonl"),
        ]
    }
    dev = exports["sviluppo-v2.1"]
    ids = {r["task_id"] for r in dev}
    print(
        json.dumps(
            {
                "splits": {k: describe(v, dev) for k, v in exports.items()},
                "runs": {
                    k: outcomes(k, ids)
                    for k in (
                        "base",
                        "famiglie",
                        "famiglie-s1338",
                        "famiglie-s1339",
                        "righe-fix",
                    )
                },
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
