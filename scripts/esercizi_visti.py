#!/usr/bin/env python3
"""Test the models on exercises they trained on, to compare with development.

The exercises come from the older corpus, like the development tasks, and both V2
family and V3.3 in random order had trained on them at the chosen checkpoint. There
is one exercise per family, drawn at random before any result.

Each exercise keeps its original cases and gets new ones, up to 10. New inputs are
small changes of the original ones, and the training solution gives the results.

    python scripts/esercizi_visti.py select
    modal run scripts/modal_app.py::seen_cases
    modal run --detach scripts/modal_app.py::seen_eval --checkpoint runs/famiglie --name famiglie

The frozen generator and scorer do the rest. This script only gives them other files.
"""

import argparse
import json
import random
import re
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "dati/preparazione"
FOLDER = DATA / "esercizi-visti"
TASKS, CASES, LABELS = (FOLDER / f"{name}.jsonl" for name in ("esercizi", "casi", "etichette"))
SPLIT = "visti"
SIZE, SEED, TARGET, CANDIDATES = 200, 1337, 10, 40
COUNT = re.compile(r"COUNT|LEN|SIZE|-N$|-NUM$")


def rows(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def write(path, records):
    text = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in records)
    path.write_text(text, encoding="utf-8", newline="\n")


def select():
    from diagnosi_v33 import seen

    v2 = {row["task_id"]: row for row in rows(DATA / "v2/train.jsonl")}
    v33 = {row["task_id"]: row for row in rows(DATA / "v3.3/train.jsonl")}
    first = {row["task_id"] for row in seen("famiglie", v2)}
    second = {row["task_id"] for row in seen("v33/prova-random-s1337", v33)}
    families = {}
    for task in sorted(first & second):
        if v2[task]["messages"] == v33[task]["messages"]:
            families.setdefault(v2[task]["family_id"], []).append(task)
    rng = random.Random(SEED)
    chosen = sorted(rng.choice(families[name]) for name in rng.sample(sorted(families), SIZE))
    FOLDER.mkdir()
    write(TASKS, (v2[task] for task in chosen))
    write(LABELS, (
        {"split": SPLIT, "task_id": task, "family_id": v2[task]["family_id"],
         "logic_category": v33[task]["logic_category"]} for task in chosen
    ))
    print(f"{len(chosen)} exercises from {len(families)} families seen by both models")


def change_number(rng, value, positive):
    if isinstance(value, float):
        new = round(value * rng.choice((0.5, 0.8, 1.2, 1.5, 2)) + rng.choice((0, 0, 1)), 2)
    else:
        new = value + rng.choice((-3, -2, -1, 1, 2, 3, value, 5))
    return abs(new) if positive else new


def change_text(rng, text, pool):
    if len(text) <= 1:
        return rng.choice(pool or text or "a")
    letters = list(text)
    for _ in range(rng.randint(1, 3)):
        action, place = rng.randrange(4), rng.randrange(len(letters))
        if action == 0 and len(letters) > 2:
            letters.pop(place)
        elif action == 1:
            letters.insert(place, rng.choice(text))
        elif action == 2:
            letters[place] = rng.choice(text)
        else:
            rng.shuffle(letters)
    return "".join(letters).strip() or text


def change(rng, inputs, description):
    """Return new inputs that keep the visible rules of the original ones."""
    lists = {k: v for k, v in inputs.items() if isinstance(v, list)}
    counts = {
        k for k, v in inputs.items()
        if lists and COUNT.search(k) and isinstance(v, int)
        and all(0 < v <= len(x) and not any(x[v:]) for x in lists.values())
    }
    if counts:
        # Some lists end with zeros after the elements that count.
        lists = {k: v[: inputs[min(counts)]] for k, v in lists.items()}
    longest = max(map(len, lists.values()), default=0)
    size = rng.randint(1, max(longest, 2) + 1) if counts else None
    pool = "".join(v for v in inputs.values() if isinstance(v, str) and len(v) > 1)
    ordered = re.search(r"sorted|ascending", description, re.I)
    out = {}
    for name, value in inputs.items():
        if name in counts:
            out[name] = size
        elif isinstance(value, list):
            value = lists[name]
            if not value:
                out[name] = value
                continue
            new = [rng.choice(value) for _ in range(size)] if counts else list(value)
            if not set(value) <= {0, 1}:
                positive = min(value) >= 0
                new = [change_number(rng, v, positive) if rng.random() < 0.6 else v for v in new]
                if "DIGIT" in name:
                    new = [v % 10 for v in new]
            elif not counts:
                rng.shuffle(new)
            if ordered and value == sorted(value):
                new.sort()
            out[name] = new
        elif isinstance(value, str):
            out[name] = change_text(rng, value, pool) if rng.random() < 0.8 else value
        elif lists and not counts:
            # The other numbers can describe the shape of a grid, so they stay.
            out[name] = value
        else:
            out[name] = change_number(rng, value, value >= 0) if rng.random() < 0.7 else value
    return out


def original_cases(tasks):
    """Return the cases that checked each exercise when the corpus was built."""
    sys.path.insert(0, str(DATA))
    from prepara_v2 import correct, edge_cases, load_specs

    specs = load_specs()[0]
    out = {}
    for row in tasks:
        prompt, answer = (message["content"] for message in row["messages"])
        found = []
        for _, raw, _ in specs[row["task_id"]]:
            spec, changes = correct(raw)
            fields = [p["name"] for p in spec["params"]]
            if spec["completion"] == answer and all(f"05 {name} " in prompt for name in fields):
                found = [(spec["test"]["inputs"], spec["test"]["expect"]), *edge_cases(spec, changes)]
        if not found:
            raise ValueError(f"No original case for {row['task_id']}")
        out[row["task_id"]] = found
    return out


def build_cases(row, original):
    from amplia_sviluppo import effective, fits
    from valuta_cobol import execute, interface, normalized, trivial_passes

    task = row["task_id"]
    prompt, answer = (message["content"] for message in row["messages"])
    _, layout, decl, count = interface(prompt)
    description = prompt.split("```cobol", 1)[1]
    text = "PIC X" in decl
    cases = [
        {"case_id": f"{task}-{n:02}", "inputs": inputs, "expected": expected, "source": "original"}
        for n, (inputs, expected) in enumerate(original, 1)
    ]
    checked = execute(task, prompt, cases, answer)
    if checked["state"] != "pass":
        raise ValueError(f"{task}: the original cases fail, {checked}")
    rng = random.Random(f"{SEED}-{task}")
    known = {effective(case["inputs"]) for case in cases}
    drafts = []
    for _ in range(CANDIDATES * 10):
        inputs = change(rng, rng.choice(original)[0], description)
        if len(drafts) == CANDIDATES or not fits(list(inputs.values()), inputs, layout):
            continue
        if effective(inputs) not in known:
            known.add(effective(inputs))
            drafts.append({"case_id": str(len(drafts)), "inputs": inputs,
                           "expected": [] if count else "" if text else 0})
    results = execute(task, prompt, drafts, answer)["cases"] if drafts else []
    usable = []
    for draft, result in zip(drafts, results):
        value = normalized(result["output"], decl, count) if "output" in result else None
        if value is None:
            continue
        if count:
            value = list(value)
        elif not text:
            value = int(value) if value == int(value) else float(value)
        usable.append({**draft, "expected": value, "source": "esercizi_visti.py"})
    # As in development v2.2, avoid cases that a program without logic would pass.
    for strict in (True, False):
        for case in list(usable):
            if len(cases) >= TARGET:
                break
            if strict and trivial_passes(decl, count, [*cases, case]) > max(
                2 * TARGET // 5, trivial_passes(decl, count, cases)
            ):
                continue
            usable.remove(case)
            cases.append({**case, "case_id": f"{task}-{len(cases) + 1:02}"})
    final = execute(task, prompt, cases, answer)
    if final["state"] != "pass" or len(final["cases"]) != len(cases):
        raise ValueError(f"{task}: the training solution fails its cases, {final}")
    return {"task_id": task, "cases": cases, "trivial": trivial_passes(decl, count, cases)}


def cases_part(part, parts):
    tasks = rows(TASKS)[part::parts]
    original = original_cases(tasks)
    return [build_cases(row, original[row["task_id"]]) for row in tasks]


def generate(rest):
    import genera_cobol

    with tempfile.TemporaryDirectory() as folder:
        # The frozen generator reads its development prompts from this folder.
        shutil.copyfile(TASKS, Path(folder) / "dev.jsonl")
        genera_cobol.DEV = Path(folder)
        sys.argv = ["genera_cobol.py", "--split", "dev", "--device", "cuda", *rest]
        genera_cobol.main()


def score(rest):
    import valuta_cobol

    valuta_cobol.SPLITS[SPLIT] = (TASKS, CASES, LABELS, SPLIT)
    sys.argv = ["valuta_cobol.py", "--split", SPLIT, *rest]
    valuta_cobol.main()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("select", "generate", "score"))
    args, rest = parser.parse_known_args()
    if args.command == "select":
        select()
    else:
        {"generate": generate, "score": score}[args.command](rest)


if __name__ == "__main__":
    main()
