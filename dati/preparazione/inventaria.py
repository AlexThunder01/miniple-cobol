"""Ricostruisce provenienza e indizi di famiglia per il corpus Qwen-COBOL."""
import argparse
from collections import Counter, defaultdict
from contextlib import redirect_stdout
import hashlib
from importlib import import_module
import json
from pathlib import Path
import re
import shutil
import sys
from tempfile import TemporaryDirectory

from tokenizers import Tokenizer

PROJECT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT / "verifiche-preliminari"))
from verifica_preliminare import DATA_SHA, fingerprint

CORPUS = PROJECT / "dati/qwen-cobol"
TOKENIZER = PROJECT / "miniple-challenge/baselines/validation/tokenizer.json"
TOKENIZER_SHA = "78025606dd6a505cd74f4b187866bf5540ee83239131aa2f1ddefdfd2e104272"

BASE_SOURCES = (
    ("programs", "PROGRAMS"), ("programs_ext", "EXT"),
    ("gen_strings", "STRINGS"), ("gen_numeric_extra", "NUMERIC"),
    ("gen_lists", "LISTS"), ("gen_mirrors", "MIRRORS"),
    ("gen_idiom_variants", "IDIOMS"), ("gen_compound", "COMPOUND"),
    ("gen_decimal", "DECIMAL"), ("gen_hard_algos", "HARD"),
    ("gen_matrix_ops", "MATRIX"), ("gen_records", "RECORDS"),
    ("gen_text", "TEXT_PROCESS"), ("gen_stats", "STATS"),
)


def sha256(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def load_specs():
    indexed = defaultdict(list)
    # I generatori possono aggiornare le loro cache durante l'import.
    with TemporaryDirectory() as directory:
        for pattern in ("*.py", "*cache.json"):
            for file in CORPUS.glob(pattern):
                shutil.copy2(file, directory)
        sys.path.insert(0, directory)
        try:
            with redirect_stdout(sys.stderr):
                builder = import_module("build_dataset")
            for module, attribute in BASE_SOURCES:
                for spec in getattr(import_module(module), attribute):
                    indexed[spec["program_id"].upper()].append((module, spec, None))
            make_variant = import_module("style_variants").make_variant
            for index, base in enumerate(builder._TARGETED):
                variant = make_variant(base, index)
                if variant is not None:
                    indexed[variant["program_id"].upper()].append(
                        ("style_variants", variant, base["program_id"].upper()))
            return indexed, builder.build_user_prompt, builder.build_skeleton, builder.assemble
        finally:
            sys.path.remove(directory)


def family_hint(module, spec):
    if module == "gen_compound":
        # Conserva l'ordine e il tipo delle operazioni. Neutralizza i parametri.
        description = spec["docstring"][0].removeprefix("Pipeline: ").rstrip(".")
        return "compound: " + re.sub(r"-?\d+", "#", description)
    if module == "gen_records":
        # Il prefisso è condiviso dalle varianti della stessa funzione generatrice.
        prefix, separator, serial = spec["program_id"].rpartition("-")
        if not separator or not serial.isdigit():
            raise ValueError(f"ID record inatteso: {spec['program_id']}")
        return f"record: {prefix}"
    return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="Percorso del manifest JSONL")
    args = parser.parse_args()
    source = CORPUS / "out/sft_coboleval.jsonl"
    raw = source.read_bytes()
    if args.out.resolve().is_relative_to(CORPUS):
        parser.error("Usare un percorso d'uscita esterno alla copia Qwen")
    if args.out.exists():
        parser.error("Il manifest esiste già. Indicare un nuovo file di uscita.")
    if hashlib.sha256(raw).hexdigest() != DATA_SHA:
        raise ValueError("Il JSONL non corrisponde al corpus verificato")
    if hashlib.sha256(TOKENIZER.read_bytes()).hexdigest() != TOKENIZER_SHA:
        raise ValueError("Il tokenizer non corrisponde al riferimento del corso")

    index, build_prompt, build_skeleton, assemble = load_specs()
    tokenizer = Tokenizer.from_file(str(TOKENIZER))
    roles = [tokenizer.token_to_id(f"<|{role}|>")
             for role in ("bos", "user_start", "user_end", "assistant_start", "assistant_end")]
    if None in roles or len(set(roles)) != 5:
        raise ValueError("Marcatori di ruolo mancanti o duplicati")
    role_ids = set(roles)
    inventory = []
    for line_number, line in enumerate(raw.splitlines(), start=1):
        row = json.loads(line)
        user, assistant = row["messages"]
        if (user["role"], assistant["role"]) != ("user", "assistant"):
            raise ValueError(f"Ruoli inattesi: {row['task_id']}")
        prompt, completion = user["content"], row["completion"]
        matches = []
        for module, spec, base in index[row["task_id"]]:
            if (spec["completion"], spec["entry_point"], spec["domain"]) != (
                    completion, row["entry_point"], row["domain"]):
                continue
            skeleton = build_skeleton(spec)
            if build_prompt(skeleton) == prompt and assemble(skeleton, completion) == row["full_program"]:
                matches.append((module, spec, base))
        if not matches:
            raise ValueError(f"Nessuna specifica ricostruisce {row['task_id']}")
        origins = sorted({(module, base or "") for module, _, base in matches})
        hints = sorted({hint for module, spec, _ in matches if (hint := family_hint(module, spec))})
        prompt_ids = tokenizer.encode(prompt, add_special_tokens=False).ids
        answer_ids = tokenizer.encode(completion, add_special_tokens=False).ids
        if role_ids.intersection(prompt_ids + answer_ids):
            raise ValueError(f"Marcatore di ruolo contenuto nel testo: {row['task_id']}")
        input_tokens = len(prompt_ids) + len(answer_ids) + 4
        if input_tokens > 2048:
            raise ValueError(f"Contesto superato: {row['task_id']}")
        inventory.append({
            "task_id": row["task_id"], "dataset_line": line_number, "source": row["source"],
            "domain": row["domain"], "entry_point": row["entry_point"],
            "origins": [{"module": module, "variant_of": base or None} for module, base in origins],
            "family_hints": hints, "family_id": None, "split": None,
            "prompt_sha256": sha256(prompt),
            "normalized_completion_sha256": fingerprint(row),
            "input_tokens": input_tokens, "assistant_targets": len(answer_ids) + 1,
        })
    if len({row["task_id"] for row in inventory}) != len(inventory):
        raise ValueError("ID del corpus duplicati")

    with args.out.open("x", encoding="utf-8") as file:
        for row in inventory:
            file.write(json.dumps(row, ensure_ascii=False) + "\n")

    print(json.dumps({
        "rows": len(inventory),
        "rows_with_multiple_origins": sum(len(row["origins"]) > 1 for row in inventory),
        "rows_with_family_hint": sum(bool(row["family_hints"]) for row in inventory),
        "distinct_family_hints": len({hint for row in inventory for hint in row["family_hints"]}),
        "normalized_completions": len({row["normalized_completion_sha256"] for row in inventory}),
        "input_tokens": sum(row["input_tokens"] for row in inventory),
        "assistant_targets": sum(row["assistant_targets"] for row in inventory),
        "origins": dict(Counter(origin["module"] for row in inventory for origin in row["origins"])),
    }, indent=2))


if __name__ == "__main__":
    main()
