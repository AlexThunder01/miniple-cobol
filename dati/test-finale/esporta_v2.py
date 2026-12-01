"""Verifica, confronta e congela il test COBOL esteso a 50 esercizi."""

import argparse
from collections import Counter
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from valida_ed_esporta import (
    EXERCISES,
    PROJECT,
    TOKENIZER_SHA,
    VALIDATION,
    DecontamGuard,
    Tokenizer,
    run_reference,
    write_jsonl,
)
from esercizi import add
from estensione_v2 import register
from verifica_preliminare import DATA_SHA, fingerprint

PREP = PROJECT / "dati/preparazione"
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(PREP))
from prepara_v2 import compare_final, load_jsonl, sha  # noqa: E402
from confronta_test_finale import CODE_THRESHOLD, TEXT_THRESHOLD  # noqa: E402


def verify_hashes(path, root):
    for line in path.read_text().splitlines():
        digest, name = line.split("  ", 1)
        if sha(root / name) != digest:
            raise ValueError(f"Impronta inattesa: {name}")


def evidence(exercises, stage):
    tokenizer_file = VALIDATION / "tokenizer.json"
    if sha(tokenizer_file) != TOKENIZER_SHA:
        raise ValueError("Il tokenizer è diverso da quello congelato")
    tokenizer = Tokenizer.from_file(str(tokenizer_file))
    benchmark = DecontamGuard(str(PROJECT / "riferimenti/coboleval"))
    prompts, refs, hidden, audit, findings = [], [], [], [], []
    markers = {
        tokenizer.token_to_id(f"<|{role}|>")
        for role in (
            "bos",
            "user_start",
            "user_end",
            "assistant_start",
            "assistant_end",
        )
    }
    assert None not in markers and len(markers) == 5
    for exercise in exercises:
        task = exercise["task_id"]
        raw = run_reference(exercise)
        flagged, reason, problem = benchmark.check(raw)
        if flagged:
            findings.append(
                {"task_id": task, "benchmark_id": problem, "signal": reason}
            )

        prompt_ids, answer_ids = [
            tokenizer.encode(exercise[field], add_special_tokens=False).ids
            for field in ("prompt", "completion")
        ]
        prompt_tokens, targets = len(prompt_ids) + 4, len(answer_ids) + 1
        assert not markers.intersection(prompt_ids + answer_ids), task
        assert prompt_tokens + targets <= 2048 and prompt_tokens + 1024 <= 2048, task
        cases = exercise["cases"]
        outcomes = Counter(case["expected"] for case in cases)
        assert len(cases) >= 8 and len(outcomes) >= 2, task
        assert len({json.dumps(c["inputs"], sort_keys=True) for c in cases}) == len(
            cases
        ), task
        public = {key: exercise[key] for key in ("task_id", "domain", "prompt")}
        prompts.append(public)
        refs.append(
            {
                **public,
                **{
                    key: exercise[key]
                    for key in (
                        "entry_point",
                        "description",
                        "skeleton",
                        "params",
                        "result",
                        "completion",
                    )
                },
            }
        )
        hidden.append({"task_id": task, "cases": cases})
        audit.append(
            {
                "task_id": task,
                "cases_passed": len(cases),
                "assistant_targets": targets,
                "prompt_tokens": prompt_tokens,
                "different_expected_values": len(outcomes),
                "max_cases_passed_by_constant": max(outcomes.values()),
            }
        )
    assert len({row["task_id"] for row in prompts}) == len(prompts) == 50
    for name, rows in (
        ("prompt.jsonl", prompts),
        ("riferimenti.jsonl", refs),
        ("casi-nascosti.jsonl", hidden),
    ):
        assert rows[:19] == load_jsonl(HERE / "v1" / name), name
        write_jsonl(stage / name, rows)
    return {
        "compiler": subprocess.check_output(["cobc", "-V"], text=True).splitlines()[0],
        "compile_flags": ["-w", "-fixed", "-debug", "-x"],
        "exercises": len(audit),
        "cases_passed": sum(row["cases_passed"] for row in audit),
        "max_serialized_tokens": max(
            row["prompt_tokens"] + row["assistant_targets"] for row in audit
        ),
        "max_prompt_tokens": max(row["prompt_tokens"] for row in audit),
        "external_coboleval_examples": benchmark.n_problems,
        "external_coboleval_findings": findings,
        "per_exercise": audit,
    }


def comparison_record(row, entry, family_id, completion):
    task = row["task_id"]
    return {
        "task_id": task,
        "row": {**row, "family_id": family_id},
        "spec": {"entry_point": entry},
        "completion": completion,
        "body_sha256": fingerprint({"task_id": task, "completion": completion}),
    }


def compare_sets(final_path):
    corpus_path = PROJECT / "dati/qwen-cobol/out/sft_coboleval.jsonl"
    if sha(corpus_path) != DATA_SHA:
        raise ValueError("Il corpus è diverso da quello verificato")
    raw = load_jsonl(corpus_path)
    by_id = {
        row["task_id"]: row
        for row in load_jsonl(PREP / "mappa-famiglie/famiglie.jsonl")
    }
    raw_records = [
        comparison_record(
            row,
            row["entry_point"],
            by_id[row["task_id"]]["family_id"],
            row["completion"],
        )
        for row in raw
    ]
    dataset_path = PREP / "v2"
    scores = {}
    for split in ("train", "dev"):
        path = dataset_path / f"{split}.jsonl"
        rows = load_jsonl(path)
        scores[split] = {
            "examples": len(rows),
            "sha256": sha(path),
            "findings": compare_final(
                [
                    comparison_record(
                        row,
                        by_id[row["task_id"]]["entry_point"],
                        row["family_id"],
                        row["messages"][1]["content"],
                    )
                    for row in rows
                ],
                final_path,
            ),
        }
    finals = load_jsonl(final_path)
    pair_results = compare_final(
        [
            comparison_record(
                {**row, "messages": [{"role": "user", "content": row["prompt"]}]},
                row["entry_point"],
                row["task_id"],
                row["completion"],
            )
            for row in finals
        ],
        final_path,
    )
    for result in pair_results:
        result["matches"] = [
            match
            for match in result["matches"]
            if match["family_id"] < result["task_id"]
        ]
    return {
        "thresholds": {
            "code_5grams": CODE_THRESHOLD,
            "description_3grams": TEXT_THRESHOLD,
        },
        "corpus": {
            "examples": len(raw),
            "sha256": sha(corpus_path),
            "findings": compare_final(raw_records, final_path),
        },
        **scores,
        "internal": {"examples": len(finals), "findings": pair_results},
    }


def negative_controls(exercises):
    by_task = {ex["task_id"]: ex for ex in exercises}
    result = []
    for task, line, replacement, expected in (
        (
            "FNL-PLATEAU-TURN",
            "MOVE 0 TO RESULT WS-LAST",
            "MOVE 0 TO WS-LAST\n           MOVE 777 TO RESULT",
            "atteso",
        ),
        (
            "FNL-OVERNIGHT-XOR",
            "PROCEDURE DIVISION USING LINKED-ITEMS.",
            "PROCEDURE DIVISION USING MISSING-LINKAGE.",
            "Firma COBOL inattesa",
        ),
        (
            "FNL-PULSE-MAJORITY",
            "COMPUTE WS-LIMIT = L-COUNT - 4",
            "COMPUTE WS-LIMIT = L-COUNT - 5",
            "atteso",
        ),
    ):
        source = by_task[task]
        assert source["completion"].count(line) == 1
        modified = {
            **source,
            "completion": source["completion"].replace(line, replacement),
        }
        try:
            run_reference(modified)
        except (ValueError, RuntimeError) as error:
            if expected not in str(error):
                raise
            result.append({"task_id": task, "rejected": True, "diagnostic": str(error)})
        else:
            raise ValueError(f"Mutazione non rilevata: {task}")
    return result


def dump(path, data):
    path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


def review_findings(comparison, recorded, external):
    actual = {
        (scope, row["task_id"], hit["family_id"], signal)
        for scope in ("corpus", "train", "dev", "internal")
        for row in comparison[scope]["findings"]
        for hit in row["matches"]
        for signal in hit["signals"]
    }
    actual |= {
        ("coboleval", row["task_id"], row["benchmark_id"], row["signal"])
        for row in external
    }
    known = {(r["scope"], r["task_id"], r["matched_id"], r["signal"]) for r in recorded}
    if actual != known:
        raise ValueError(
            f"Segnalazioni senza revisione: {sorted(actual - known)}. "
            f"Revisioni obsolete: {sorted(known - actual)}."
        )
    assert all(
        r["decision"] == "funzione_distinta" and r["reason"].strip() for r in recorded
    )
    return len(actual)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", type=Path, required=True)
    parser.add_argument(
        "--audit-only", action="store_true", help="Esporta i controlli per la revisione"
    )
    args = parser.parse_args()
    out = args.out_dir.resolve()
    if out.exists():
        parser.error("Indicare una nuova cartella di uscita")

    verify_hashes(HERE / "v1/SHA256SUMS", PROJECT)
    verify_hashes(PREP / "v2/SHA256SUMS", PREP / "v2")
    register(add)
    out.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out.parent) as tmp:
        stage = Path(tmp) / "export"
        stage.mkdir()
        report = evidence(EXERCISES, stage)
        report["negative_controls"] = negative_controls(EXERCISES)
        dump(stage / "verifica-riferimenti.json", report)
        comparison = compare_sets(stage / "riferimenti.jsonl")
        dump(stage / "confronto-con-corpus.json", comparison)
        if not args.audit_only:
            freeze(stage, report, comparison)
        stage.rename(out)
    print(
        f"{report['exercises']} riferimenti compilati, {report['cases_passed']} casi eseguiti"
    )


def freeze(stage, report, comparison):
    review_path = HERE / "revisione_v2.json"
    review = json.loads(review_path.read_text())
    reviewed = review_findings(
        comparison, review["signals_reviewed"], report["external_coboleval_findings"]
    )
    dump(stage / "revisione-sovrapposizioni.json", review)
    rubric = json.loads((HERE / "v1/rubrica.json").read_text())
    rubric.update(
        {
            "version": "v2",
            "pass_at_1": rubric["pass_at_1"].replace("19", "50"),
            "reporting": (
                "Riportare successi funzionali su 50, prompt con tutti i vincoli su 50 e "
                "istruzioni rispettate su 200. Valutare i vincoli sul completamento grezzo. "
                "Assemblare il codice col solo riordino di sezioni, preservando la firma. "
                "Nel confronto appaiato riportare guadagni, perdite e differenza in punti."
            ),
        }
    )
    dump(stage / "rubrica.json", rubric)
    inputs = [
        HERE / name
        for name in (
            "esercizi.py",
            "estensione_v2.py",
            "esporta_v2.py",
            "valida_ed_esporta.py",
            "revisione_v2.json",
            "v1/SHA256SUMS",
        )
    ] + [
        PREP / "v2/SHA256SUMS",
        PREP / "v2/train.jsonl",
        PREP / "v2/dev.jsonl",
        PREP / "confronta_test_finale.py",
        PREP / "prepara_v2.py",
        VALIDATION / "tokenizer.json",
        PROJECT / "dati/qwen-cobol/out/sft_coboleval.jsonl",
        PROJECT / "dati/qwen-cobol/coboleval_format.py",
        PROJECT / "dati/qwen-cobol/decontam_guard.py",
        PROJECT / "riferimenti/coboleval/data/CobolEval.jsonl",
        PROJECT / "verifiche-preliminari/verifica_preliminare.py",
    ]
    manifest = {
        "version": "v2",
        "exercises": report["exercises"],
        "inherited_exercises": 19,
        "new_exercises": 31,
        "hidden_cases": report["cases_passed"],
        "instruction_checks": 4 * report["exercises"],
        "reviewed_overlap_signals": reviewed,
        "confirmed_overlaps": 0,
        "inputs_sha256": {str(path.relative_to(PROJECT)): sha(path) for path in inputs},
        "outputs_sha256": {path.name: sha(path) for path in sorted(stage.iterdir())},
    }
    dump(stage / "manifest-v2.json", manifest)
    (stage / "SHA256SUMS").write_text(
        "".join(f"{sha(path)}  {path.name}\n" for path in sorted(stage.iterdir()))
    )


if __name__ == "__main__":
    main()
