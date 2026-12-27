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
    python scripts/esercizi_visti.py compare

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
from statistics import median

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


def interval(groups, samples=2000):
    """Percentage of solved tasks and its 95% interval, drawing whole families again."""
    rng = random.Random(0)
    share = lambda sample: 100 * sum(map(sum, sample)) / sum(map(len, sample))
    draws = sorted(share(rng.choices(groups, k=len(groups))) for _ in range(samples))
    return f"{share(groups):5.1f}% ({draws[int(samples * 0.025)]:.1f} to {draws[int(samples * 0.975)]:.1f})"


def compare(folder):
    """Compare these exercises with development, whose families no model had seen."""
    from vicinanza_training import ADDITIONS, MODELS, RUNS, outcomes, symbols

    originals = {r["task_id"]: sum(c["source"] == "original" for c in r["cases"]) for r in rows(CASES)}
    seen = {row["task_id"]: row for row in rows(TASKS)}
    dev = {row["task_id"]: row for row in rows(DATA / "sviluppo-v2.1/dev.jsonl")}
    short = median(row["assistant_targets"] for row in dev.values())
    last = "prova-epoche3-s1337-ultimo"
    models = [(m[0], m[4], m[5]) for m in MODELS]
    models.append(("V3.3, three full epochs", f"v33/{last}-dev/dev-v22", last))
    for name, dev_score, sampled in models:
        result = outcomes(folder / sampled / "score.json")
        answers = {r["task_id"]: r["completion"] for r in rows(folder / sampled / "answers.jsonl")}
        dev_result = outcomes(RUNS / f"{dev_score}.json")
        same = sum(symbols(answers[t]) == symbols(r["messages"][1]["content"]) for t, r in seen.items())
        easy = sum(
            all(c["state"] == "pass" for c in r["cases"][: originals[t]]) and r["compiled"]
            for t, r in result.items()
        )
        print(f"\n{name}: {sum(r['passed'] for r in result.values())} of {len(result)} exercises solved")
        print(f"  {same} answers equal the training solution, apart from the names")
        print(f"  {easy} pass the original cases alone")
        for label, keep in (
            ("all", lambda row, r: True),
            ("a program without logic does not pass", lambda row, r: r["trivial_passed"] < r["cases_total"]),
            (f"solution up to {short:.0f} tokens", lambda row, r: row["assistant_targets"] <= short),
            ("longer solution", lambda row, r: row["assistant_targets"] > short),
        ):
            line = []
            for tasks, scores in ((seen, result), (dev, dev_result)):
                groups = {}
                for task, row in tasks.items():
                    if keep(row, scores[task]) and row["family_id"] != ADDITIONS:
                        groups.setdefault(row["family_id"], []).append(scores[task]["passed"])
                line.append(f"{interval(list(groups.values()))} of {sum(map(len, groups.values()))}")
            print(f"  {label}: seen {line[0]}, development without the additions {line[1]}")
        print(f"  compiled: seen {sum(r['compiled'] for r in result.values()) / len(result):.0%}, "
              f"development {sum(r['compiled'] for r in dev_result.values()) / len(dev_result):.0%}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("select", "generate", "score", "compare"))
    parser.add_argument("--runs", type=Path, default=ROOT / "runs/v33/visti", help="For compare")
    args, rest = parser.parse_known_args()
    if args.command == "select":
        select()
    elif args.command == "compare":
        compare(args.runs)
    else:
        {"generate": generate, "score": score}[args.command](rest)


if __name__ == "__main__":
    main()
