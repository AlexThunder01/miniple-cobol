"""Rigenera e verifica gli split MiniPLE a partire dalla versione v1."""

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import re
from statistics import pvariance
import subprocess
import sys
from tempfile import TemporaryDirectory

from tokenizers import Tokenizer

from assegna_split import check_disjoint, measure
from inventaria import TOKENIZER, TOKENIZER_SHA, load_specs
from raggruppa_famiglie import (
    DATASET,
    code_profile,
    load_jsonl,
    specification,
    write_jsonl,
)
from confronta_test_finale import compare, grams, normalized_entry, words

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "verifiche-preliminari"))
from audit_training import execute, sha  # noqa: E402
from verifica_preliminare import DATA_SHA, fingerprint  # noqa: E402

V1 = Path(__file__).with_name("split-provvisorio")
FROZEN = ROOT / "dati/test-finale/v1"
CLOSING = "           GOBACK."
SIGNATURE = "       PROCEDURE DIVISION USING LINKED-ITEMS."


def replace_body(spec, body, declarations):
    pid = spec["program_id"]
    spec["completion"] = "\n".join(
        [
            *declarations,
            "",
            SIGNATURE,
            body.strip("\n"),
            CLOSING,
            "",
            f"       END PROGRAM {pid}.",
            "",
        ]
    )


def variance(spec):
    spec["docstring"] = [
        "Compute the population variance of the first L-COUNT values.",
        "Multiply it by 100 and truncate the result to an integer.",
        "For L-COUNT = 0 return zero. L-COUNT is at most 10.",
        "Input values range from -99999999 to 99999999.",
    ]
    replace_body(
        spec,
        """
           MOVE 0 TO RESULT
           IF L-COUNT > 0
               MOVE 0 TO WS-SUM WS-SUM-SQ
               PERFORM VARYING WS-I FROM 1 BY 1
                   UNTIL WS-I > L-COUNT
                   ADD L-VALUES(WS-I) TO WS-SUM
                   COMPUTE WS-SUM-SQ = WS-SUM-SQ +
                       L-VALUES(WS-I) * L-VALUES(WS-I)
               END-PERFORM
               COMPUTE WS-NUM = L-COUNT * WS-SUM-SQ - WS-SUM ** 2
               COMPUTE RESULT = WS-NUM * 100 / (L-COUNT ** 2)
           END-IF
""",
        [
            "       01 WS-I PIC 9(4).",
            "       01 WS-SUM PIC S9(18).",
            "       01 WS-SUM-SQ PIC S9(22).",
            "       01 WS-NUM PIC S9(22).",
        ],
    )
    inputs = spec["test"]["inputs"]
    spec["test"]["expect"] = int(
        100 * pvariance(inputs["L-VALUES"][: inputs["L-COUNT"]])
    )


def top_k(spec, limit, order):
    direction = "highest" if order == "top" else "lowest"
    sign = ">" if order == "top" else "<"
    spec["docstring"] = [
        f"Return the keys of up to {limit} records with the {direction} values.",
        "Read the first L-COUNT records (0 to 20). Preserve input order",
        "for ties. Return keys in selection order and zero-fill the rest.",
    ]
    replace_body(
        spec,
        f"""
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 100
               MOVE 0 TO RESULT(WS-I)
           END-PERFORM
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               MOVE 0 TO WS-FOUND(WS-I)
           END-PERFORM
           PERFORM VARYING WS-POS FROM 1 BY 1
               UNTIL WS-POS > {limit} OR WS-POS > L-COUNT
               MOVE 0 TO WS-BEST
               PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
                   IF WS-FOUND(WS-I) = 0
                       IF WS-BEST = 0 OR L-VALUES(WS-I) {sign} WS-VALUE
                           MOVE WS-I TO WS-BEST
                           MOVE L-VALUES(WS-I) TO WS-VALUE
                       END-IF
                   END-IF
               END-PERFORM
               MOVE L-KEYS(WS-BEST) TO RESULT(WS-POS)
               MOVE 1 TO WS-FOUND(WS-BEST)
           END-PERFORM
""",
        [
            "       01 WS-I PIC 9(4).",
            "       01 WS-POS PIC 9(4).",
            "       01 WS-BEST PIC 9(4).",
            "       01 WS-VALUE PIC S9(9).",
            "       01 WS-FOUND OCCURS 20 TIMES PIC 9.",
        ],
    )


def correct_strings(spec):
    pid = spec["program_id"]
    if pid in {"CENTER", "V-CENTER"}:
        spec["docstring"][0] = (
            "Center the input text up to width 50. Trim trailing input spaces. "
            "If the padding is odd, put the extra space on the left. "
            "Keep the text intact if the width is shorter than the text."
        )
        code, count = re.subn(
            r"           COMPUTE WS-TOTAL-PAD = L-WIDTH - (WS-[\w-]+)\n"
            r"           COMPUTE WS-LEFT-PAD = WS-TOTAL-PAD / 2",
            r"           COMPUTE WS-TOTAL-PAD = FUNCTION MAX(0,\n"
            r"               FUNCTION MIN(L-WIDTH, 50) - \1)\n"
            r"           COMPUTE WS-LEFT-PAD = (WS-TOTAL-PAD + 1) / 2",
            spec["completion"],
        )
        assert count == 1, pid
        spec["completion"] = code
    elif pid in {"INDENT-STR", "V-INDENT-STR"}:
        spec["test"]["expect"] = "  hello"
        spec["docstring"][0] = (
            "Prepend the requested number of spaces to the string and "
            "keep the first 50 characters."
        )
        code = spec["completion"]
        code, count = re.subn(
            r"(UNTIL (WS-[\w-]+) > L-SPACES)\n",
            r"\1 OR \2 > 50\n",
            code,
        )
        assert count == 1, pid
        code, count = re.subn(
            r"(UNTIL WS-[\w-]+ > WS-[\w-]+)\n(?=               MOVE L-)",
            r"\1\n               OR "
            + re.search(r"TO RESULT\((WS-[\w-]+):1\)", code)[1]
            + r" > 50\n",
            code,
        )
        assert count == 1, pid
        spec["completion"] = code
    else:
        replace_body(
            spec,
            """
           MOVE SPACES TO RESULT
           MOVE 50 TO WS-LEN
           PERFORM UNTIL WS-LEN = 0
               IF L-TEXT(WS-LEN:1) NOT = SPACE
                   EXIT PERFORM
               END-IF
               SUBTRACT 1 FROM WS-LEN
           END-PERFORM
           IF WS-LEN > 0
               MOVE FUNCTION REVERSE(L-TEXT(1:WS-LEN)) TO RESULT
           END-IF
""",
            ["       01 WS-LEN PIC 9(4)."],
        )


def correct(raw):
    spec = deepcopy(raw)
    changes = []
    pid, domain = spec["program_id"], spec["domain"]
    doc = spec["docstring"]
    if isinstance(doc, str):
        spec["docstring"] = doc = [doc]
        changes.append("descrizione_ricomposta")
    if any(line.startswith(">>>") and "(...)" in line for line in doc):
        example_start = next(
            index for index, line in enumerate(doc) if line.startswith(">>>")
        )
        assert all(not line.startswith(">>>") for line in doc[example_start + 1 :]), pid
        del doc[example_start:]
        changes.append("esempio_senza_argomenti_omesso")
    if domain == "stats/variance":
        variance(spec)
        changes.append("varianza_popolazione_esatta")
    elif domain == "stats/histogram":
        doc[0] = "Count the first L-COUNT values in four histogram bins."
        doc[1:1] = [
            "The bins are values below 10, 10 through 19, 20 through 29,",
            "and 30 or more. Negative values go in the first bin.",
            "Put the counts in RESULT(1) through RESULT(4).",
        ]
        changes.append("soglie_istogramma")
    elif pid.startswith("REC2-RANK--"):
        spec["docstring"] = [
            "For each of the first L-COUNT records, return 1 plus the number",
            "of records with strictly greater value. Ties share the same",
            "rank. Keep input order and zero-fill unused result entries.",
        ]
        changes.append("rango_a_partire_da_uno")
    elif re.search(r"MOVE -?999999 TO WS-(?:MAX|MIN)-VAL", spec["completion"]):
        match = re.fullmatch(r"top_(bottom_)?(\d+)", spec["entry_point"])
        assert match, pid
        top_k(spec, int(match[2]), "bottom" if match[1] else "top")
        changes.append("top_k_senza_sentinella")
    elif pid in {"CENTER", "V-CENTER", "INDENT-STR", "V-INDENT-STR", "ID-REV-STR-ALT1"}:
        correct_strings(spec)
        changes.append("spazi_significativi")
    return spec, changes


def edge_cases(spec, changes):
    pid = spec["program_id"]
    if "varianza_popolazione_esatta" in changes:
        for values in (
            [0, 1] * 3,
            [-99999999, 99999999] * 5,
            [-4] * 3,
            [],
            [-8, -9, -5],
        ):
            expected = int(100 * pvariance(values)) if values else 0
            yield {"L-VALUES": values, "L-COUNT": len(values)}, expected
    if "soglie_istogramma" in changes:
        values = [-9, 0, 9, 10, 19, 20, 29, 30, 99]
        yield {"L-VALUES": values, "L-COUNT": len(values)}, [3, 2, 2, 2]
    if "rango_a_partire_da_uno" in changes:
        values = [5, 5, 1, 7, 0]
        yield (
            {"L-VALUES": values, "L-KEYS": [1, 2, 3, 4, 5], "L-COUNT": 5},
            [1 + sum(other > value for other in values) for value in values],
        )
    if "top_k_senza_sentinella" in changes:
        bottom = "bottom" in spec["entry_point"]
        limit = int(spec["entry_point"].rsplit("_", 1)[1])
        keys = [11, 12, 13, 14, 15]
        for values in (
            [-1000001, -1000001, -1000002, -999999999, -1000005],
            [1000001, 1000001, 1000002, 999999999, 1000005],
            [],
        ):
            ordered = sorted(
                zip(keys, values), key=lambda pair: pair[1], reverse=not bottom
            )
            yield (
                {
                    "L-KEYS": keys[: len(values)],
                    "L-VALUES": values,
                    "L-COUNT": len(values),
                },
                [key for key, _ in ordered[:limit]],
            )
    if pid in {"CENTER", "V-CENTER"}:
        field = spec["params"][0]["name"]
        for width, expected in (
            (1, "hi"),
            (4, " hi"),
            (5, "  hi"),
            (100, " " * 24 + "hi"),
        ):
            yield {field: "hi", "L-WIDTH": width}, expected
    if pid in {"INDENT-STR", "V-INDENT-STR"}:
        field, amount = (param["name"] for param in spec["params"])
        yield {field: "hello", amount: 48}, " " * 48 + "he"
    if pid == "ID-REV-STR-ALT1":
        yield {"L-TEXT": " abc"}, "cba"
        yield {"L-TEXT": "   "}, ""


def prepare(rows, by_id, specs, prompt, skeleton, assemble, tokenizer):
    markers = {
        tokenizer.token_to_id(f"<|{tag}|>")
        for tag in ("bos", "user_start", "user_end", "assistant_start", "assistant_end")
    }
    assert None not in markers and len(markers) == 5
    for row in rows:
        pid = row["task_id"]
        raw = by_id[pid]
        source_spec = next(
            spec
            for _, spec, _ in specs[pid]
            if spec["completion"] == raw["completion"]
            and prompt(skeleton(spec)) == raw["messages"][0]["content"]
        )
        spec, changes = correct(source_spec)
        reference = skeleton(spec)
        answer = spec["completion"]
        question = prompt(reference).replace(
            "\n\n```cobol", " Return only the missing COBOL lines.\n\n```cobol", 1
        )
        assert row["messages"] == [
            raw["messages"][0],
            {"role": "assistant", "content": raw["completion"]},
        ]
        assert "(...)" not in question or ">>>" not in question, pid
        assert (
            answer.splitlines().count(SIGNATURE) == 1 and CLOSING in answer.splitlines()
        )
        assert answer.rstrip().endswith(f"END PROGRAM {pid}.") and "```" not in answer
        assert not any(line[72:].strip() for line in answer.splitlines()), pid
        user_ids, assistant_ids = [
            tokenizer.encode(content, add_special_tokens=False).ids
            for content in (question, answer)
        ]
        assert (
            user_ids
            and assistant_ids
            and not markers.intersection(user_ids + assistant_ids)
        )
        input_count = len(user_ids) + len(assistant_ids) + 4
        assert input_count + 1 <= 2048, pid
        row = {
            **row,
            "messages": [
                {"role": "user", "content": question},
                {"role": "assistant", "content": answer},
            ],
            "input_tokens": input_count,
            "assistant_targets": len(assistant_ids) + 1,
        }
        record = {
            "row": row,
            "spec": spec,
            "changes": ["istruzione_solo_suffisso", *changes],
            "full_program": assemble(reference, answer),
            "task_id": pid,
            "completion": answer,
        }
        record["body_sha256"] = fingerprint(record)
        record["prompt_sha256"] = hashlib.sha256(
            " ".join(question.split()).casefold().encode("utf-8")
        ).hexdigest()
        yield record


def select_records(records):
    groups = {}
    manifest = {}
    for record in records:
        row, spec = record["row"], record["spec"]
        context = [(param["name"], param["decl"]) for param in spec["params"]]
        context.append((spec["result"]["name"], spec["result"]["decl"]))
        description = " ".join(
            specification(row["messages"][0]["content"]).split()
        ).casefold()
        key = (
            row["split"],
            row["family_id"],
            row["domain"],
            tuple(context),
            description,
            record["body_sha256"],
        )
        groups.setdefault(key, []).append(record)

    selected = []
    for group in groups.values():

        def rank(record):
            doc = record["spec"]["docstring"]
            has_example = any(line.startswith(">>>") for line in doc)
            return not has_example, record["row"]["input_tokens"], record["task_id"]

        rep = min(group, key=rank)
        selected.append(rep)
        for record in group:
            row = record["row"]
            pid = row["task_id"]
            manifest[pid] = {
                "task_id": pid,
                "family_id": row["family_id"],
                "split": row["split"],
                "changes": record["changes"],
                "representative": rep["task_id"],
                "retained": pid == rep["task_id"],
                "prompt_sha256_normalized": record["prompt_sha256"],
                "completion_sha256_normalized": record["body_sha256"],
            }
    return sorted(selected, key=lambda record: record["task_id"]), manifest


def validate(record):
    spec = record["spec"]
    fixture = spec["test"]
    cases = [
        (fixture["inputs"], fixture["expect"]),
        *edge_cases(spec, record["changes"]),
    ]
    for index, (inputs, expected) in enumerate(cases):
        result = execute(record, spec, inputs, expected)
        if result["state"] != "pass":
            raise ValueError(f"{record['task_id']} caso {index}: {result}")
    return len(cases) - 1


def compare_final(records, final_path):
    profiles = []
    for record in records:
        row, spec = record["row"], record["spec"]
        prompt = row["messages"][0]["content"]
        desc = words(specification(prompt) or prompt)
        code = code_profile(record)
        profiles.append(
            {
                "task_id": row["task_id"],
                "family_id": row["family_id"],
                "entry": normalized_entry(spec["entry_point"]),
                "prompt": " ".join(prompt.split()).casefold(),
                "body_hash": record["body_sha256"],
                "description": desc,
                "profile": code,
                "code_grams": grams(code, 5) if len(code) >= 16 else set(),
                "text_grams": grams(desc, 3) if len(desc) >= 8 else set(),
            }
        )
    return [
        {"task_id": test["task_id"], "matches": compare(test, profiles)}
        for test in load_jsonl(final_path)
    ]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=6)
    args = parser.parse_args()
    output = args.out_dir.resolve()
    if output.exists():
        parser.error("Indicare una nuova cartella di uscita")

    frozen = json.loads((FROZEN / "manifest-v1.json").read_text())
    for name, digest in frozen["digests_sha256"].items():
        if sha(ROOT / name) != digest:
            raise ValueError(f"Impronta v1 inattesa per {name}")
    assert sha(DATASET) == DATA_SHA and sha(TOKENIZER) == TOKENIZER_SHA
    source_rows = load_jsonl(DATASET)
    by_id = {row["task_id"]: row for row in source_rows}
    rows_v1 = load_jsonl(V1 / "train.jsonl") + load_jsonl(V1 / "dev.jsonl")
    assert len(rows_v1) == len(by_id) == len(source_rows)
    assert {row["task_id"] for row in rows_v1} == by_id.keys()
    prepared = list(
        prepare(rows_v1, by_id, *load_specs(), Tokenizer.from_file(str(TOKENIZER)))
    )
    selected, decisions = select_records(prepared)

    for scope in (prepared, selected):
        check_disjoint(
            [
                {
                    **record["row"],
                    "normalized_completion_sha256": record["body_sha256"],
                    "prompt_sha256": record["prompt_sha256"],
                }
                for record in scope
            ]
        )
    assert {r["row"]["family_id"] for r in prepared} == {
        r["row"]["family_id"] for r in selected
    }
    final_path = FROZEN / "riferimenti.jsonl"
    comparison = compare_final(selected, final_path)
    if found := [result for result in comparison if result["matches"]]:
        raise ValueError(f"Sovrapposizioni nel test finale da rivedere: {found}")

    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        for record, extra in zip(prepared, pool.map(validate, prepared), strict=True):
            decisions[record["task_id"]]["source_fixture_passed"] = True
            decisions[record["task_id"]]["extra_cases_passed"] = extra

    summary = {
        "version": "v2",
        "source_sha256": DATA_SHA,
        "tokenizer_sha256": TOKENIZER_SHA,
        "v1_manifest_sha256": sha(FROZEN / "manifest-v1.json"),
        "final_references_sha256": sha(final_path),
        "compiler": subprocess.check_output(["cobc", "-V"], text=True).splitlines()[0],
        "validated_source_fixtures": len(prepared),
        "extra_cases_passed": sum(
            row["extra_cases_passed"] for row in decisions.values()
        ),
        "comparison_with_final_test": comparison,
        "overlap_between_splits": {
            "family": 0,
            "normalized_body": 0,
            "normalized_prompt": 0,
        },
        "splits": {},
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as tmp:
        stage = Path(tmp) / "export"
        stage.mkdir()
        for split in ("train", "dev"):
            records = [
                record["row"] for record in selected if record["row"]["split"] == split
            ]
            original_rows = [r for r in decisions.values() if r["split"] == split]
            path = stage / f"{split}.jsonl"
            write_jsonl(path, records)
            summary["splits"][split] = {
                **measure(records),
                "families": len({row["family_id"] for row in records}),
                "distinct_normalized_bodies": len(
                    {r["body_sha256"] for r in selected if r["row"]["split"] == split}
                ),
                "max_serialized_tokens": 1
                + max(row["input_tokens"] for row in records),
                "examples_by_domain": dict(
                    sorted(Counter(row["domain"] for row in records).items())
                ),
                "targets_by_domain": {
                    domain: sum(
                        row["assistant_targets"]
                        for row in records
                        if row["domain"] == domain
                    )
                    for domain in sorted({row["domain"] for row in records})
                },
                "removed_repetitions": len(original_rows) - len(records),
                "changes_before_selection": dict(
                    Counter(
                        change for row in original_rows for change in row["changes"]
                    )
                ),
                "sha256": sha(path),
            }
        write_jsonl(
            stage / "registro.jsonl", (decisions[pid] for pid in sorted(decisions))
        )
        summary["decision_log_sha256"] = sha(stage / "registro.jsonl")
        (stage / "riepilogo.json").write_text(
            json.dumps(summary, indent=2, ensure_ascii=False) + "\n"
        )
        (stage / "SHA256SUMS").write_text(
            "".join(f"{sha(path)}  {path.name}\n" for path in sorted(stage.iterdir()))
        )
        stage.rename(output)
    print(json.dumps(summary["splits"], indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
