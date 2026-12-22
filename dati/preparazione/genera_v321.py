"""Reproduce the 11 numeric width repairs on top of frozen training V3.2."""

import argparse
import json
import re
import subprocess
import tempfile
from pathlib import Path

import genera_v3 as base

SOURCE = base.HERE / "v3.2"
FIXTURES = base.HERE / "casi-overflow-v321.jsonl"
WIDTHS = {
    "ABS-DIFF-2": {"RESULT": 10},
    "HA-TWOPT-01": {"WS-SUM": 5},
    "HA-TWOPT-02": {"WS-SUM": 5},
    "HA-TWOPT-03": {"WS-AREA": 6, "RESULT": 6},
    "HA-TWOPT-04": {"WS-SUM": 5, "WS-BEST": 5, "WS-DIFF": 5, "RESULT": 5},
    "HA-TWOPT-RAIN-1": {"RESULT": 6},
    "HA-TWOPT-REV-1": {"WS-SUM": 5},
    **{f"HA-TWOPT-VAR-{n}": {"WS-SUM": 5} for n in (30, 45, 70, 90)},
}


def widen(row, tokenizer):
    task = row["task_id"]
    for field, digits in WIDTHS[task].items():
        message = row["messages"][0 if field == "RESULT" else 1]
        old = r"S9\(9\)" if task == "ABS-DIFF-2" else r"9\(4\)"
        text, count = re.subn(
            rf"(\b{field} +PIC ){old}\.",
            rf"\g<1>9({digits}).",
            message["content"],
        )
        if count != 1:
            raise ValueError(f"Unexpected declaration for {task} {field}")
        message["content"] = text
    if base.count_tokens(row, tokenizer) != (
        row["input_tokens"],
        row["assistant_targets"],
    ):
        raise ValueError(f"Token budget changed for {task}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=base.HERE / "v3.2.1")
    parser.add_argument("--compiler-prefix", type=Path)
    args = parser.parse_args()
    if args.out.exists():
        parser.error("Choose an unused output path")
    prefix = args.compiler_prefix.resolve() if args.compiler_prefix else None
    compiler = str(prefix / "bin/cobc") if prefix else "cobc"
    version = subprocess.check_output([compiler, "-V"], text=True).splitlines()[0]
    prior = base.verified_references(SOURCE, version)
    parent = json.loads((SOURCE / "riepilogo.json").read_text())
    base.verify_files(base.ROOT, parent["inputs_sha256"])
    for directory in (base.DEV, base.TEST):
        base.verify_files(directory, base.checksums(directory / "SHA256SUMS"))
    tokenizer_path = base.UPSTREAM / "baselines/validation/tokenizer.json"
    if base.sha(tokenizer_path) != base.TOKENIZER_SHA256:
        raise ValueError("Unexpected MiniPLE tokenizer")
    tokenizer = base.Tokenizer.from_file(str(tokenizer_path))
    rows = base.read(SOURCE / "train.jsonl")
    by_id = {row["task_id"]: row for row in rows}
    ledger = base.read(SOURCE / "registro.jsonl")
    retained = {r["task_id"]: r for r in ledger if r["state"] == "retained"}
    added = base.read(FIXTURES)
    cases = {item["task_id"]: item["cases"] for item in added}
    total = sum(map(len, cases.values()))
    if (
        len(rows) != len(by_id)
        or retained.keys() != by_id.keys()
        or len(added) != len(WIDTHS)
        or cases.keys() != WIDTHS.keys()
        or cases.keys() & prior.keys()
        or total != 176
    ):
        raise ValueError("Unexpected source rows or regression fixtures")

    index = base.overlap_index()
    failures = 0
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.out.parent) as work:
        base.init_worker(prefix, Path(work))
        for task, tests in cases.items():
            row = by_id[task]
            if len(tests) < 8 or len(
                {json.dumps(t["inputs"], sort_keys=True) for t in tests}
            ) != len(tests):
                raise ValueError(f"Invalid fixture coverage for {task}")
            before = base.validate_batch((row, tests, None))
            if not before or before["state"] != "mismatch":
                raise ValueError(f"Could not reproduce overflow for {task}: {before}")
            failures += len(before["mismatches"])
            widen(row, tokenizer)
            if list(base.overlaps(row, index)):
                raise ValueError(f"Evaluation overlap for {task}")
            after = base.validate_batch((row, tests, None))
            if after:
                raise ValueError(after)
            retained[task].update(
                repair="V3.2.1 numeric field width", new_runtime_cases=len(tests)
            )
        if failures != 26:
            raise ValueError(f"Unexpected baseline mismatch count: {failures}")
        records = base.read(SOURCE / "casi.jsonl") + added
        ids = [c["case_id"] for record in records for c in record["cases"]]
        if len(set(ids)) != len(ids):
            raise ValueError("Repeated case ID")
        summary = {
            "parent": SOURCE.name,
            "train_rows": len(rows),
            "families": len({r["family_id"] for r in rows}),
            "new_rows": 0,
            "new_families": 0,
            "corrected": list(cases),
            "new_cases": total,
            "prior_mismatches_on_new_cases": failures,
            "reused_references": len(prior),
            "checked_references": len(records),
            "passed_cases": len(ids),
            "compiler": version,
            "tokenizer_sha256": base.TOKENIZER_SHA256,
            "input_tokens": sum(r["input_tokens"] for r in rows),
            "assistant_targets": sum(r["assistant_targets"] for r in rows),
            "inputs_sha256": {
                str(p.relative_to(base.ROOT)): base.sha(p)
                for p in (
                    SOURCE / "SHA256SUMS",
                    FIXTURES,
                    Path(__file__).resolve(),
                    base.HERE / "genera_v3.py",
                    base.DEV / "SHA256SUMS",
                    base.TEST / "SHA256SUMS",
                )
            },
        }
        staging = Path(work) / "export"
        staging.mkdir()
        for name, data in [("train", rows), ("casi", records), ("registro", ledger)]:
            base.write_rows(staging / f"{name}.jsonl", data)
        (staging / "riepilogo.json").write_text(json.dumps(summary, indent=2) + "\n")
        (staging / "SHA256SUMS").write_text(
            "".join(
                f"{base.sha(path)}  {path.name}\n" for path in sorted(staging.iterdir())
            )
        )
        staging.rename(args.out)
    print(f"V3.2.1 passed {total} cases on {len(cases)} corrected rows.")


if __name__ == "__main__":
    main()
