"""Verifica i riferimenti COBOL e produce gli artefatti del test."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from tokenizers import Tokenizer

PROJECT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT / "dati/qwen-cobol"))
sys.path.insert(0, str(PROJECT / "verifiche-preliminari"))
from coboleval_format import assemble, linked_items_block
from decontam_guard import DecontamGuard
from verifica_preliminare import sections
from esercizi import EXERCISES

VALIDATION = PROJECT / "miniple-challenge/baselines/validation"
TOKENIZER_SHA = "78025606dd6a505cd74f4b187866bf5540ee83239131aa2f1ddefdfd2e104272"
COL_LIMIT = 72


def literal(value):
    if isinstance(value, str):
        return '"' + value.replace('"', '""') + '"' if value else "SPACES"
    return str(value)


def caller(exercise):
    lines = [
        "       IDENTIFICATION DIVISION.", "       PROGRAM-ID. CALLER.",
        "       DATA DIVISION.", "       WORKING-STORAGE SECTION.",
        *linked_items_block(exercise).splitlines(), "       PROCEDURE DIVISION.",
    ]
    for case in exercise["cases"]:
        lines.append("           INITIALIZE LINKED-ITEMS")
        for variable, value in case["inputs"].items():
            if isinstance(value, list):
                lines.extend(f"           MOVE {literal(item)} TO {variable}({index})"
                             for index, item in enumerate(value, 1))
            else:
                lines.append(f"           MOVE {literal(value)} TO {variable}")
        lines.extend([f'           CALL "{exercise["task_id"]}" USING LINKED-ITEMS',
                      "           DISPLAY RESULT"])
    lines.append("           STOP RUN.")
    if any(len(line) > COL_LIMIT for line in lines):
        raise ValueError(f"Chiamante oltre colonna 72: {exercise['task_id']}")
    return "\n".join(lines) + "\n"


def run_reference(exercise):
    suffix = exercise["completion"]
    signature = [line.strip() for line in suffix.splitlines()
                 if line.startswith("       PROCEDURE DIVISION")]
    if signature != ["PROCEDURE DIVISION USING LINKED-ITEMS."]:
        raise ValueError(f"Firma COBOL inattesa: {exercise['task_id']}")
    if not suffix.rstrip().endswith(f"END PROGRAM {exercise['task_id']}."):
        raise ValueError(f"Chiusura COBOL inattesa: {exercise['task_id']}")
    raw = assemble(exercise["skeleton"], suffix)
    program = sections(raw)
    with TemporaryDirectory() as directory:
        work = Path(directory)
        (work / "caller.cob").write_text(caller(exercise))
        (work / "reference.cob").write_text(program)
        result = subprocess.run(
            ["cobc", "-w", "-fixed", "-debug", "-x", "-o", "runner", "caller.cob", "reference.cob"],
            cwd=work, capture_output=True, text=True, timeout=30
        )
        if result.returncode:
            raise RuntimeError(f"{exercise['task_id']}\n{result.stderr}")
        result = subprocess.run(["./runner"], cwd=work, capture_output=True, text=True, timeout=15)
        if result.returncode:
            raise RuntimeError(f"{exercise['task_id']}\n{result.stderr}")
    values = [int(line.strip()) for line in result.stdout.splitlines()]
    cases = exercise["cases"]
    if len(values) != len(cases):
        raise ValueError(f"Numero di risultati inatteso: {exercise['task_id']}")
    for value, case in zip(values, cases, strict=True):
        if value != case["expected"]:
            raise ValueError(f"{case['case_id']}: ottenuto {value}, atteso {case['expected']}")
    return raw


def write_jsonl(path, rows):
    with path.open("x", encoding="utf-8") as file:
        for row in rows:
            file.write(json.dumps(row, ensure_ascii=False) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", required=True, type=Path)
    args = parser.parse_args()
    if args.out_dir.exists():
        parser.error("Indicare una nuova cartella di uscita")

    tokenizer_file = VALIDATION / "tokenizer.json"
    if hashlib.sha256(tokenizer_file.read_bytes()).hexdigest() != TOKENIZER_SHA:
        raise ValueError("Il tokenizer non corrisponde al riferimento del corso")
    tokenizer = Tokenizer.from_file(str(tokenizer_file))
    benchmark = DecontamGuard(str(PROJECT / "riferimenti/coboleval"))
    prompts, refs, hidden, audit, findings = [], [], [], [], []
    for exercise in EXERCISES:
        raw = run_reference(exercise)
        flagged, reason, problem = benchmark.check(raw)
        if flagged:
            findings.append({"task_id": exercise["task_id"], "benchmark_id": problem, "signal": reason})

        prompt_tokens = len(tokenizer.encode(exercise["prompt"], add_special_tokens=False).ids) + 4
        targets = len(tokenizer.encode(exercise["completion"], add_special_tokens=False).ids) + 1
        if prompt_tokens + targets > 2048:
            raise ValueError(f"Contesto superato: {exercise['task_id']}")
        public = {key: exercise[key] for key in ("task_id", "domain", "prompt")}
        prompts.append(public)
        refs.append({**public, **{key: exercise[key] for key in
                     ("entry_point", "description", "skeleton", "params", "result", "completion")}})
        cases = exercise["cases"]
        hidden.append({"task_id": exercise["task_id"], "cases": cases})
        outcomes = Counter(case["expected"] for case in cases)
        audit.append({
            "task_id": exercise["task_id"], "cases_passed": len(cases),
            "assistant_targets": targets, "prompt_tokens": prompt_tokens,
            "different_expected_values": len(outcomes),
            "max_cases_passed_by_constant": max(outcomes.values()),
        })
    if len({item["task_id"] for item in prompts}) != len(prompts):
        raise ValueError("ID del test duplicati")
    args.out_dir.mkdir()
    write_jsonl(args.out_dir / "prompt.jsonl", prompts)
    write_jsonl(args.out_dir / "riferimenti.jsonl", refs)
    write_jsonl(args.out_dir / "casi-nascosti.jsonl", hidden)
    evidence = {
        "compiler": subprocess.check_output(["cobc", "-V"], text=True).splitlines()[0],
        "compile_flags": ["-w", "-fixed", "-debug", "-x"],
        "exercises": len(audit), "cases_passed": sum(row["cases_passed"] for row in audit),
        "max_serialized_tokens": max(row["prompt_tokens"] + row["assistant_targets"] for row in audit),
        "external_coboleval_examples": benchmark.n_problems,
        "external_coboleval_findings": findings,
        "per_exercise": audit,
    }
    (args.out_dir / "verifica-riferimenti.json").write_text(
        json.dumps(evidence, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"{evidence['exercises']} riferimenti compilati, {evidence['cases_passed']} casi eseguiti")


if __name__ == "__main__":
    main()
