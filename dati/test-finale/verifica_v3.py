"""Check final test V3 and write the frozen export with its checksums.

The checks need GnuCOBOL and bubblewrap, so they run on Modal:

    modal run scripts/modal_app.py::check_final_test --out replications/test-v3/evidence.json
    python dati/test-finale/verifica_v3.py --evidence replications/test-v3/evidence.json --out-dir dati/test-finale/v3

For each task the first command compiles the solution, runs the hidden cases and
60 extra random cases, and tries many versions of the solution with one small
mistake. It also compares the task with all known data. The second command
writes the export only if every rule holds. Its manifest pins the tasks, the
sources, and the scripts that generate and score the answers.
"""

import argparse
from collections import Counter, defaultdict
from decimal import Decimal
import hashlib
import json
import math
from pathlib import Path
import re
import sys
import tempfile

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
PREP = PROJECT / "dati/preparazione"
for folder in ("scripts", "dati/qwen-cobol", "dati/preparazione", "dati/test-finale"):
    sys.path.insert(0, str(PROJECT / folder))

from valuta_cobol import (  # noqa: E402
    assemble,
    caller,
    execute,
    interface,
    matches,
    sandbox,
)

FROZEN_ON = "2026-12-22"
# The export depends on these files.
BUILDERS = (
    "dati/test-finale/base_v3.py",
    "dati/test-finale/casi_revisione_v3.jsonl",
    "dati/test-finale/esercizi_v3_facili.py",
    "dati/test-finale/esercizi_v3_medi.py",
    "dati/test-finale/esercizi_v3_difficili.py",
    "dati/test-finale/verifica_v3.py",
)
# The scoring rules: how answers are generated, scored, and compared.
RULES = (
    "scripts/genera_cobol.py",
    "scripts/miniple_sft.py",
    "scripts/valuta_cobol.py",
    "scripts/confronta_modelli.py",
)
LEVELS = {"easy": 30, "medium": 40, "hard": 30}
SOURCES = {
    "corpus": PROJECT / "dati/qwen-cobol/out/sft_coboleval.jsonl",
    "training v2": PREP / "v2/train.jsonl",
    "training v3.3": PREP / "v3.3/train.jsonl",
    "development v2.1": PREP / "sviluppo-v2.1/dev.jsonl",
    "final test v2": HERE / "v2/riferimenti.jsonl",
}
NEAREST = 3
SWAPS = {
    ">=": ">", ">": ">=", "<=": "<", "<": "<=", "+": "-", "-": "+", "*": "+",
    "AND": "OR", "OR": "AND", "NOT =": "=", "FUNCTION MIN": "FUNCTION MAX",
    "FUNCTION MAX": "FUNCTION MIN",
}
TOKEN = re.compile(
    r"""("[^"]*")|(?<=\s)(NOT =|>=|<=|[><+*=-]|AND|OR|FUNCTION MIN|FUNCTION MAX)(?=[\s(]|$)"""
    r"""|(?<![\w.-])(\d+)(?![\w-])"""
)
VERBS = re.compile(
    r"(MOVE|ADD|SUBTRACT|COMPUTE|IF|ELSE|PERFORM|EVALUATE|WHEN|EXIT|GOBACK|DIVIDE|"
    r"INSPECT|STRING|END-|$)"
)


def load():
    import base_v3

    if not base_v3.TASKS:
        import esercizi_v3_facili  # noqa: F401
        import esercizi_v3_medi  # noqa: F401
        import esercizi_v3_difficili  # noqa: F401

        if base_v3.REVIEWED:
            raise ValueError(f"Unused replacement cases: {sorted(base_v3.REVIEWED)}")
    return base_v3.TASKS


def fingerprint_of(tasks):
    return hashlib.sha256(
        json.dumps(tasks, sort_keys=True, ensure_ascii=False).encode()
    ).hexdigest()


def fits(value, decl):
    """Check that a value can be stored in its field without loss."""
    if isinstance(value, list):
        size = int(re.search(r"OCCURS (\d+)", decl)[1])
        return len(value) <= size and all(fits(v, decl.split("PIC")[1]) for v in value)
    if "X(" in decl:
        return len(value) <= int(re.search(r"X\((\d+)\)", decl)[1])
    whole, _, decimals = re.search(r"S?(9[9()\dV]*)", decl)[1].partition("V")
    whole, decimals = (
        sum(int(n or 1) for n in re.findall(r"9(?:\((\d+)\))?", part))
        for part in (whole, decimals)
    )
    scaled = Decimal(str(value)).scaleb(decimals)
    return (
        scaled == int(scaled)
        and abs(scaled) < 10 ** (whole + decimals)
        and (scaled >= 0 or "S9" in decl)
    )


def check_rules(tasks):
    levels = Counter(t["level"] for t in tasks)
    if levels != LEVELS:
        raise ValueError(f"Unexpected number of tasks per level: {levels}")
    for field in ("task_id", "entry_point", "description", "prompt", "completion"):
        if len({t[field] for t in tasks}) != len(tasks):
            raise ValueError(f"Repeated {field}")
    for t in tasks:
        fields = {p["name"]: p["decl"] for p in t["params"]}
        cases = t["cases"] + t["extra_cases"]
        if len(t["cases"]) < 10:
            raise ValueError(f"Fewer than 10 cases: {t['task_id']}")
        if t["trivial_passed"] > 0.4 * len(t["cases"]):
            raise ValueError(f"A trivial program passes too much: {t['task_id']}")
        if len({json.dumps(c["inputs"]) for c in cases}) != len(cases):
            raise ValueError(f"Repeated inputs: {t['task_id']}")
        for case in cases:
            if not all(fits(v, fields[k]) for k, v in case["inputs"].items()) or not fits(
                case["expected"], t["result"]["decl"]
            ):
                raise ValueError(f"A value does not fit its field: {case}")


def mistakes(completion):
    """Yield (description, program) for versions with one small mistake."""
    lines = completion.splitlines()
    start = next(i for i, line in enumerate(lines) if "PROCEDURE DIVISION" in line) + 1
    end = next(i for i, line in enumerate(lines) if line.strip() == "GOBACK.")

    def changed(index, line, note):
        text = [*lines[:index], line, *lines[index + 1 :]]
        return f"line {index + 1}, {note}: {lines[index].strip()}", "\n".join(text) + "\n"

    for i in range(start, end):
        line = lines[i]
        words = line.split()
        condition = {"IF", "WHEN", "UNTIL", "AND", "OR", "="} & {
            words[0], *(w for w in words if w in ("UNTIL", "AND", "OR"))
        }
        for m in TOKEN.finditer(line):
            old = m[2] or m[3]
            if m[1] or (old == "=" and not condition):
                continue
            new = str(int(old) + 1) if m[3] else "NOT =" if old == "=" else SWAPS[old]
            yield changed(i, line[: m.start()] + new + line[m.end() :], f"{old} to {new}")
        single = words[0] in ("ADD", "SUBTRACT", "COMPUTE", "MOVE") and VERBS.match(
            lines[i + 1].strip()
        )
        # Fields start at zero or spaces, so dropping such a MOVE changes nothing.
        if single and words[:2] not in (["MOVE", "0"], ["MOVE", "SPACES"]):
            blank = line[: len(line) - len(line.lstrip())] + "CONTINUE"
            yield changed(i, blank, "removed")


def try_mistake(task, program):
    """Run a wrong version until one case reveals it."""
    skeleton, layout, decl, count = interface(task["prompt"])
    cases = task["cases"] + task["extra_cases"]
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder)
        (work / "caller.cob").write_text(caller(task["task_id"], layout, cases, count))
        (work / "sub.cob").write_text(assemble(skeleton, program))
        command = "cobc -w -fixed -debug -x -o runner caller.cob sub.cob".split()
        if sandbox(work, command, 30)[0] != "ok":
            return {"state": "does not compile"}
        for number, case in enumerate(cases, 1):
            state, output = sandbox(work, ["./runner", str(number)], 2)
            if state != "ok" or not matches(output, case["expected"], decl, count):
                if number <= len(task["cases"]):
                    return {"state": "found"}
                return {"state": "missed", "case": case}
    return {"state": "same results"}


def run_part(shard, shards):
    """Run one part of the solutions and of their wrong versions.

    The sandboxes run one at a time: Modal containers cannot start several
    bubblewrap networks at once.
    """
    tasks = load()
    jobs = [(t, "solution", t["completion"]) for t in tasks]
    jobs += [(t, *wrong) for t in tasks for wrong in mistakes(t["completion"])]
    outcomes = []
    for task, note, program in jobs[shard::shards]:
        if note == "solution":
            cases = task["cases"] + task["extra_cases"]
            result = execute(task["task_id"], task["prompt"], cases, program)
            outcome = {
                "compiled": result["compiled"],
                "message": result.get("message", ""),
                "format": all(result["checks"].values()),
                "cases_run": len(result["cases"]),
                "cases_failed": [c for c in result["cases"] if c["state"] != "pass"],
            }
        else:
            outcome = try_mistake(task, program)
        outcomes.append({"task_id": task["task_id"], "version": note, **outcome})
    return {"tasks_sha256": fingerprint_of(tasks), "outcomes": outcomes}


def by_task(outcomes):
    """Join the outcomes of all parts into one record for each task."""
    runs = defaultdict(
        lambda: {"wrong_versions": Counter(), "missed": [], "same_results": []}
    )
    for row in outcomes:
        run = runs[row["task_id"]]
        if row["version"] == "solution":
            run.update({k: v for k, v in row.items() if k != "version"})
            continue
        run["wrong_versions"][row["state"]] += 1
        if row["state"] == "missed":
            run["missed"].append({"change": row["version"], "case": row["case"]})
        elif row["state"] == "same results":
            run["same_results"].append(row["version"])
    return dict(sorted(runs.items()))

def terms(text):
    return Counter(re.findall(r"[a-z]{3,}", text.lower()))


def compare_all():
    """Count tokens and compare every task with all known data."""
    from confronta_test_finale import CODE_THRESHOLD, TEXT_THRESHOLD
    from decontam_guard import DecontamGuard
    from prepara_v2 import compare_final
    from raggruppa_famiglie import load_jsonl, specification
    from tokenizers import Tokenizer
    from verifica_preliminare import fingerprint

    tasks = load()
    tokenizer = Tokenizer.from_file(
        str(PROJECT / "miniple-challenge/baselines/validation/tokenizer.json")
    )
    size = {
        t["task_id"]: [
            len(tokenizer.encode(t[k], add_special_tokens=False).ids)
            for k in ("prompt", "completion")
        ]
        for t in tasks
    }
    guard = DecontamGuard(str(PROJECT / "riferimenti/coboleval"))
    signals = []
    for t in tasks:
        flagged, reason, problem = guard.check(t["skeleton"] + "\n" + t["completion"])
        if flagged:
            signals.append([t["task_id"], "COBOLEval", problem, reason])

    def record(row):
        prompt = row["prompt"] if "prompt" in row else row["messages"][0]["content"]
        done = row.get("completion") or row["messages"][1]["content"]
        call = re.search(r">>> (\w+)\(", prompt)
        entry = row.get("entry_point") or (
            call[1] if call else re.sub(r"^\w+?-", "", row["task_id"])
        )
        return {
            "task_id": row["task_id"],
            "row": {
                "task_id": row["task_id"],
                "family_id": row["task_id"],
                "messages": [{"content": prompt}],
            },
            "spec": {"entry_point": entry},
            "completion": done,
            "body_sha256": fingerprint({"task_id": row["task_id"], "completion": done}),
        }

    pool = {name: [record(r) for r in load_jsonl(path)] for name, path in SOURCES.items()}
    pool["this test"] = [record(t) for t in tasks]
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "tasks.jsonl"
        write_jsonl(path, tasks)
        for name, records in pool.items():
            for row in compare_final(records, path):
                for match in row["matches"]:
                    if match["family_id"] == row["task_id"]:
                        continue
                    for signal, found in match["signals"].items():
                        signals.append([row["task_id"], name, found["task_id"], signal])

    # The closest descriptions by shared rare words, for the review by hand.
    texts = {}
    for name, records in pool.items():
        for r in records:
            text = specification(r["row"]["messages"][0]["content"])
            texts.setdefault(text, (name, r["task_id"]))
    found = Counter(word for text in texts for word in terms(text))

    def vector(text):
        v = {
            w: (1 + math.log(k)) * math.log(1 + len(texts) / found[w])
            for w, k in terms(text).items()
        }
        norm = math.sqrt(sum(x * x for x in v.values())) or 1
        return {w: x / norm for w, x in v.items()}

    vectors = {text: vector(text) for text in texts}
    nearest = {}
    for t in tasks:
        own = vectors[specification(t["prompt"])]
        scores = sorted(
            (
                (sum(x * v.get(w, 0) for w, x in own.items()), text)
                for text, v in vectors.items()
                if texts[text][1] != t["task_id"]
            ),
            reverse=True,
        )
        nearest[t["task_id"]] = [
            [round(score, 3), *texts[text], text] for score, text in scores[:NEAREST]
        ]
    return {
        "tasks_sha256": fingerprint_of(tasks),
        "tokens": size,
        "signals": signals,
        "nearest": nearest,
        "thresholds": {
            "code_5grams": CODE_THRESHOLD,
            "description_3grams": TEXT_THRESHOLD,
        },
        "compared_examples": {name: len(records) for name, records in pool.items()},
        "compared_sha256": {
            name: hashlib.sha256(path.read_bytes()).hexdigest()
            for name, path in SOURCES.items()
        },
    }


def file_sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_jsonl(path, rows):
    with path.open("w", encoding="utf-8", newline="\n") as file:
        for row in rows:
            print(json.dumps(row, ensure_ascii=False), file=file)


def problems(tasks, evidence):
    """List everything that must be solved before the export."""
    found = []
    if evidence["tasks_sha256"] != fingerprint_of(tasks):
        found.append("The evidence belongs to a different version of the tasks")
    runs = by_task(evidence["outcomes"])
    expected = {(t["task_id"], w[0]) for t in tasks for w in mistakes(t["completion"])}
    expected |= {(t["task_id"], "solution") for t in tasks}
    if expected != {(row["task_id"], row["version"]) for row in evidence["outcomes"]}:
        return [*found, "The evidence does not cover every version of every task"]
    for name, r in runs.items():
        if not r["compiled"]:
            found.append(f"{name} does not compile: {r['message']}")
        elif not r["format"] or r["cases_failed"]:
            found.append(f"{name} fails: {r['format']} {r['cases_failed'][:2]}")
        found += [f"{name} misses a mistake: {m}" for m in r["missed"]]
        if not r["wrong_versions"].get("found"):
            found.append(f"{name} has no wrong version that fails")
    for name, (prompt, answer) in evidence["tokens"].items():
        # Four chat markers before the answer and one after it.
        if prompt + 4 + max(answer + 1, 1024) > 2048:
            found.append(f"{name} is too long: {prompt} + {answer} tokens")
    return found


def review_page(tasks, runs, nearest, level):
    out = [
        f"# Final test V3: {level} tasks",
        "",
        "For each task, check that the description is clear, that the expected results "
        "follow from it, and that it does not repeat a task you know.",
    ]
    for t in tasks:
        if t["level"] != level:
            continue
        out += [
            "",
            f"## {t['task_id']}",
            "",
            f"{t['logic_category']}, {t['logic_group']} kind of logic",
            "",
            t["description"],
            "",
            "| Inputs | Expected |",
            "|---|---|",
        ]
        for case in t["cases"]:
            inputs = ", ".join(
                f"{k[2:]}={json.dumps(v)}" for k, v in case["inputs"].items()
            )
            out.append(
                f"| `{inputs}` | `{json.dumps(case['expected'])}` |".replace("\\|", "|")
            )
        out += ["", "```cobol", t["completion"].rstrip("\n"), "```", "", "Closest known tasks:", ""]
        out += [f"- {name} ({where}): {text}" for _, where, name, text in nearest[t["task_id"]]]
    return "\n".join(out) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", type=Path, required=True)
    parser.add_argument("--out-dir", type=Path, required=True)
    args = parser.parse_args()
    if args.out_dir.exists():
        parser.error("Choose a new output folder")
    tasks = load()
    check_rules(tasks)
    evidence = json.loads(args.evidence.read_text(encoding="utf-8"))
    found = problems(tasks, evidence)
    if found:
        sys.exit("\n".join(found))
    args.out_dir.mkdir(parents=True)
    public = ("task_id", "prompt")
    labels = ("task_id", "level", "logic_category", "logic_group", "worked_example")
    solution = (
        "task_id", "entry_point", "description", "prompt", "skeleton", "params",
        "result", "completion",
    )
    for name, fields in (
        ("prompt.jsonl", public),
        ("casi-nascosti.jsonl", ("task_id", "cases")),
        ("riferimenti.jsonl", solution),
        ("etichette.jsonl", labels),
    ):
        split = {"split": "finale-v3"} if name == "etichette.jsonl" else {}
        write_jsonl(
            args.out_dir / name, [split | {k: t[k] for k in fields} for t in tasks]
        )
    runs = list(by_task(evidence.pop("outcomes")).values())
    totals = defaultdict(int)
    for r in runs:
        for state, number in r["wrong_versions"].items():
            totals[state] += number
    report = {
        "tasks": len(tasks),
        "levels": Counter(t["level"] for t in tasks),
        "groups": Counter(t["logic_group"] for t in tasks),
        "worked_examples": sum(t["worked_example"] for t in tasks),
        "hidden_cases": sum(len(t["cases"]) for t in tasks),
        "extra_cases_checked": sum(len(t["extra_cases"]) for t in tasks),
        "most_cases_passed_by_a_trivial_program": max(t["trivial_passed"] for t in tasks),
        "wrong_versions": totals,
        **{k: v for k, v in evidence.items() if k != "nearest"},
        "runs": runs,
    }
    for name, data in (("verifica.json", report), ("vicini.json", evidence["nearest"])):
        text = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
        (args.out_dir / name).write_text(text, encoding="utf-8", newline="\n")
    for level in LEVELS:
        page = review_page(tasks, runs, evidence["nearest"], level)
        (args.out_dir / f"revisione-{level}.md").write_text(
            page, encoding="utf-8", newline="\n"
        )
    outputs = {path.name: file_sha256(path) for path in sorted(args.out_dir.iterdir())}
    known = [path.relative_to(PROJECT).as_posix() for path in SOURCES.values()]
    manifest = {
        "version": "v3",
        "frozen_on": FROZEN_ON,
        "exercises": len(tasks),
        "hidden_cases": report["hidden_cases"],
        "levels": report["levels"],
        "groups": report["groups"],
        "inputs_sha256": {n: file_sha256(PROJECT / n) for n in (*BUILDERS, *known)},
        "rules_sha256": {n: file_sha256(PROJECT / n) for n in RULES},
        "outputs_sha256": outputs,
    }
    path = args.out_dir / "manifest-v3.json"
    path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8", newline="\n")
    outputs[path.name] = file_sha256(path)
    lines = "".join(f"{digest}  {name}\n" for name, digest in sorted(outputs.items()))
    (args.out_dir / "SHA256SUMS").write_text(lines, encoding="utf-8", newline="\n")
    print(f"{len(tasks)} tasks and {report['hidden_cases']} hidden cases exported")


if __name__ == "__main__":
    main()
