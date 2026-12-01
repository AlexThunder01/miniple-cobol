"""Esporta casi eseguibili per gli esempi dello sviluppo COBOL v2."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path

from prepara_v2 import (
    DATASET,
    DATA_SHA,
    TOKENIZER,
    TOKENIZER_SHA,
    V1,
    Tokenizer,
    execute,
    load_jsonl,
    load_specs,
    prepare,
    select_records,
    sha,
    write_jsonl,
)

ACTIVE_DEV = Path(__file__).with_name("v2") / "dev.jsonl"


def export_rows():
    if sha(DATASET) != DATA_SHA or sha(TOKENIZER) != TOKENIZER_SHA:
        raise ValueError("Il corpus o il tokenizer differisce dalla revisione v2")
    source = {row["task_id"]: row for row in load_jsonl(DATASET)}
    tokenizer = Tokenizer.from_file(str(TOKENIZER))
    candidates = list(
        prepare(load_jsonl(V1 / "dev.jsonl"), source, *load_specs(), tokenizer)
    )
    selected, decisions = select_records(candidates)
    if [rep["row"] for rep in selected] != load_jsonl(ACTIVE_DEV):
        raise ValueError("L'export di sviluppo v2 differisce dalla rigenerazione")

    cases_by_rep = {record["task_id"]: {} for record in selected}
    for record in candidates:
        pid = record["task_id"]
        representative = decisions[pid]["representative"]
        fixture = record["spec"]["test"]
        inputs, expected = fixture["inputs"], fixture["expect"]
        key = json.dumps(inputs, sort_keys=True, ensure_ascii=False)
        cases = cases_by_rep[representative]
        case = cases.setdefault(
            key, {"inputs": inputs, "expected": expected, "source_task_ids": []}
        )
        if case["expected"] != expected:
            raise ValueError(f"Attesi in conflitto in {representative}, origine {pid}")
        case["source_task_ids"].append(pid)

    for rep in selected:
        pid = rep["task_id"]
        cases = cases_by_rep[pid].values()
        yield (
            rep,
            {
                "task_id": pid,
                "result": rep["spec"]["result"],
                "cases": [
                    {"case_id": f"{pid}-{number:03d}", **case}
                    for number, case in enumerate(cases, 1)
                ],
            },
        )


def verify_export(item):
    record, output = item
    for case in output["cases"]:
        outcome = execute(record, record["spec"], case["inputs"], case["expected"])
        if outcome["state"] != "pass":
            raise ValueError(f"Verifica fallita per {case['case_id']}: {outcome}")
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="Nuovo file JSONL")
    args = parser.parse_args()
    if args.out.exists():
        parser.error("Indicare un percorso di uscita disponibile")
    with ThreadPoolExecutor(max_workers=6) as pool:
        rows = list(pool.map(verify_export, export_rows()))
    write_jsonl(args.out, rows)
    print(
        f"{len(rows)} esercizi, {sum(len(row['cases']) for row in rows)} casi verificati"
    )


if __name__ == "__main__":
    main()
