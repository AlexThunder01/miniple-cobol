"""Rigenera la revisione di sviluppo con casi indipendenti e confronti con gli split."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import tempfile
import sys

from prepara_v2 import compare_final, load_jsonl, sha, write_jsonl
from confronta_test_finale import fingerprint
from inventaria import TOKENIZER, TOKENIZER_SHA
from tokenizers import Tokenizer

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
sys.path.insert(0, str(PROJECT / "scripts"))
from valuta_cobol import score  # noqa: E402


def correct_window(row, fixture):
    before = (
        "      * Sliding window: max average of subarray size k (return\n"
        "      * sum/k*100)."
    )
    after = (
        "      * Return the maximum average of K consecutive values times 100,\n"
        "      * truncating the final result to an integer. The first COUNT\n"
        "      * entries are in [0,99], with 1 <= K <= COUNT <= 20."
    )
    user, assistant = row["messages"]
    if (
        before not in user["content"]
        or assistant["content"].count("           GOBACK.") != 1
    ):
        raise ValueError("Il riferimento originale di HA-SLIDE-03 è cambiato")
    user["content"] = user["content"].replace(before, after)
    assistant["content"] = assistant["content"].replace(
        "           GOBACK.",
        "           COMPUTE RESULT = RESULT * 100 / L-K\n           GOBACK.",
    )
    fixture["cases"].append(
        {
            "case_id": row["task_id"] + "-troncamento",
            "inputs": {"L-VALUES": [2, 3, 8, 1], "L-COUNT": 4, "L-K": 3},
            "expected": 433,
            "source": "aggiorna_sviluppo.py",
        }
    )
    for index, case in enumerate(fixture["cases"]):
        values = case["inputs"]["L-VALUES"][: case["inputs"]["L-COUNT"]]
        k = case["inputs"]["L-K"]
        correct = (
            100 * max(sum(values[i : i + k]) for i in range(len(values) - k + 1)) // k
        )
        if index == 0:
            case["expected"] = correct
        elif case["expected"] != correct:
            raise ValueError(f"Media scalata inattesa in {case['case_id']}")


def check_reference(item):
    row, fixture = item
    task = row["task_id"]
    result = score(
        task,
        row["messages"][0]["content"],
        fixture["cases"],
        row["messages"][1]["content"],
    )
    if not result["passed"]:
        raise ValueError(f"{task}: {result}")
    return len(result["cases"])


def profile(row, entries):
    task = row["task_id"]
    prompt, code = [message["content"] for message in row["messages"]]
    return dict(
        task_id=task,
        row=row,
        spec={"entry_point": entries[task]},
        completion=code,
        body_sha256=fingerprint({"task_id": task, "completion": code}),
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", type=Path, required=True)
    args = parser.parse_args()
    if args.out_dir.exists():
        parser.error("Indicare una directory nuova")
    rows = load_jsonl(HERE / "v2/dev.jsonl")
    fixtures = load_jsonl(HERE / "casi-sviluppo-v2.jsonl")
    oracles = {}
    for group in load_jsonl(HERE / "oracoli-sviluppo.jsonl"):
        for task in group["tasks"]:
            if task in oracles:
                raise ValueError(f"Oracolo duplicato per {task}")
            oracles[task] = group
    if sha(TOKENIZER) != TOKENIZER_SHA:
        raise ValueError("Impronta del tokenizer diversa dall'attesa")
    tok = Tokenizer.from_file(str(TOKENIZER))
    for row, fixture in zip(rows, fixtures, strict=True):
        task = row["task_id"]
        if task != fixture["task_id"]:
            raise ValueError(task)
        if len(fixture["cases"]) == 1:
            group = oracles.pop(task)
            original = fixture["cases"][0]
            args_by_name = dict(zip(original["inputs"], group["args"], strict=True))
            if args_by_name == original["inputs"]:
                raise ValueError(f"Caso duplicato per {task}")
            fixture["cases"].append(
                {
                    "case_id": task + "-ind-01",
                    "inputs": args_by_name,
                    "expected": group["expected"],
                    "source": "oracoli-sviluppo.jsonl",
                }
            )
        if task == "HA-SLIDE-03":
            if fixture["cases"][-1]["expected"] != 550:
                raise ValueError("Oracolo indipendente della media inatteso")
            correct_window(row, fixture)
        prompt, answer = [
            len(tok.encode(m["content"], add_special_tokens=False).ids)
            for m in row["messages"]
        ]
        row.update(input_tokens=prompt + answer + 4, assistant_targets=answer + 1)
        if row["input_tokens"] + 1 > 2048:
            raise ValueError(f"Contesto superato per {task}")
    if oracles:
        raise ValueError(f"Oracoli senza esercizio: {list(oracles)}")
    with ThreadPoolExecutor(max_workers=4) as pool:
        cases = sum(pool.map(check_reference, zip(rows, fixtures, strict=True)))
    entries = {
        r["task_id"]: r["entry_point"]
        for r in load_jsonl(HERE / "mappa-famiglie/famiglie.jsonl")
    }
    dev = [profile(r, entries) for r in rows]
    train = [profile(r, entries) for r in load_jsonl(HERE / "v2/train.jsonl")]
    for field in (
        lambda r: r["task_id"],
        lambda r: r["row"]["family_id"],
        lambda r: r["body_sha256"],
        lambda r: " ".join(r["row"]["messages"][0]["content"].casefold().split()),
    ):
        if {field(r) for r in train} & {field(r) for r in dev}:
            raise ValueError("Sovrapposizione fra gli split attivi")
    findings = compare_final(dev, PROJECT / "dati/test-finale/v2/riferimenti.jsonl")
    if any(item["matches"] for item in findings):
        raise ValueError("Rivedere i confronti con il test finale")
    report = dict(
        examples=len(rows),
        families=len({r["family_id"] for r in rows}),
        inputs=sum(r["input_tokens"] for r in rows),
        targets=sum(r["assistant_targets"] for r in rows),
        max_serialized=max(r["input_tokens"] + 1 for r in rows),
        cases=cases,
        min_cases=min(len(f["cases"]) for f in fixtures),
        final_matches=0,
        compared_final=len(findings),
        train_shared_ids_families_prompts_bodies=0,
        inputs_sha256={
            str(path.relative_to(PROJECT)): sha(path)
            for path in (
                HERE / "oracoli-sviluppo.jsonl",
                HERE / "v2/dev.jsonl",
                HERE / "v2/train.jsonl",
                HERE / "casi-sviluppo-v2.jsonl",
                PROJECT / "dati/test-finale/v2/riferimenti.jsonl",
            )
        },
    )
    args.out_dir.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=args.out_dir.parent) as tmp:
        stage = Path(tmp) / "export"
        stage.mkdir()
        write_jsonl(stage / "dev.jsonl", rows)
        write_jsonl(stage / "casi.jsonl", fixtures)
        (stage / "riepilogo.json").write_text(json.dumps(report, indent=2) + "\n")
        (stage / "SHA256SUMS").write_text(
            "".join(f"{sha(p)}  {p.name}\n" for p in sorted(stage.iterdir()))
        )
        stage.rename(args.out_dir)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
