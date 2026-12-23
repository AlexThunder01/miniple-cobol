#!/usr/bin/env python3
"""Print the numbers behind the diagnosis of the V3.3 models on development.

It reads saved answers, scores and measurements, so it needs no model or GPU.
The report explains the results: docs/REPORT_V33.md.
"""

import json
import re
from collections import Counter
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parents[1]
RUNS = ROOT / "runs"
DATA = ROOT / "dati/preparazione"
SEEDS = {1337: "famiglie", 1338: "famiglie-s1338", 1339: "famiglie-s1339"}
DECIMAL = {"F-DEC-ADD-001", "F-DEC-PCTOF-001", "F-DEC-WAVG-001"}
STEPS = ("format", "compiles", "runs", "reacts_to_input", "beats_trivial", "passed")


def rows(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def solution(row):
    return row["messages"][1]["content"]


def direct(text):
    """True when an answer starts with PROCEDURE DIVISION, without variables."""
    return text.lstrip().startswith("PROCEDURE")


def one_operation(row):
    """Return the operator of a solution that is a single two-value formula."""
    body = [
        line.strip()
        for line in solution(row).splitlines()
        if line.strip() and not re.match(r"\s*(PROCEDURE|GOBACK|END PROGRAM)", line)
    ]
    match = len(body) == 1 and re.fullmatch(
        r"COMPUTE RESULT (?:ROUNDED )?= [A-Z0-9-]+ ([-+*/]) [A-Z0-9.-]+\.?", body[0]
    )
    return match.group(1) if match else None


def seen(run, data):
    """Return the training examples read up to the selected checkpoint."""
    order = (RUNS / run / "ordine.txt").read_text().split()
    return [data[key] for key in order[: load(RUNS / run / "result.json")["best"]["step"] * 16]]


def main():
    dev = {row["task_id"]: row for row in rows(DATA / "sviluppo-v2.1/dev.jsonl")}
    v2 = {row["task_id"]: row for row in rows(DATA / "v2/train.jsonl")}
    v33 = {row["task_id"]: row for row in rows(DATA / "v3.3/train.jsonl")}
    openings = load(RUNS / "v33/diagnosi/apertura.json")
    models = [
        *((f"V2 family {s}", name, RUNS / f"{name}-dev/dev.jsonl",
           RUNS / f"v33/dev-v2.2-modelli-v2/{name}.json", v2) for s, name in SEEDS.items()),
        ("V2 row", "righe", RUNS / "righe-fix-dev/dev.jsonl",
         RUNS / "v33/dev-v2.2-modelli-v2/righe.json", v2),
        *((f"V3.3 {s}", f"v33/famiglie-v33-s{s}", RUNS / f"v33/famiglie-v33-s{s}-dev/dev.jsonl",
           RUNS / f"v33/famiglie-v33-s{s}-dev/dev-v22.json", v33) for s in SEEDS),
    ]
    short = [key for key, row in dev.items() if direct(solution(row))]
    print(f"{len(short)} development solutions start directly with PROCEDURE DIVISION\n")
    print("Training examples up to the checkpoint, and openings on those tasks")
    for label, run, answers, _, data in models:
        examples = seen(run, data)
        texts = {row["task_id"]: row["completion"] for row in rows(answers)}
        step = load(RUNS / run / "result.json")["best"]["checkpoint"]
        chance = openings["probability"][f"{run.removeprefix('v33/')}/{step}"]
        operations = Counter(one_operation(row) for row in examples)
        operations.pop(None, None)
        print(
            f"  {label:15} direct examples {sum(direct(solution(r)) for r in examples) / len(examples):4.0%}"
            f"  right opening {sum(direct(texts[key]) for key in short):2}/{len(short)}"
            f"  median probability {median(chance.values()):.2f}"
            f"  one-operation examples {sum(operations.values())} {dict(operations)}"
        )
    print("\nFirst line written for the model: compiled and passed, alone and with help")
    for seed in SEEDS:
        alone = {t["task_id"]: t for t in load(models[seed - 1337 + 4][3])["exercises"]}
        helped = openings["helped"][str(seed)]
        for name, group in (
            ("DEC-ADD", [k for k in short if k.startswith("DEC-ADD")]),
            ("all", short),
        ):
            print(
                f"  V3.3 {seed} {name:8} of {len(group)}: compiled"
                f" {sum(alone[k]['compiled'] for k in group)} -> {sum(helped[k]['compiled'] for k in group)},"
                f" passed {sum(alone[k]['passed'] for k in group)} -> {sum(helped[k]['passed'] for k in group)}"
            )
    print("\nTasks reaching each step, mean of three seeds:", ", ".join(STEPS))
    for name, inside in (("decimal families", True), ("other tasks", False)):
        group = [k for k, row in dev.items() if (row["family_id"] in DECIMAL) == inside]
        for recipe, chosen in (("V2", models[:3]), ("V3.3", models[4:])):
            scores = [{t["task_id"]: t for t in load(m[3])["exercises"]} for m in chosen]
            print(f"  {name} ({len(group)}) {recipe:5}", *(
                f"{sum(s[k]['steps'][step] for s in scores for k in group) / 3:6.1f}" for step in STEPS
            ))
    print("\nLoss per token on 60 short V3.3 training tasks, from the first to the last checkpoint")
    for run, checkpoints in load(RUNS / "v33/diagnosi/perdita.json").items():
        print(f"  {run:22}", *(f"{value['short_training']:.3f}" for value in checkpoints.values()))


if __name__ == "__main__":
    main()
