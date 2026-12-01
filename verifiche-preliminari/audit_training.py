"""Audit della v1. Dalla radice del progetto: python verifiche-preliminari/audit_training.py"""

from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import re
import subprocess
from statistics import median
import sys
import tempfile

from tokenizers import Tokenizer
from verifica_preliminare import DATA_SHA, fingerprint, sections

ROOT = Path(__file__).resolve().parents[1]
PREP = ROOT / "dati/preparazione"
sys.path.insert(0, str(PREP))
from inventaria import TOKENIZER, TOKENIZER_SHA, load_specs  # noqa: E402
from raggruppa_famiglie import DATASET, load_jsonl  # noqa: E402


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def inspect_split(name, rows, originals, tokenizer):
    markers = {
        tokenizer.token_to_id(f"<|{tag}|>")
        for tag in ("bos", "user_start", "user_end", "assistant_start", "assistant_end")
    }
    assert None not in markers and len(markers) == 5
    families, domains, domain_targets, bodies = (
        Counter(),
        Counter(),
        Counter(),
        Counter(),
    )
    flags, sets = defaultdict(list), defaultdict(set)
    lengths, targets = [], []
    repeated_specs = Counter()
    for row in rows:
        pid, fam, dom = row["task_id"], row["family_id"], row["domain"]
        src = originals[pid]
        user, assistant = row["messages"]
        p, a = user["content"], assistant["content"]
        assert row["split"] == name and src["domain"] == dom
        assert user == src["messages"][0] and user["role"] == "user"
        assert assistant["role"] == "assistant" and a == src["completion"]
        assert "PROCEDURE DIVISION USING LINKED-ITEMS." in a and "GOBACK" in a
        assert a.strip().endswith(f"END PROGRAM {pid}.") and "```" not in a
        pt, at = [tokenizer.encode(t, add_special_tokens=False).ids for t in (p, a)]
        assert pt and at and not markers.intersection(pt + at)
        lengths.append(len(pt) + len(at) + 4)
        targets.append(len(at) + 1)
        assert (
            lengths[-1] == row["input_tokens"]
            and targets[-1] == row["assistant_targets"]
        )
        assert lengths[-1] + 1 <= 2048
        families[fam] += 1
        domains[dom] += 1
        domain_targets[dom] += targets[-1]
        body = fingerprint(src)
        bodies[body] += 1
        for key, value in (("id", pid), ("family", fam), ("body", body), ("prompt", p)):
            sets[key].add(value)
        comments = [line[8:] for line in p.splitlines() if line.startswith("      * ")]
        desc = comments[
            : comments.index(
                "Complete the WORKING-STORAGE SECTION and the PROCEDURE DIVISION"
            )
        ]
        description = []
        for line in desc:
            if line.startswith(">>>"):
                break
            description.append(line)
        layout = p.split("       01 LINKED-ITEMS.\n")[1].split("\n\n")[0]
        repeated_specs[(layout, " ".join(description).strip(), body)] += 1
        signals = {
            "description_one_character_per_line": len(desc) > 3
            and all(len(v) <= 1 for v in desc),
            "example_missing_inputs": any("(...)" in v and ">>>" in v for v in desc),
            "rank_count_plus_one": "Rank each record: count how many have greater value."
            in desc
            and "MOVE 1 TO WS-RANK" in a,
            "histogram_unspecified_bins": dom == "stats/histogram"
            and desc[0].startswith("Histogram (4 buckets)"),
            "variance_integer_mean": dom == "stats/variance"
            and "WS-MEAN      PIC S9(18)." in a,
            "topk_sentinel": "MOVE -999999 TO WS-MAX-VAL" in a
            or "MOVE 999999 TO WS-MIN-VAL" in a,
        }
        for label, hit in signals.items():
            if hit:
                flags[label].append(pid)
    assert len(sets["id"]) == len(rows)
    ordered = sorted(lengths)
    return {
        "rows": len(rows),
        "families": len(families),
        "distinct_normalized_bodies": len(bodies),
        "largest_family": families.most_common(1),
        "domains": dict(domains),
        "domain_targets": dict(domain_targets),
        "input_positions": sum(lengths),
        "assistant_targets": sum(targets),
        "input_min": ordered[0],
        "input_median": median(ordered),
        "input_p95_nearest_rank": ordered[(95 * len(rows) + 99) // 100 - 1],
        "input_max": ordered[-1],
        "distinct_prompt_preambles": len(
            {p.split("```cobol")[0] for p in sets["prompt"]}
        ),
        "same_layout_description_body_groups": sum(
            n > 1 for n in repeated_specs.values()
        ),
        "extra_rows_same_layout_description_body": sum(
            n - 1 for n in repeated_specs.values()
        ),
        "flags": dict(flags),
    }, sets


def execute(src, spec, inputs, expected):
    # Un nuovo processo per caso. Il caller osserva l'intera tabella o la stringa fixed.
    layout = src["full_program"].split("       01 LINKED-ITEMS.\n")[1].split("\n\n")[0]
    caller = [
        "       identification division.",
        "       program-id. auditcaller.",
        "       data division.",
        "       working-storage section.",
        "       01 idx pic 9(4).",
        "       01 LINKED-ITEMS.",
        layout,
        "       procedure division.",
        "           initialize LINKED-ITEMS",
    ]
    for field, value in inputs.items():
        for i, v in enumerate(value if isinstance(value, list) else [value], 1):
            dest = f"{field}({i})" if isinstance(value, list) else field
            literal = '"' + v.replace('"', '""') + '"' if isinstance(v, str) else str(v)
            caller.append(f"           move {literal} to {dest}")
    caller.append(f'           call "{src["task_id"]}" using LINKED-ITEMS')
    decl = spec["result"]["decl"].upper()
    occ = re.search(r"OCCURS (\d+) TIMES", decl)
    if occ:
        caller.extend(
            [
                "           perform varying idx from 1 by 1",
                f"             until idx > {occ[1]}",
                "               display RESULT(idx)",
                "           end-perform",
            ]
        )
    else:
        caller.append("           display RESULT")
    caller.append("           stop run.")
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)
        (path / "caller.cob").write_text("\n".join(caller) + "\n")
        (path / "sub.cob").write_text(sections(src["full_program"]))
        for step, cmd, timeout in [
            (
                "compile",
                [
                    "cobc",
                    "-fixed",
                    "-w",
                    "-debug",
                    "-x",
                    "-o",
                    "run",
                    "caller.cob",
                    "sub.cob",
                ],
                30,
            ),
            ("run", ["./run"], 5),
        ]:
            try:
                result = subprocess.run(
                    cmd, cwd=path, capture_output=True, text=True, timeout=timeout
                )
            except subprocess.TimeoutExpired:
                return {"state": step + "_timeout"}
            if result.returncode:
                return {
                    "state": step + "_error",
                    "message": result.stderr.strip()[:500],
                }
    lines = result.stdout.splitlines()
    if occ:
        want = expected + [0] * (int(occ[1]) - len(expected))
        got = [int(x) for x in lines]
        ok = got == want
    elif "PIC X" in decl:
        want = str(expected).rstrip(" ")
        got = lines[0].rstrip(" ") if len(lines) == 1 else lines
        ok = got == want
    else:
        want = str(expected)
        got = lines[0].strip() if len(lines) == 1 else ""
        delta = abs(Decimal(got) - Decimal(want))
        ok = delta < Decimal("0.001") if "COMP-2" in decl else delta == 0
    return (
        {"state": "pass"}
        if ok
        else {"state": "mismatch", "expected": want, "observed": got}
    )


def main():
    assert sha(DATASET) == DATA_SHA and sha(TOKENIZER) == TOKENIZER_SHA
    source_rows = load_jsonl(DATASET)
    originals = {r["task_id"]: r for r in source_rows}
    tokenizer = Tokenizer.from_file(str(TOKENIZER))
    export = PREP / "split-provvisorio"
    report = {
        "corpus_sha256": DATA_SHA,
        "tokenizer_sha256": TOKENIZER_SHA,
        "compiler": subprocess.check_output(["cobc", "-V"], text=True).splitlines()[0],
    }
    sets = {}
    groups = defaultdict(list)
    for name in ("train", "dev"):
        path = export / (name + ".jsonl")
        rows = load_jsonl(path)
        report[name], sets[name] = inspect_split(name, rows, originals, tokenizer)
        report[name]["sha256"] = sha(path)
        if name == "train":
            for row in rows:
                groups[row["family_id"]].append(row["task_id"])
    report["overlap"] = {k: len(v & sets["dev"][k]) for k, v in sets["train"].items()}
    assert not any(report["overlap"].values())
    assert sets["train"]["id"] | sets["dev"]["id"] == originals.keys()
    specs, prompt, skeleton, _ = load_specs()

    def spec_for(pid):
        src = originals[pid]
        return next(
            s
            for _, s, _ in specs[pid]
            if s["completion"] == src["completion"]
            and prompt(skeleton(s)) == src["messages"][0]["content"]
        )

    def run_fixture(item):
        fam, pid = item
        s = spec_for(pid)
        result = execute(originals[pid], s, s["test"]["inputs"], s["test"]["expect"])
        return {"family_id": fam, "task_id": pid, **result}

    fixtures = [
        (fam, pid) for fam, ids in sorted(groups.items()) for pid in sorted(ids)
    ]
    with ThreadPoolExecutor(max_workers=6) as pool:
        report["source_fixtures"] = list(pool.map(run_fixture, fixtures))
    probes = [
        (
            "literal_count_with_ties",
            "REC2-RANK--015",
            {"L-VALUES": [5, 5, 1, 7, 0], "L-KEYS": [1, 2, 3, 4, 5], "L-COUNT": 5},
            [1, 1, 3, 0, 4],
        ),
        (
            "top_key_negative_values",
            "REC-TOPK-L-005",
            {
                "L-KEYS": [11, 12, 13, 14, 15],
                "L-VALUES": [-1000001, -1000002, -1000003, -1000004, -1000005],
                "L-COUNT": 5,
            },
            [11],
        ),
        (
            "variance_fractional_mean",
            "STAT-VAR000",
            {"L-VALUES": [0, 1, 0, 1, 0, 1], "L-COUNT": 6},
            25,
        ),
        (
            "leading_space_in_prompt_example",
            "CENTER",
            {"L-TEXT": "hi", "L-WIDTH": 5},
            "  hi",
        ),
    ]
    report["directed_probes"] = {
        label: {
            "task_id": pid,
            "inputs": inputs,
            **execute(originals[pid], spec_for(pid), inputs, want),
        }
        for label, pid, inputs, want in probes
    }
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
