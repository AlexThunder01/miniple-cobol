"""Build the training-only V3.3 export from the frozen V3.2.1 release."""

import argparse
import json
import operator
import re
import subprocess
import tempfile
import textwrap
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from itertools import combinations
from pathlib import Path

import genera_v3 as base
from specifiche_v33 import catalog

SOURCE = base.HERE / "v3.2.1"
INHERITED = base.HERE / "casi-ereditati-v33.jsonl"
NORM = "STAT-NORM000"
FILTERS = {
    "010": (">", 100, operator.gt),
    "030": ("<", 100, operator.lt),
    "050": ("=", 50, operator.eq),
    "070": ("!=", 50, operator.ne),
    "090": (">", 500, operator.gt),
    "110": ("<", 500, operator.lt),
}


def consolidate(rows):
    """Preserve different interfaces and algorithms, including large families."""
    sizes = Counter(r["family_id"] for r in rows)
    first, retired = {}, {}
    for row in rows:
        family, task = row["family_id"], row["task_id"]
        if sizes[family] <= 5:
            continue
        if family == "F-STAT-NORM000":
            target = NORM
        elif task.startswith("HA-BSEARCH-VAR-"):
            target = "HA-BSEARCH-01"
        else:
            signature = (
                family,
                base.layout_key(base.prompt(row)),
                base.body_key(base.completion(row)),
            )
            target = first.setdefault(signature, task)
        if target != task:
            retired[task] = target
    if len(retired) != 108 or set(retired).intersection(retired.values()):
        raise ValueError("Unexpected V3.2.1 consolidation")
    return retired


def logic(row):
    """Prefer known algorithms. Otherwise classify the reference control flow."""
    family, task = row["family_id"], row["task_id"]
    for prefix, label in (
        (("F-V32-ALLOCATION-BINS-",), "greedy allocation"),
        (
            ("F-V32-ALLOCATION-", "F-V3-SUBSEQUENCE-", "F-V32-GRID-PATH-"),
            "dynamic programming",
        ),
        (("F-V3-EVENT-BUFFER-", "F-V32-BUFFER-"), "stack or queue"),
        (
            ("F-V3-RUN-", "F-V32-SCANNER-", "F-V33-SECTION-", "F-V3-BALANCE-"),
            "state machine",
        ),
        (("F-V32-EVENT-", "F-V3-BINS-"), "simulation"),
        (("F-V3-GRID-", "F-V32-GRID-"), "grid traversal"),
        (("F-V32-SEARCH-BOUNDARY-", "F-V32-SEARCH-RANK-"), "binary search"),
        (("F-V32-SEARCH-PAIR-",), "two pointers"),
        (
            (
                "F-V32-SEARCH-SELECT-",
                "F-V32-SEARCH-DISTINCT-",
                "F-V33-MEDIAN-",
                "F-REC-SORT-",
            ),
            "sorting and selection",
        ),
        (("F-V3-WINDOW-",), "window aggregation"),
    ):
        if family.startswith(prefix):
            return label
    if task.startswith("HA-BSEARCH") and "PEAK" not in task:
        return "binary search"
    if task.startswith("HA-TWOPT") and "PART" not in task:
        return "two pointers"
    if row["domain"] in ("sliding_window", "stats/moving_avg"):
        return "window aggregation"
    body = base.completion(row).upper().split("PROCEDURE DIVISION")[-1]
    depth = loops = 0
    for op in re.findall(r"\b(?:END-PERFORM|PERFORM)\b", body):
        if op == "PERFORM":
            depth += 1
            loops += 1
            if depth > 1:
                return "nested loops"
        else:
            depth -= 1
    if loops:
        return "single loop" if loops == 1 else "multiple loops"
    return "conditional" if re.search(r"\b(IF|EVALUATE)\b", body) else "straight-line"


def label(rows):
    votes = defaultdict(Counter)
    for row in rows:
        votes[row["family_id"]][row["domain"]] += 1
    for row in rows:
        domains = votes[row["family_id"]]
        # Prefer a substantive domain to a variant provenance label.
        domain = min(domains, key=lambda d: (d in {"mirror", "idiom"}, -domains[d], d))
        if row["domain"] != domain:
            row["source_domain"] = row["domain"]
            row["domain"] = domain
        row["logic_category"] = logic(row)


def normalization_cases():
    arrays = [
        [],
        [6],
        [9, 9, 9],
        [-6, -6],
        [-20, -10, -15],
        [30, 40, 50],
        [1, 2, 4, 8],
        [-999999999, 0, 999999999],
        list(range(10)),
        [70, 50, 80, 40, 30, 20],
    ]
    # Each old solution initialized both bounds from a literal in its example.
    # Shift a sequence above that literal, keeping the original input length.
    for original in base.read(SOURCE / "train.jsonl"):
        if original["family_id"] == "F-STAT-NORM000":
            count = int(re.search(r"normalize (\d+) values", base.prompt(original))[1])
            seed = int(
                re.search(r"MOVE (-?\d+) TO WS-MIN", base.completion(original))[1]
            )
            arrays.append(list(range(seed + 100, seed + 100 + count)))
    for values in arrays:
        span = max(values) - min(values) if values else 0
        yield (
            {"L-VALUES": values, "L-COUNT": len(values)},
            [(x - min(values)) * 100 // span if span else 0 for x in values],
        )


def repair(row):
    """Generalize example-specific prompts and supply independent stress cases."""
    t = row["task_id"]
    tests = []
    if t == NORM:
        rule = "Normalize the first L-COUNT values (0..10) to 0..100. For each x truncate 100 * (x - minimum) / (maximum - minimum) toward zero. Return all zeros for empty or constant input. Zero-fill unused entries."
        answer = row["messages"][1]
        answer["content"] = answer["content"].replace(
            "MOVE 16 TO WS-MIN\n           MOVE 16 TO WS-MAX",
            "MOVE 0 TO WS-MIN WS-MAX\n           IF L-COUNT > 0\n               MOVE L-VALUES(1) TO WS-MIN WS-MAX\n           END-IF",
        )
        tests = list(normalization_cases())
    elif t == "WORD-CAP-0":
        rule = "For every space-delimited word in L-TEXT, uppercase the first character and lowercase all others. Preserve spacing. Right-pad with spaces."
        for s in [
            "",
            "a",
            "A",
            " x  Y",
            "HELLO",
            "7AA bB",
            "a" * 50,
            "a-B_c",
            "aa BB cc",
            "One  TWO",
        ]:
            tests.append(
                ({"L-TEXT": s}, " ".join(w.capitalize() for w in s.split(" ")))
            )
    elif t.startswith("REC-FILT-R-"):
        symbol, limit, compare = FILTERS[t[-3:]]
        rule = f"Scan the first L-COUNT records (0..20). Return the keys whose associated value is {symbol} {limit}, in input order. Zero-fill unused entries."
        row["messages"][1]["content"] = base.completion(row).replace(
            "UNTIL WS-I > L-COUNT", "UNTIL WS-I > 100", 1
        )
        for vals in (
            [],
            [0],
            [limit],
            [limit - 1, limit, limit + 1],
            [700, -22, 50, 100, 500],
            [-1] * 20,
            [limit] * 20,
            [50, 50, 900],
            [999999999, -999999999],
        ):
            keys = list(range(11, 11 + len(vals)))
            tests.append(
                (
                    {"L-KEYS": keys, "L-VALUES": vals, "L-COUNT": len(vals)},
                    [
                        key
                        for key, v in zip(keys, vals, strict=True)
                        if compare(v, limit)
                    ],
                )
            )
    elif t.startswith("REC-LOOK-P-"):
        target = "value" if t.endswith("015") else "1-based position"
        rule = f"Search the first L-COUNT records (0..20). Return the {target} of the last record with key L-TARGET-KEY, or zero if absent."
        tests = [
            (
                {
                    "L-KEYS": [1, 2, 1],
                    "L-VALUES": [4, 5, 6],
                    "L-COUNT": 3,
                    "L-TARGET-KEY": 1,
                },
                6 if target == "value" else 3,
            )
        ]
    elif t.startswith("REC-SORT-K-"):
        order = "ascending" if t.endswith("000") else "descending"
        rule = f"Stably sort the first L-COUNT records (0..20) by value in {order} order. Return the ordered keys and zero-fill remaining entries."
        tests = [
            (
                {"L-KEYS": [8, 1, 7], "L-VALUES": [5, 5, 2], "L-COUNT": 3},
                [7, 8, 1] if order == "ascending" else [8, 1, 7],
            )
        ]
    elif t == "REC-GRPS-U-000":
        rule = "Use the first L-COUNT records (0..20). For keys 1 through L-N-CATS (1..20), return the sum of values for each key in key order. Missing and unused entries are zero. Values are in -99999999..99999999."
    elif t == "REC2-DEDUP-016":
        rule = "Read the first L-COUNT records (0..20). Store distinct keys in L-OUT-KEYS in first appearance order. Return the maximum value for each key in that order. Zero-fill remaining RESULT entries."
    elif t == "STAT-WMEAN003":
        rule = "Use the first L-COUNT entries (0..10). Return 100 times the weighted mean of L-VALUES with weights L-WEIGHTS, truncated toward zero. Return zero for total weight zero."
    elif t == "HA-TWOPT-01":
        rule = "Consider the first L-COUNT entries (0..20) of L-VALUES, sorted in nondecreasing order. Return 1 if two distinct positions sum to L-TARGET, otherwise 0."
    elif t == "HA-BSEARCH-01":
        return []
    elif row["family_id"] == "F-ABS-VALUES":
        for vals in (
            [],
            [0],
            [-1],
            [1],
            [2, -3],
            [-999999999, 999999999],
            [1, -1] * 10,
            [-7] * 5,
        ):
            data = (
                {"L-ITEMS": vals, "L-SIZE": len(vals)}
                if t.startswith("V-")
                else {"L-VALUES": vals, "L-COUNT": len(vals)}
            )
            tests.append((data, list(map(abs, vals))))
        return tests
    else:
        raise ValueError(t)
    prompt = row["messages"][0]
    start = prompt["content"].index("      * ")
    end = prompt["content"].index("      * Complete", start)
    example = prompt["content"].find("      * >>>", start, end)
    if example >= 0:
        end = example
    prompt["content"] = (
        prompt["content"][:start]
        + "".join("      * " + line + "\n" for line in textwrap.wrap(rule, width=63))
        + prompt["content"][end:]
    )
    return tests


def merged_cases(retired, prior, rows):
    data = {t: cs for t, (_, cs) in prior.items()}
    for record in base.read(INHERITED):
        if record["task_id"] in data:
            raise ValueError("Duplicate inherited case source")
        data[record["task_id"]] = record["cases"]
    buckets = defaultdict(dict)
    for task in sorted(retired.keys() | set(retired.values())):
        dest = retired.get(task, task)
        for case in data[task]:
            key = json.dumps(case["inputs"], sort_keys=True)
            saved = buckets[dest].setdefault(key, (case["inputs"], case["expected"]))
            if saved[1] != case["expected"]:
                raise ValueError(f"Conflicting expectations for {task}")
    for dest, bucket in buckets.items():
        for inputs, output in repair(rows[dest]):
            key = json.dumps(inputs, sort_keys=True)
            if bucket.setdefault(key, (inputs, output))[1] != output:
                raise ValueError(dest)
        yield dest, base.fixtures(dest, bucket.values())


def additions(tokenizer, intro):
    for row, tests in base.candidate_rows(tokenizer, intro, catalog()):
        old = row["task_id"]
        task = old.replace("V3-", "V33-")
        row["task_id"] = task
        row["family_id"] = row["family_id"].replace("F-V3-", "F-V33-")
        for msg in row["messages"]:
            msg["content"] = msg["content"].replace(old, task)
        for test in tests:
            test["case_id"] = test["case_id"].replace(old, task)
        yield row, tests


def output_key(y):
    return json.dumps(y.rstrip(" ") if isinstance(y, str) else y)


def preflight(rows, tests, tokenizer):
    index = base.overlap_index()
    groups = defaultdict(list)
    bodies = {
        base.body_key(base.completion(r))
        for t, r in rows.items()
        if not t.startswith("V33-")
    }
    for task, cs in tests.items():
        r = rows[task]
        r["input_tokens"], r["assistant_targets"] = base.count_tokens(r, tokenizer)
        if r["assistant_targets"] > 1024 or any(
            len(l) > 72 for l in base.completion(r).splitlines()
        ):
            raise ValueError(f"Completion too long for {task}")
        outputs = {
            json.dumps(c["inputs"], sort_keys=True): output_key(c["expected"])
            for c in cs
        }
        if len(outputs) != len(cs) or len(cs) < 8 or len(set(outputs.values())) < 2:
            raise ValueError(f"Insufficient coverage for {task}")
        matches = list(base.overlaps(r, index))
        if matches:
            raise ValueError(f"{task} overlaps {matches}")
        if task.startswith("V33-"):
            body = base.body_key(base.completion(r))
            if body in bodies:
                raise ValueError(f"Duplicate body for {task}")
            bodies.add(body)
            groups[r["family_id"]].append(outputs)
    if len(groups) != 27 or any(len(siblings) != 4 for siblings in groups.values()):
        raise ValueError("Invalid replacement families")
    for group, siblings in groups.items():
        for a, b in combinations(siblings, 2):
            if not any(a[k] != b[k] for k in a.keys() & b.keys()):
                raise ValueError(f"Indistinguishable variants in {group}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=base.HERE / "v3.3")
    parser.add_argument("--compiler-prefix", type=Path)
    parser.add_argument("--workers", type=int, default=2)
    args = parser.parse_args()
    if args.out.exists():
        parser.error("Choose an unused output path")
    prefix = args.compiler_prefix.resolve() if args.compiler_prefix else None
    compiler = str(prefix / "bin/cobc") if prefix else "cobc"
    version = subprocess.check_output([compiler, "-V"], text=True).splitlines()[0]
    prior = base.verified_references(SOURCE, version)
    for folder in (base.DEV, base.TEST):
        base.verify_files(folder, base.checksums(folder / "SHA256SUMS"))
    base.verify_files(
        base.ROOT, json.loads((SOURCE / "riepilogo.json").read_text())["inputs_sha256"]
    )
    tokenizer_path = base.UPSTREAM / "baselines/validation/tokenizer.json"
    if base.sha(tokenizer_path) != base.TOKENIZER_SHA256:
        raise ValueError("Unknown tokenizer")
    tokenizer = base.Tokenizer.from_file(str(tokenizer_path))
    original = base.read(SOURCE / "train.jsonl")
    retired = consolidate(original)
    rows = {r["task_id"]: r for r in original if r["task_id"] not in retired}
    tests = dict(merged_cases(retired, prior, rows))
    intro = base.prompt(original[0]).split("\n\n```cobol", 1)[0]
    for r, cs in additions(tokenizer, intro):
        rows[r["task_id"]] = r
        tests[r["task_id"]] = cs
    if len(rows) != 3500:
        raise ValueError("Unexpected training size")
    preflight(rows, tests, tokenizer)
    label(rows.values())
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.out.parent) as scratch:
        with ProcessPoolExecutor(
            args.workers, initializer=base.init_worker, initargs=(prefix, Path(scratch))
        ) as pool:
            failures = pool.map(
                base.validate_batch, ((rows[t], cs, None) for t, cs in tests.items())
            )
            for n, failure in enumerate(failures, 1):
                if failure:
                    raise ValueError(str(failure)[:800])
                if n % 25 == 0:
                    print("Checked", n, flush=True)
        cases = {
            t: cs
            for t, (r, cs) in prior.items()
            if t in rows and t not in tests and r["messages"] == rows[t]["messages"]
        }
        reused = len(cases)
        cases.update(tests)
        expected = (prior.keys() - retired.keys()) | tests.keys()
        if cases.keys() != expected or not cases.keys() <= rows.keys():
            raise ValueError("Missing or orphaned fixtures")
        ledger = base.read(SOURCE / "registro.jsonl")
        for entry in ledger:
            task = entry["task_id"]
            if entry["state"] == "retired" and entry["representative"] in retired:
                entry["representative"] = retired[entry["representative"]]
            if entry["state"] != "retained":
                continue
            if task in retired:
                entry.update(
                    state="retired",
                    representative=retired[task],
                    reason="V3.3 consolidation",
                    new_runtime_cases=0,
                )
            elif task in tests:
                entry.update(
                    new_runtime_cases=len(tests[task]), revision="V3.3 merged cases"
                )
        for t, r in rows.items():
            if t.startswith("V33-"):
                ledger.append(
                    {
                        "task_id": t,
                        "family_id": r["family_id"],
                        "state": "retained",
                        "origin": "synthetic v3.3 catalog",
                        "new_runtime_cases": len(tests[t]),
                    }
                )
        counts = Counter(r["family_id"] for r in rows.values())
        summary = {
            "parent": SOURCE.name,
            "train_rows": len(rows),
            "families": len(counts),
            "retired_rows": len(retired),
            "new_rows": 108,
            "new_families": 27,
            "families_above_five": sum(n > 5 for n in counts.values()),
            "largest_family": max(counts.values()),
            "rows_by_logic_category": dict(
                Counter(r["logic_category"] for r in rows.values())
            ),
            "rows_by_domain": dict(Counter(r["domain"] for r in rows.values())),
            "new_rows_by_domain": dict(
                Counter(r["domain"] for t, r in rows.items() if t.startswith("V33-"))
            ),
            "checked_references": len(cases),
            "passed_cases": sum(map(len, cases.values())),
            "reused_references": reused,
            "retested_references": len(tests),
            "retested_cases": sum(map(len, tests.values())),
            "compiler": version,
            "tokenizer_sha256": base.TOKENIZER_SHA256,
            "input_tokens": sum(r["input_tokens"] for r in rows.values()),
            "assistant_targets": sum(r["assistant_targets"] for r in rows.values()),
            "inputs_sha256": {
                str(path.relative_to(base.ROOT)): base.sha(path)
                for path in [
                    SOURCE / "SHA256SUMS",
                    base.DEV / "SHA256SUMS",
                    base.TEST / "SHA256SUMS",
                    Path(__file__).resolve(),
                    base.HERE / "genera_v3.py",
                    base.HERE / "specifiche_v33.py",
                    base.HERE / "specifiche_v3_estese.py",
                    base.HERE / "specifiche_v3.py",
                    INHERITED,
                ]
            },
        }
        staging = Path(scratch) / "export"
        staging.mkdir()
        base.write_rows(staging / "train.jsonl", rows.values())
        base.write_rows(staging / "registro.jsonl", ledger)
        base.write_rows(
            staging / "casi.jsonl",
            ({"task_id": t, "cases": cs} for t, cs in cases.items()),
        )
        (staging / "riepilogo.json").write_text(json.dumps(summary, indent=2) + "\n")
        (staging / "SHA256SUMS").write_text(
            "".join(f"{base.sha(f)}  {f.name}\n" for f in sorted(staging.iterdir()))
        )
        staging.rename(args.out)
    print("Validated", summary["retested_cases"], "cases on", len(tests), "references.")


if __name__ == "__main__":
    main()
