"""Write development v2.2: the v2.1 cases plus new ones for tasks that had few.

The tasks and prompts stay those of v2.1. A Python function calculates every new
result, and the same function must reproduce every v2.1 result. The reference
solutions are checked on Modal before the export:

    python dati/preparazione/amplia_sviluppo.py --draft
    modal run scripts/modal_app.py::check_dev_cases --out replications/dev-v2.2/evidence.json
    python dati/preparazione/amplia_sviluppo.py --evidence replications/dev-v2.2/evidence.json --out-dir dati/preparazione/sviluppo-v2.2

A task reaches 10 cases. If a program without logic still passes more than half
of them, the task gets more cases, up to twice as many as before.
"""

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import random
import sys

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
for folder in ("scripts", "dati/preparazione", "dati/test-finale"):
    sys.path.insert(0, str(PROJECT / folder))

from oracoli_v22 import FROM_DESCRIPTION, SPECS, YES_NO  # noqa: E402
from valuta_cobol import interface, matches, displayed, rows, trivial_passes  # noqa: E402
from verifica_progetto import DEV  # noqa: E402

CASES = 10
SEED = 22
ATTEMPTS = 400
SOURCE = "amplia_sviluppo.py"
# Every correct answer to these tasks equals one input or never changes.
ALWAYS_TRIVIAL = {
    "CMPFEM3FOMAF0RSUM2012": "the pipeline keeps no element, so the sum is always 0",
    "CMPMARCNT372": "the number of elements is the COUNT input",
    "ID-RTRIM-ALT1": "a text field already ends with spaces",
    "RTRIM": "a text field already ends with spaces",
    "V-RTRIM": "a text field already ends with spaces",
}
INPUTS = (
    "dati/preparazione/sviluppo-v2.1/dev.jsonl",
    "dati/preparazione/sviluppo-v2.1/casi.jsonl",
    "dati/preparazione/oracoli_v22.py",
    "dati/preparazione/amplia_sviluppo.py",
)


def file_sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def effective(inputs):
    """Inputs without the empty end of arrays and the spaces after text."""
    out = []
    for value in inputs.values():
        if isinstance(value, list):
            value = list(value)
            while value and value[-1] == 0:
                value.pop()
        out.append(value.rstrip(" ") if isinstance(value, str) else value)
    return json.dumps(out)


def fits(args, inputs, layout):
    """Check that arrays and text fit the fields declared in the prompt."""
    text = " ".join(layout.split())
    for field, value in zip(inputs, args, strict=True):
        decl = text.split(f"05 {field} ", 1)[1].split(".", 1)[0]
        if isinstance(value, list) and len(value) > int(decl.split("OCCURS ")[1].split()[0]):
            return False
        if isinstance(value, str) and len(value) > int(decl.split("X(")[1].split(")")[0] if "X(" in decl else 1):
            return False
    return True


def extend(row, fixture):
    """Return the new cases of one task."""
    task = row["task_id"]
    oracle, draw, edges = SPECS.get(task) or SPECS.get(row["family_id"]) or (None, None, ())
    _, layout, decl, count = interface(row["messages"][0]["content"])
    cases = list(fixture["cases"])
    if oracle is None:
        if len(cases) < CASES:
            raise ValueError(f"No Python function for {task}")
        return []
    for case in cases:
        result = oracle(*case["inputs"].values())
        if not matches(displayed(result, decl, count), case["expected"], decl, count):
            raise ValueError(f"{case['case_id']}: Python gives {result}, not {case['expected']}")
    before = len(cases)
    names = list(cases[0]["inputs"])
    seen = {effective(case["inputs"]) for case in cases}
    r = random.Random(f"{SEED}-{task}")
    pending = [list(args) for args in edges]
    target = max(CASES, before)
    # The first round refuses cases that help programs without logic.
    for strict in (True, False):
        for _ in range(ATTEMPTS):
            if len(cases) >= target:
                if target >= 2 * before or 2 * trivial_passes(decl, count, cases) <= len(cases):
                    break
                target += 1
            if pending:
                args = pending.pop(0)
            else:
                args = draw(r, row) if draw in FROM_DESCRIPTION else draw(r)
            args = list(args)
            inputs = dict(zip(names, args, strict=True))
            if effective(inputs) in seen or not fits(args, names, layout):
                continue
            result = oracle(*args)
            if isinstance(result, float):
                result = round(result, 8)
            case = {
                "case_id": f"{task}-v22-{len(cases) - before + 1:02d}",
                "inputs": inputs,
                "expected": result,
                "source": SOURCE,
            }
            limit = target // 2 if row["family_id"] in YES_NO else 2 * target // 5
            old = trivial_passes(decl, count, cases)
            new = trivial_passes(decl, count, [*cases, case])
            if strict and new > max(limit, old):
                continue
            cases.append(case)
            seen.add(effective(inputs))
    if len(cases) < target:
        raise ValueError(f"Only {len(cases)} cases for {task}")
    return cases[before:]


def build():
    tasks = rows(DEV / "dev.jsonl")
    fixtures = rows(DEV / "casi.jsonl")
    out = []
    for row, fixture in zip(tasks, fixtures, strict=True):
        if row["task_id"] != fixture["task_id"]:
            raise ValueError("Case order does not match prompt order")
        out.append({**fixture, "cases": fixture["cases"] + extend(row, fixture)})
    return tasks, fixtures, out


def trivial(tasks, fixtures):
    """Cases passed by the best program without logic, for each task."""
    out = {}
    for row, fixture in zip(tasks, fixtures, strict=True):
        _, _, decl, count = interface(row["messages"][0]["content"])
        out[row["task_id"]] = (trivial_passes(decl, count, fixture["cases"]), len(fixture["cases"]))
    return out


def fingerprint_of(fixtures):
    return hashlib.sha256(json.dumps(fixtures, sort_keys=True).encode()).hexdigest()


def summary(tasks, old, new):
    first, second = trivial(tasks, old), trivial(tasks, new)
    solved = sorted(t for t, (passed, total) in second.items() if passed == total)
    unexpected = set(solved) ^ set(ALWAYS_TRIVIAL)
    if unexpected:
        raise ValueError(f"Check the tasks solved by a program without logic: {unexpected}")
    return {
        "version": "v2.2",
        "tasks": len(tasks),
        "cases": sum(len(f["cases"]) for f in new),
        "cases_v2_1": sum(len(f["cases"]) for f in old),
        "min_cases": min(len(f["cases"]) for f in new),
        "tasks_by_number_of_cases": dict(sorted(Counter(len(f["cases"]) for f in new).items())),
        "tasks_solved_by_a_trivial_program_v2_1": sum(p == t for p, t in first.values()),
        "tasks_solved_by_a_trivial_program": len(solved),
        "reasons": ALWAYS_TRIVIAL,
        "trivial_program_passes_over_half": sorted(t for t, (p, n) in second.items() if 2 * p > n),
        "mean_trivial_share_v2_1": sum(p / t for p, t in first.values()) / len(first),
        "mean_trivial_share": sum(p / t for p, t in second.values()) / len(second),
    }


def run_part(shard, shards):
    """Run part of the reference solutions and of their wrong versions."""
    from valuta_cobol import execute
    from verifica_v3 import mistakes, try_mistake

    tasks, old, new = build()
    jobs = []
    for row, before, after in zip(tasks, old, new, strict=True):
        prompt, answer = (m["content"] for m in row["messages"])
        known = len(before["cases"])
        task = {
            "task_id": row["task_id"],
            "prompt": prompt,
            "cases": after["cases"][:known],
            "extra_cases": after["cases"][known:],
        }
        jobs.append((task, "solution", answer))
        code = "\n".join(line for line in answer.splitlines() if line.strip())
        jobs += [(task, *wrong) for wrong in mistakes(code)]
    outcomes = []
    for task, note, program in jobs[shard::shards]:
        if note == "solution":
            cases = task["cases"] + task["extra_cases"]
            result = execute(task["task_id"], task["prompt"], cases, program)
            outcome = {
                "state": result["state"],
                "message": result.get("message", ""),
                "cases_run": len(result["cases"]),
                "failed": [c for c in result["cases"] if c["state"] != "pass"],
            }
        else:
            outcome = {"state": try_mistake(task, program)["state"]}
        outcomes.append({"task_id": task["task_id"], "version": note, **outcome})
    return {"cases_sha256": fingerprint_of(new), "outcomes": outcomes}


def checked(evidence, new):
    """Fail unless every reference solution passed every case."""
    if evidence["cases_sha256"] != fingerprint_of(new):
        raise ValueError("The evidence is about other cases")
    solutions = {o["task_id"]: o for o in evidence["outcomes"] if o["version"] == "solution"}
    for fixture in new:
        outcome = solutions[fixture["task_id"]]
        if outcome["state"] != "pass" or outcome["cases_run"] != len(fixture["cases"]):
            raise ValueError(f"{fixture['task_id']}: {outcome}")
    states = Counter(o["state"] for o in evidence["outcomes"] if o["version"] != "solution")
    return {
        "reference_solutions_passed": len(solutions),
        "wrong_versions": sum(states.values()),
        "wrong_versions_rejected_v2_1": states["found"],
        "wrong_versions_rejected": states["found"] + states["missed"],
        "wrong_versions_not_compiled": states["does not compile"],
        "wrong_versions_with_the_same_results": states["same results"],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--draft", action="store_true", help="Build and summarize only")
    parser.add_argument("--evidence", type=Path)
    parser.add_argument("--out-dir", type=Path)
    args = parser.parse_args()
    tasks, old, new = build()
    report = summary(tasks, old, new)
    if args.draft:
        print(json.dumps(report, indent=2))
        return
    if not args.evidence or not args.out_dir or args.out_dir.exists():
        parser.error("Give --evidence and a new --out-dir, or use --draft")
    report |= checked(json.loads(args.evidence.read_text(encoding="utf-8")), new)
    report["inputs_sha256"] = {name: file_sha256(PROJECT / name) for name in INPUTS}
    args.out_dir.mkdir(parents=True)
    texts = {
        "casi.jsonl": "".join(json.dumps(f, ensure_ascii=False) + "\n" for f in new),
        "riepilogo.json": json.dumps(report, indent=2) + "\n",
    }
    for name, text in texts.items():
        (args.out_dir / name).write_text(text, encoding="utf-8", newline="\n")
    sums = "".join(f"{file_sha256(args.out_dir / name)}  {name}\n" for name in texts)
    (args.out_dir / "SHA256SUMS").write_text(sums, encoding="utf-8", newline="\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
