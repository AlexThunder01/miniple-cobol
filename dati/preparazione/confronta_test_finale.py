"""Confronta le specifiche del test COBOL con tutte le famiglie note."""
import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import re
import sys

from assegna_split import MAP
from raggruppa_famiglie import DATASET, code_profile, load_jsonl, specification

PROJECT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT / "verifiche-preliminari"))
from verifica_preliminare import fingerprint

CODE_THRESHOLD = 0.88
TEXT_THRESHOLD = 0.80


def words(text):
    return re.findall(r"[^\W_]+", text.casefold())


def grams(items, window):
    return {tuple(items[index:index + window]) for index in range(len(items) - window + 1)}


def jaccard(first, second):
    if not first or not second:
        return 0.0
    return len(first & second) / len(first | second)


def normalized_entry(entry):
    return "_".join(words(entry))


def compare(test, rows):
    task = test["task_id"]
    prompt, completion = test["prompt"], test["completion"]
    program = re.search(r"\bEND\s+PROGRAM\s+([A-Z0-9-]+)\s*\.", completion, re.I)
    entry = normalized_entry(test.get("entry_point", ""))
    description = words(test.get("description") or specification(prompt) or prompt)
    prompt_key = " ".join(prompt.split()).casefold()
    completion_hash = fingerprint({"task_id": program[1] if program else task,
                                   "completion": completion})
    code = code_profile(test)
    code_set = grams(code, 5)
    text_set = grams(description, 3)
    by_family = defaultdict(dict)
    for row in rows:
        signals = {}
        if task.casefold() == row["task_id"].casefold():
            signals["task_id"] = 1.0
        if entry and entry == row["entry"]:
            signals["entry_point"] = 1.0
        if prompt_key == row["prompt"]:
            signals["prompt_normalizzato"] = 1.0
        if completion_hash == row["body_hash"]:
            signals["corpo_normalizzato"] = 1.0
        if len(description) >= 6 and description == row["description"]:
            signals["descrizione_normalizzata"] = 1.0
        if len(code) >= 12 and code == row["profile"]:
            signals["stessa_struttura_del_codice"] = 1.0
        if len(code) >= 16:
            score = jaccard(code_set, row["code_grams"])
            if score >= CODE_THRESHOLD:
                signals["somiglianza_codice"] = round(score, 4)
        if len(description) >= 8:
            score = jaccard(text_set, row["text_grams"])
            if score >= TEXT_THRESHOLD:
                signals["somiglianza_descrizione"] = round(score, 4)

        if signals:
            bucket = by_family[row["family_id"]]
            for signal, score in signals.items():
                previous = bucket.get(signal)
                if previous is None or score > previous["similarity"]:
                    bucket[signal] = {"task_id": row["task_id"], "similarity": score}
    return [{"family_id": family, "signals": by_family[family]} for family in sorted(by_family)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--test", type=Path, required=True, help="JSONL di specifiche candidate")
    args = parser.parse_args()
    tests = load_jsonl(args.test)
    if not tests:
        parser.error("Il file del test è vuoto")
    ids = set()
    for test in tests:
        for field in ("task_id", "prompt", "completion"):
            if not isinstance(test.get(field), str) or not test[field].strip():
                parser.error(f"Ogni esercizio deve avere {field} non vuoto")
        task = test["task_id"].strip().casefold()
        if task in ids:
            parser.error(f"ID del test duplicato: {test['task_id']}")
        ids.add(task)
        for field in ("entry_point", "description"):
            if not isinstance(test.get(field, ""), str):
                parser.error(f"{field} deve essere una stringa, se fornito")

    corpus = load_jsonl(DATASET)
    profiles = []
    for row in load_jsonl(MAP):
        ref = corpus[row["dataset_line"] - 1]
        if ref["task_id"] != row["task_id"]:
            raise ValueError(f"Corpus e mappa differiscono: {row['task_id']}")
        prompt = ref["messages"][0]["content"]
        description = words(specification(prompt) or prompt)
        code = code_profile(ref)
        profiles.append({
            "task_id": row["task_id"], "family_id": row["family_id"],
            "entry": normalized_entry(row["entry_point"]),
            "prompt": " ".join(prompt.split()).casefold(),
            "body_hash": row["normalized_completion_sha256"],
            "description": description, "profile": code,
            "code_grams": grams(code, 5) if len(code) >= 16 else set(),
            "text_grams": grams(description, 3) if len(description) >= 8 else set(),
        })
    results = [{"task_id": test["task_id"], "matches": compare(test, profiles)} for test in tests]
    print(json.dumps({
        "test_sha256": hashlib.sha256(args.test.read_bytes()).hexdigest(),
        "family_map_sha256": hashlib.sha256(MAP.read_bytes()).hexdigest(),
        "test_examples": len(tests), "corpus_examples": len(profiles),
        "test_examples_with_matches": sum(bool(item["matches"]) for item in results),
        "thresholds": {"code_5grams": CODE_THRESHOLD, "description_3grams": TEXT_THRESHOLD},
        "results": results,
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
