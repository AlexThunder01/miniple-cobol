"""Generate, validate and export the V3 training corpus on CPU."""

import argparse
import hashlib
import json
import re
import subprocess
import sys
import tempfile
import textwrap
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from itertools import chain
from pathlib import Path
from types import SimpleNamespace

from specifiche_v3 import catalog
from specifiche_v3_estese import expanded_catalog
from tokenizers import Tokenizer

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(HERE.parent / "qwen-cobol")]
import valuta_cobol as scorer
from builders import custom
from coboleval_format import build_skeleton
from confronta_test_finale import grams, jaccard, words
from raggruppa_famiglie import code_profile, specification
from verifica_progetto import DATA, DEV, TEST, UPSTREAM, checksums, verify_files

TOKENIZER_SHA256 = "78025606dd6a505cd74f4b187866bf5540ee83239131aa2f1ddefdfd2e104272"
BINARY_REVIEW = {"HA-BSEARCH-01", "HA-BSEARCH-02"}


def read(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def write_rows(path, rows):
    with path.open("w", encoding="utf-8", newline="\n") as out:
        for row in rows:
            out.write(json.dumps(row, ensure_ascii=False) + "\n")


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def completion(row):
    return row["messages"][1]["content"]


def prompt(row):
    return row["messages"][0]["content"]


def prompt_key(text):
    return " ".join(text.split()).casefold()


def body_key(code):
    # Preserve literals while normalizing indentation and the program identifier.
    code = "\n".join(
        line[7:72] for line in code.splitlines() if line[6:7] not in ("*", "/")
    )
    code = re.sub(r"(?im)^\s*END PROGRAM [\w-]+\.\s*$", "", code)
    return tuple(re.findall(r""""(?:""|[^"])*"|'(?:''|[^'])*'|[^\s]+""", code))


def layout_key(question):
    return prompt_key(question.split("01 LINKED-ITEMS.\n", 1)[1].split("\n\n", 1)[0])


def count_tokens(row, tokenizer):
    user, assistant = (
        tokenizer.encode(message["content"], add_special_tokens=False).ids
        for message in row["messages"]
    )
    markers = {
        tokenizer.token_to_id(f"<|{name}|>")
        for name in (
            "bos",
            "user_start",
            "user_end",
            "assistant_start",
            "assistant_end",
        )
    }
    if (
        None in markers
        or not user
        or not assistant
        or markers.intersection(user + assistant)
    ):
        raise ValueError(f"Invalid chat messages for {row['task_id']}")
    if len(user) + len(assistant) + 5 > 2048:
        raise ValueError(f"Context too long for {row['task_id']}")
    return len(user) + len(assistant) + 4, len(assistant) + 1


def fixtures(task, pairs):
    return [
        {"case_id": f"{task}-{i:02}", "inputs": inputs, "expected": expected}
        for i, (inputs, expected) in enumerate(pairs, 1)
    ]


def candidate_rows(tokenizer, intro, exercises=None):
    for number, exercise in enumerate(catalog() if exercises is None else exercises, 1):
        task = f"V3-{number:04}"
        lines = []
        for source in exercise.code:
            for part in source.splitlines():
                lines.extend(
                    textwrap.wrap(
                        part.strip(),
                        width=61,
                        initial_indent=" " * min(len(part) - len(part.lstrip()), 12),
                        subsequent_indent=" "
                        * min(len(part) - len(part.lstrip()) + 4, 16),
                        break_long_words=False,
                        break_on_hyphens=False,
                    )
                )
        body = "\n".join("           " + line for line in lines)
        spec = custom(
            task,
            task,
            exercise.domain,
            exercise.fields,
            exercise.result,
            [exercise.rule],
            body,
            {},
            ws=["       " + line for line in exercise.storage],
        )
        question = intro + "\n\n```cobol\n" + build_skeleton(spec) + "\n```"
        row = dict(
            task_id=task,
            family_id=f"F-V3-{exercise.family.upper()}",
            domain=exercise.domain,
            split="train",
            messages=[
                {"role": "user", "content": question},
                {"role": "assistant", "content": spec["completion"]},
            ],
        )
        row["input_tokens"], row["assistant_targets"] = count_tokens(row, tokenizer)
        if any(len(line) > 72 for line in completion(row).splitlines()):
            raise ValueError(f"Invalid completion width for {task}")
        yield row, fixtures(task, exercise.cases)


def existing_rows(rows, tokenizer, ledger):
    sizes = Counter(row["family_id"] for row in rows)
    signatures = {}
    for entry in rows:
        task = entry["task_id"]
        family = entry["family_id"]
        origin = {"task_id": task, "family_id": family, "origin": "training v2"}
        if task in BINARY_REVIEW:
            # One representative covers found and absent values. The retired
            # variant described only the absent case and used the same body.
            if task == "HA-BSEARCH-02":
                ledger.append(
                    {
                        **origin,
                        "state": "retired",
                        "representative": "HA-BSEARCH-01",
                        "reason": "duplicate reference and incomplete search specification",
                    }
                )
                continue
            row = json.loads(json.dumps(entry))
            row["messages"][0]["content"] = re.sub(
                r"(?m)^      \* Binary search:[^\n]*\n      \* index or 0\.",
                "      * Search the first L-COUNT entries in L-VALUES (0 to 20).\n"
                "      * They are sorted in ascending order and distinct. Return\n"
                "      * the 1-based position of L-TARGET, or 0 if absent.",
                prompt(entry),
                count=1,
            )
            row["messages"][1]["content"] = completion(entry).replace(
                "MOVE WS-HI TO WS-LO\n                   SUBTRACT 1 FROM WS-LO",
                "EXIT PERFORM",
            )
            if prompt(row) == prompt(entry) or completion(row) == completion(entry):
                raise ValueError("Binary search input differs from audited V2")
            row["input_tokens"], row["assistant_targets"] = count_tokens(row, tokenizer)
            inputs = [
                ([10, 20, 30, 40, 50], i) for i in [30, 25, 40, 10, 50, 5, 55]
            ] + [([9], 9), ([9], 8), ([], 0)]
            checked = fixtures(
                task,
                [
                    (
                        {"L-VALUES": a, "L-COUNT": len(a), "L-TARGET": v},
                        a.index(v) + 1 if v in a else 0,
                    )
                    for a, v in inputs
                ],
            )
            yield (
                row,
                checked,
                {**origin, "reason": "prevent repeated successful search iteration"},
            )
            continue
        signature = (family, layout_key(prompt(entry)), body_key(completion(entry)))
        if sizes[family] >= 25 and signature in signatures:
            ledger.append(
                {
                    **origin,
                    "state": "retired",
                    "representative": signatures[signature],
                    "reason": "same family, linkage declarations and normalized completion",
                }
            )
            continue
        signatures[signature] = task
        yield entry, None, origin


def init_worker(prefix, scratch):
    tempfile.tempdir = str(scratch)
    if prefix is None:
        return

    def with_compiler(args, **options):
        # The local compiler lives outside the scorer's standard /usr mount.
        args[args.index("/usr/bin:/bin")] = f"{prefix}/bin:/usr/bin:/bin"
        position = args.index("--dev")
        args[position:position] = [
            "--ro-bind",
            str(prefix),
            str(prefix),
            "--setenv",
            "LD_LIBRARY_PATH",
            f"{prefix}/lib",
        ]
        return subprocess.run(args, **options)

    scorer.subprocess = SimpleNamespace(
        run=with_compiler,
        TimeoutExpired=subprocess.TimeoutExpired,
        DEVNULL=subprocess.DEVNULL,
    )


def validate(item):
    row, cases, _ = item
    task = row["task_id"]
    score = scorer.score(task, prompt(row), cases, completion(row))
    if not score["passed"] or not all(score["checks"].values()):
        return score
    return None


def validate_batch(item):
    """Run each fixture in a fresh executable process inside one read-only sandbox."""
    row, cases, _ = item
    task, question, answer = row["task_id"], prompt(row), completion(row)
    checks = scorer.rubrica(answer, task)
    if not all(checks.values()):
        return {"task_id": task, "state": "format_error", "checks": checks}
    skeleton = question.split("```cobol\n", 1)[1].rsplit("\n```", 1)[0]
    layout = (
        "       01 LINKED-ITEMS.\n"
        + skeleton.split("       01 LINKED-ITEMS.\n", 1)[1].split("\n\n", 1)[0]
    )
    declaration = layout.upper().rsplit("05 RESULT ", 1)[1]
    occurs = re.search(r"OCCURS (\d+) TIMES", declaration)
    count = int(occurs[1]) if occurs else 0
    with tempfile.TemporaryDirectory() as directory:
        work = Path(directory)
        (work / "caller.cob").write_text(scorer.caller(task, layout, cases, count))
        (work / "sub.cob").write_text(scorer.assemble(skeleton, answer))
        status, message = scorer.sandbox(
            work,
            [
                "cobc",
                "-w",
                "-fixed",
                "-debug",
                "-x",
                "-o",
                "runner",
                "caller.cob",
                "sub.cob",
            ],
            30,
        )
        if status != "ok":
            return {
                "task_id": task,
                "state": "compile_" + status,
                "message": message[:800],
            }
        # A distinct process per fixture resets working storage. Apply the
        # individual timeout inside the sandbox and a total timeout outside.
        separator = "MINIPLE-V3-CASE-END"
        command = [
            "/bin/sh",
            "-ec",
            'for n do timeout 5s ./runner "$n"; printf "%s\n" MINIPLE-V3-CASE-END; done',
            "fixtures",
            *(str(i) for i in range(1, len(cases) + 1)),
        ]
        status, output = scorer.sandbox(work, command, len(cases) * 5)
    if status != "ok":
        return {"task_id": task, "state": "runtime_" + status, "message": output[:800]}
    outputs = output.split(separator + "\n")
    if len(outputs) != len(cases) + 1 or outputs[-1]:
        raise ValueError(f"Unexpected fixture framing for {task}")
    mismatches = [
        {"case": case, "actual": actual}
        for case, actual in zip(cases, outputs[:-1], strict=True)
        if not scorer.matches(actual, case["expected"], declaration, count)
    ]
    if mismatches:
        return {"task_id": task, "state": "mismatch", "mismatches": mismatches}
    return None


def verified_references(directory, version):
    verify_files(directory, checksums(directory / "SHA256SUMS"))
    summary = json.loads((directory / "riepilogo.json").read_text())
    if summary["compiler"] != version:
        raise ValueError(
            "The reused export was checked with a different compiler version"
        )
    prior = {row["task_id"]: row for row in read(directory / "train.jsonl")}
    case_records = read(directory / "casi.jsonl")
    if (
        len(case_records) != summary["checked_references"]
        or sum(len(item["cases"]) for item in case_records) != summary["passed_cases"]
    ):
        raise ValueError("The reused export reports inconsistent fixture totals")
    return {
        entry["task_id"]: (prior[entry["task_id"]], entry["cases"])
        for entry in case_records
    }


def select_by_family(batches, limit):
    families = defaultdict(list)
    for item in batches:
        families[item[0]["family_id"]].append(item)
    # Retain breadth by walking all families once per round.
    ordered = []
    for i in range(max(map(len, families.values()), default=0)):
        ordered.extend(family[i] for family in families.values() if i < len(family))
    return ordered[:limit], ordered[limit:]


def overlap_index():
    heldout = []
    for row in read(DEV / "dev.jsonl"):
        heldout.append((row["task_id"], row["family_id"], prompt(row), completion(row)))
    for row in read(TEST / "riferimenti.jsonl"):
        heldout.append(
            (row["task_id"], row["task_id"], row["prompt"], row["completion"])
        )
    return [
        (
            task,
            family,
            prompt_key(question),
            body_key(answer),
            grams(words(specification(question)), 3),
            grams(code_profile({"completion": answer}), 5),
        )
        for task, family, question, answer in heldout
    ]


def overlaps(row, index):
    task, family = row["task_id"], row["family_id"]
    question, answer = prompt_key(prompt(row)), body_key(completion(row))
    text_grams = grams(words(specification(prompt(row))), 3)
    code_grams = grams(code_profile({"completion": completion(row)}), 5)
    for held_id, held_family, held_q, held_a, held_text, held_code in index:
        if (
            task == held_id
            or family == held_family
            or question == held_q
            or answer == held_a
            or jaccard(text_grams, held_text) >= 0.80
            or jaccard(code_grams, held_code) >= 0.88
        ):
            yield held_id


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--compiler-prefix", type=Path)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument(
        "--expanded", action="store_true", help="Extend the first V3 export"
    )
    parser.add_argument(
        "--reuse-verified",
        type=Path,
        help="Reuse exact rows and cases from a checked export",
    )
    parser.add_argument(
        "--target-rows", type=int, help="Upper bound on the expanded export size"
    )
    parser.add_argument(
        "--batch-runtime",
        action="store_true",
        help="Run each reference's cases in one sandbox",
    )
    args = parser.parse_args()
    if args.out.exists():
        parser.error("Choose an unused output path")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    prefix = args.compiler_prefix.resolve() if args.compiler_prefix else None
    compiler = str(prefix / "bin/cobc") if prefix else "cobc"
    version = subprocess.check_output([compiler, "-V"], text=True).splitlines()[0]
    for folder in (DATA, DEV, TEST):
        verify_files(folder, checksums(folder / "SHA256SUMS"))
    tokenizer_path = UPSTREAM / "baselines/validation/tokenizer.json"
    if sha(tokenizer_path) != TOKENIZER_SHA256:
        raise ValueError("Unexpected MiniPLE tokenizer")
    tokenizer = Tokenizer.from_file(str(tokenizer_path))
    base = read(DATA / "train.jsonl")
    ledger = []
    retained = list(existing_rows(base, tokenizer, ledger))
    intro = prompt(base[0]).split("\n\n```cobol", 1)[0]
    index = overlap_index()
    signatures = {body_key(completion(row)) for row in base}
    accepted = []
    observed_behaviors = set()
    exercises = chain(catalog(), expanded_catalog()) if args.expanded else catalog()
    for row, cases in candidate_rows(tokenizer, intro, exercises):
        key = body_key(completion(row))
        origin = dict(
            task_id=row["task_id"],
            family_id=row["family_id"],
            origin="synthetic v3 catalog",
        )
        hits = list(overlaps(row, index))
        expected_values = {json.dumps(case["expected"]) for case in cases}
        behavior = (
            layout_key(prompt(row)),
            tuple(
                json.dumps([case["inputs"], case["expected"]], sort_keys=True)
                for case in cases
            ),
        )
        reason = None
        if hits:
            reason = "held-out similarity"
        elif key in signatures:
            reason = "duplicate body"
        elif len(expected_values) < 2:
            reason = "constant fixtures"
        elif behavior in observed_behaviors:
            reason = "indistinguishable on independent cases"
        if reason:
            ledger.append(
                {**origin, "state": "excluded", "reason": reason, "held_out": hits}
            )
            continue
        signatures.add(key)
        observed_behaviors.add(behavior)
        accepted.append((row, cases, origin))

    reused = (
        verified_references(args.reuse_verified, version) if args.reuse_verified else {}
    )
    first_lot = [item for item in accepted if item[0]["task_id"] in reused]
    additional = [item for item in accepted if item[0]["task_id"] not in reused]
    reserve = []
    if args.target_rows is not None:
        limit = args.target_rows - len(retained) - len(first_lot)
        if limit < 1:
            parser.error(
                "The target must leave space for the retained rows and checked first lot"
            )
        additional, reserve = select_by_family(additional, limit)

    batches = retained + first_lot + additional
    checks = [
        item
        for item in batches
        if item[1] and reused.get(item[0]["task_id"]) != item[:2]
    ]
    validator = validate_batch if args.batch_runtime else validate
    print(
        f"Validating {len(checks)} references, with {len(reserve)} additional candidates available",
        flush=True,
    )
    with tempfile.TemporaryDirectory(dir=args.out.parent) as scratch:
        with ProcessPoolExecutor(
            args.workers, initializer=init_worker, initargs=(prefix, Path(scratch))
        ) as pool:
            failures = []
            for i, result in enumerate(pool.map(validator, checks, chunksize=4), 1):
                if result:
                    failures.append(result)
                    print(json.dumps(result), flush=True)
                if i % 100 == 0 or i == len(checks):
                    print(
                        f"Checked {i}/{len(checks)} references · {len(failures)} failures",
                        flush=True,
                    )
            if failures and not args.expanded:
                raise SystemExit(
                    f"{len(failures)} references failed; no export written"
                )
            failed = {item["task_id"]: item for item in failures}
            if failed.keys() & {row["task_id"] for row, _, _ in retained + first_lot}:
                raise SystemExit("A retained reference failed; no export written")
            if failed:
                additional = [
                    item for item in additional if item[0]["task_id"] not in failed
                ]
                for item, result in zip(
                    reserve, pool.map(validator, reserve, chunksize=4), strict=True
                ):
                    task = item[0]["task_id"]
                    if result:
                        failed[task] = result
                    elif (
                        args.target_rows
                        and len(retained) + len(first_lot) + len(additional)
                        < args.target_rows
                    ):
                        additional.append(item)
            selected_ids = {row["task_id"] for row, _, _ in additional}
            for row, _, origin in reserve:
                if row["task_id"] not in selected_ids and row["task_id"] not in failed:
                    ledger.append(
                        {**origin, "state": "excluded", "reason": "export size limit"}
                    )
            for task, result in failed.items():
                ledger.append(
                    {
                        "task_id": task,
                        "state": "excluded",
                        "reason": "runtime validation",
                        "validation": result,
                    }
                )
    accepted = sorted(first_lot + additional, key=lambda item: item[0]["task_id"])
    batches = retained + accepted
    rows = []
    all_cases = []
    for row, cases, origin in batches:
        rows.append(row)
        ledger.append(
            {**origin, "state": "retained", "new_runtime_cases": len(cases or [])}
        )
        if cases:
            all_cases.append(dict(task_id=row["task_id"], cases=cases))
        counts = row["input_tokens"], row["assistant_targets"]
        if counts != count_tokens(row, tokenizer):
            raise ValueError(f"Training counts disagree for {row['task_id']}")
    ids = {row["task_id"] for row in rows}
    families = {row["family_id"] for row in rows}
    if (
        len(ids) != len(rows)
        or ids.intersection(item[0] for item in index)
        or families.intersection(item[1] for item in index)
    ):
        raise ValueError("ID or family overlap")
    frozen_prompts = {item[2] for item in index}
    frozen_bodies = {item[3] for item in index}
    if any(
        prompt_key(prompt(r)) in frozen_prompts
        or body_key(completion(r)) in frozen_bodies
        for r in rows
    ):
        raise ValueError("Exact evaluation overlap")
    summary = {
        "train_rows": len(rows),
        "families": len(families),
        "retained_v2": len(retained),
        "new_rows": len(accepted),
        "new_families": len({item[0]["family_id"] for item in accepted}),
        "new_rows_by_domain": dict(Counter(item[0]["domain"] for item in accepted)),
        "new_families_by_domain": dict(
            Counter(
                domain
                for domain, _ in {(r["domain"], r["family_id"]) for r, _, _ in accepted}
            )
        ),
        "excluded_candidates": dict(
            Counter(item["reason"] for item in ledger if item["state"] == "excluded")
        ),
        "checked_references": len(all_cases),
        "passed_cases": sum(len(r["cases"]) for r in all_cases),
        "reused_references": sum(
            reused.get(row["task_id"]) == (row, cases)
            for row, cases, _ in batches
            if cases
        ),
        "input_tokens": sum(r["input_tokens"] for r in rows),
        "assistant_targets": sum(r["assistant_targets"] for r in rows),
        "max_sequence_tokens": 1 + max(r["input_tokens"] for r in rows),
        "compiler": version,
        "tokenizer_sha256": TOKENIZER_SHA256,
        "inputs_sha256": {
            str(p.relative_to(ROOT)): sha(p)
            for p in (
                DATA / "train.jsonl",
                DEV / "dev.jsonl",
                TEST / "riferimenti.jsonl",
                HERE / "specifiche_v3.py",
                HERE / "genera_v3.py",
                *([HERE / "specifiche_v3_estese.py"] if args.expanded else []),
            )
        },
    }
    args.out.mkdir(exist_ok=False)
    write_rows(args.out / "train.jsonl", rows)
    write_rows(args.out / "casi.jsonl", all_cases)
    write_rows(
        args.out / "registro.jsonl", sorted(ledger, key=lambda item: item["task_id"])
    )
    (args.out / "riepilogo.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8"
    )
    (args.out / "SHA256SUMS").write_text(
        "".join(f"{sha(path)}  {path.name}\n" for path in sorted(args.out.iterdir())),
        encoding="utf-8",
    )
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
