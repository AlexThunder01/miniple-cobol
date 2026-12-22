"""Append and validate the 500 V3.2 exercises on CPU."""

import argparse
import json
import shutil
import subprocess
import tempfile
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from itertools import combinations
from pathlib import Path

import genera_v3 as base
from specifiche_v32 import catalog

QUOTAS = {
    "stateful parsing": 84,
    "bounded event simulation": 80,
    "fixed-point calculations": 80,
    "search and ordering": 72,
    "allocation and optimization": 64,
    "stacks and queues": 60,
    "grid traversal and propagation": 44,
    "circular intervals": 16,
}


def training_rows(tokenizer, intro):
    for number, (row, cases) in enumerate(
        base.candidate_rows(tokenizer, intro, catalog()), 1
    ):
        previous = row["task_id"]
        task = f"V32-{number:04}"
        row["task_id"] = task
        row["family_id"] = row["family_id"].replace("F-V3-", "F-V32-", 1)
        for msg in row["messages"]:
            msg["content"] = msg["content"].replace(previous, task)
        row["input_tokens"], row["assistant_targets"] = base.count_tokens(
            row, tokenizer
        )
        for case in cases:
            case["case_id"] = case["case_id"].replace(previous, task, 1)
        yield row, cases


def append_rows(source, target, added):
    shutil.copyfile(source, target)
    with target.open("a", encoding="utf-8", newline="\n") as out:
        for row in added:
            out.write(json.dumps(row, ensure_ascii=False) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=base.HERE / "v3.2")
    parser.add_argument("--compiler-prefix", type=Path)
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    if args.out.exists():
        parser.error("Choose an unused output path")
    prefix = args.compiler_prefix.resolve() if args.compiler_prefix else None
    compiler = str(prefix / "bin/cobc") if prefix else "cobc"
    version = subprocess.check_output([compiler, "-V"], text=True).splitlines()[0]

    prior = base.HERE / "v3.1.1"
    for folder in (prior, base.DEV, base.TEST):
        base.verify_files(folder, base.checksums(folder / "SHA256SUMS"))
    old_summary = json.loads((prior / "riepilogo.json").read_text())
    base.verify_files(base.ROOT, old_summary["inputs_sha256"])
    tokenizer_path = base.UPSTREAM / "baselines/validation/tokenizer.json"
    if base.sha(tokenizer_path) != base.TOKENIZER_SHA256:
        raise ValueError("Unexpected MiniPLE tokenizer")
    tokenizer = base.Tokenizer.from_file(str(tokenizer_path))
    inherited = base.read(prior / "train.jsonl")
    intro = base.prompt(inherited[0]).split("\n\n```cobol", 1)[0]
    index = base.overlap_index()
    bodies = {base.body_key(base.completion(row)) for row in inherited}
    prompts = set()
    fresh = list(training_rows(tokenizer, intro))
    domains = Counter(row["domain"] for row, _ in fresh)
    families = Counter(row["family_id"] for row, _ in fresh)
    if domains != QUOTAS or len(families) != 125 or set(families.values()) != {4}:
        raise ValueError("Unexpected V3.2 distribution")

    errors = []
    observed = defaultdict(list)
    for row, cases in fresh:
        task = row["task_id"]
        text = base.prompt_key(base.prompt(row).replace(task, "PROGRAM"))
        body = base.body_key(base.completion(row))
        hits = list(base.overlaps(row, index))
        if text in prompts or body in bodies:
            errors.append((task, row["family_id"], "duplicate"))
        prompts.add(text)
        bodies.add(body)
        if hits:
            errors.append((task, row["family_id"], hits))
        if len({json.dumps(c["inputs"], sort_keys=True) for c in cases}) != len(cases):
            raise ValueError(f"Duplicate fixture input for {task}")
        if len(cases) < 8 or len({json.dumps(c["expected"]) for c in cases}) < 2:
            raise ValueError(f"Non-discriminating fixtures for {task}")
        observed[row["family_id"]].append(
            (
                task,
                {json.dumps(c["inputs"], sort_keys=True): c["expected"] for c in cases},
            )
        )
        if row["assistant_targets"] > 1024:
            errors.append(
                (task, row["family_id"], "generation limit", row["assistant_targets"])
            )
    for family, members in observed.items():
        for (task, a), (other, b) in combinations(members, 2):
            if not any(a[key] != b[key] for key in a.keys() & b.keys()):
                errors.append(
                    (task, family, "no discriminating input for sibling", other)
                )
    if errors:
        print(json.dumps(errors, indent=2))
        raise SystemExit("V3.2 preflight failed")

    args.out.parent.mkdir(parents=True, exist_ok=True)
    with (
        tempfile.TemporaryDirectory(dir=args.out.parent) as scratch,
        ProcessPoolExecutor(
            args.workers, initializer=base.init_worker, initargs=(prefix, Path(scratch))
        ) as pool,
    ):
        results = pool.map(
            base.validate_batch,
            ((row, cases, None) for row, cases in fresh),
            chunksize=4,
        )
        failures = []
        for checked, failure in enumerate(results, 1):
            if failure:
                failures.append(failure["task_id"])
                print(json.dumps(failure), flush=True)
            if checked % 50 == 0:
                print(
                    f"Checked {checked}/500 references, {len(failures)} failures",
                    flush=True,
                )
    if failures:
        raise SystemExit("V3.2 validation failed")

    rows = [row for row, _ in fresh]
    all_rows = inherited + rows
    ncases = sum(len(cases) for _, cases in fresh)
    summary = {
        "train_rows": len(all_rows),
        "families": len({row["family_id"] for row in all_rows}),
        "parent": "v3.1.1",
        "new_rows": len(rows),
        "new_families": len(families),
        "new_rows_by_domain": dict(domains),
        "new_assistant_targets_by_domain": {
            name: sum(r["assistant_targets"] for r in rows if r["domain"] == name)
            for name in domains
        },
        "new_cases": ncases,
        "passed_cases": old_summary["passed_cases"] + ncases,
        "checked_references": old_summary["checked_references"] + len(rows),
        "compiler": version,
        "input_tokens": sum(row["input_tokens"] for row in all_rows),
        "assistant_targets": sum(row["assistant_targets"] for row in all_rows),
        "max_new_assistant_targets": max(row["assistant_targets"] for row in rows),
        "tokenizer_sha256": base.TOKENIZER_SHA256,
        "inputs_sha256": {
            str(f.relative_to(base.ROOT)): base.sha(f)
            for f in (
                prior / "SHA256SUMS",
                base.DEV / "SHA256SUMS",
                base.TEST / "SHA256SUMS",
                base.HERE / "genera_v3.py",
                Path(__file__).resolve(),
                base.HERE / "specifiche_v32.py",
            )
        },
    }
    with tempfile.TemporaryDirectory(dir=args.out.parent) as work:
        staging = Path(work) / "export"
        staging.mkdir()
        append_rows(prior / "train.jsonl", staging / "train.jsonl", rows)
        append_rows(
            prior / "casi.jsonl",
            staging / "casi.jsonl",
            ({"task_id": row["task_id"], "cases": cases} for row, cases in fresh),
        )
        append_rows(
            prior / "registro.jsonl",
            staging / "registro.jsonl",
            (
                {
                    "task_id": row["task_id"],
                    "family_id": row["family_id"],
                    "state": "retained",
                    "origin": "synthetic v3.2 catalog",
                    "new_runtime_cases": len(cases),
                }
                for row, cases in fresh
            ),
        )
        (staging / "riepilogo.json").write_text(
            json.dumps(summary, indent=2) + "\n", encoding="utf-8"
        )
        (staging / "SHA256SUMS").write_text(
            "".join(
                f"{base.sha(path)}  {path.name}\n" for path in sorted(staging.iterdir())
            ),
            encoding="utf-8",
        )
        staging.rename(args.out)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
