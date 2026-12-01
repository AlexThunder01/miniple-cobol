"""Costruisce una mappa provvisoria delle famiglie e propone coppie da rivedere."""
import argparse
from collections import defaultdict, Counter
import hashlib
from itertools import combinations
import json
from pathlib import Path
import re

DIRECTORY = Path(__file__).resolve().parent
DATASET = DIRECTORY.parent / "qwen-cobol/out/sft_coboleval.jsonl"
INVENTORY = DIRECTORY / "inventario.jsonl"

TOKEN = re.compile(r"""["'][^"'\n]*["']|\d+(?:\.\d+)?|[A-Z][A-Z0-9]*(?:-[A-Z0-9]+)*|>=|<=|<>|\*\*|[^\s]""")
VARIABLE = re.compile(r"(?:WS|L)-[A-Z0-9-]+$")
HARD_TEMPLATES = {
    "HA-BSEARCH": "binary-search", "HA-TWOPT": "two-pointer",
}
REVIEW = DIRECTORY / "revisione-coppie.jsonl"


def load_jsonl(path):
    with path.open(encoding="utf-8") as file:
        return [json.loads(line) for line in file]


class Families:
    def __init__(self, tasks):
        self.parents = dict(zip(tasks, tasks))
        self.links = []

    def find(self, task):
        while self.parents[task] != task:
            self.parents[task] = self.parents[self.parents[task]]
            task = self.parents[task]
        return task

    def link(self, left, right, reason):
        left_root, right_root = self.find(left), self.find(right)
        if left_root != right_root:
            first, second = sorted((left_root, right_root))
            self.parents[second] = first
            self.links.append({"left": left, "right": right, "reason": reason})


def signals(row):
    task = row["task_id"]
    # entry_point in comune raggruppa anche famiglie con implementazioni diverse.
    entry = re.sub(r"[^a-z0-9]+", "_", row["entry_point"].lower()).strip("_")
    yield "entry_point", entry
    yield "corpo_normalizzato", row["normalized_completion_sha256"]
    yield "prompt_esatto", row["prompt_sha256"]
    for hint in row["family_hints"]:
        yield "template_generatore", hint
    if row["origins"][0]["module"] == "gen_stats":
        yield "template_statistica", re.sub(r"\d+$", "", task)
    for prefix, template in HARD_TEMPLATES.items():
        if task.startswith(prefix + "-"):
            yield "template_algoritmo", template


def specification(prompt):
    description = []
    for line in prompt.splitlines():
        if line[6:7] not in ("*", "/"):
            continue
        comment = line[7:].strip()
        if comment.startswith((">>>", "Complete the WORKING-STORAGE SECTION")):
            break
        description.append(comment)
    return " ".join(" ".join(description).split())


def code_profile(row):
    body = []
    for line in row["completion"].upper().splitlines():
        instruction = line[7:72].strip()
        if line[6:7] in ("*", "/") or instruction.startswith(
            ("PROCEDURE DIVISION", "GOBACK", "END PROGRAM")
        ):
            continue
        body.extend(TOKEN.findall(instruction))
    names = {}
    return tuple(names.setdefault(token, f"VAR{len(names)}")
                 if VARIABLE.fullmatch(token) else token for token in body)


def candidate_pairs(rows, refs, family_of):
    findings = {}

    def add(left, right, note, score):
        families = tuple(sorted((family_of[left], family_of[right])))
        if families[0] == families[1]:
            return
        best = findings.get(families)
        if best is None or score > best["similarity"]:
            findings[families] = {
                "task_id_a": left, "task_id_b": right,
                "family_id_a": family_of[left], "family_id_b": family_of[right],
                "signal": note, "similarity": score,
                "description_a": descriptions[left], "description_b": descriptions[right],
            }

    descriptions = {task: specification(refs[task]["messages"][0]["content"]) for task in refs}
    exact_text = defaultdict(dict)
    profiles = defaultdict(dict)
    for task in sorted(row["task_id"] for row in rows):
        description = descriptions[task].casefold()
        if len(re.findall(r"\w+", description)) >= 6:
            exact_text[description].setdefault(family_of[task], task)
        profiles[code_profile(refs[task])].setdefault(family_of[task], task)
    for group in exact_text.values():
        for left, right in combinations(group.values(), 2):
            add(left, right, "descrizione identica", 1.0)
    for profile, group in profiles.items():
        if len(profile) >= 12:
            for left, right in combinations(group.values(), 2):
                add(left, right, "codice identico rinominando variabili", 1.0)

    ngrams = {
        profile: {profile[i:i + 5] for i in range(len(profile) - 4)}
        for profile in profiles if len(profile) >= 16
    }
    for (profile_a, grams_a), (profile_b, grams_b) in combinations(ngrams.items(), 2):
        shortest, longest = sorted((len(grams_a), len(grams_b)))
        if shortest < 0.88 * longest:
            continue
        count = len(grams_a & grams_b)
        similarity = count / (shortest + longest - count)
        if similarity >= 0.88:
            for left in profiles[profile_a].values():
                for right in profiles[profile_b].values():
                    add(left, right, "somiglianza dei 5-grammi COBOL", round(similarity, 4))
    return sorted(findings.values(), key=lambda row: (
        -row["similarity"], row["signal"], row["family_id_a"], row["family_id_b"]))


def write_jsonl(path, rows):
    with path.open("x", encoding="utf-8") as file:
        for row in rows:
            file.write(json.dumps(row, ensure_ascii=False) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inventory", type=Path, default=INVENTORY)
    parser.add_argument("--out-dir", type=Path, required=True)
    args = parser.parse_args()
    inventory = sorted(load_jsonl(args.inventory), key=lambda row: row["task_id"])
    refs_by_line = load_jsonl(DATASET)
    ids = {row["task_id"] for row in inventory}
    if len(ids) != len(inventory) or len(refs_by_line) != len(inventory):
        raise ValueError("ID duplicati o conteggi incompatibili")
    refs = {row["task_id"]: refs_by_line[row["dataset_line"] - 1] for row in inventory}
    for task, row in refs.items():
        if task != row["task_id"]:
            raise ValueError(f"Provenienza incompatibile: {task}")

    families = Families(sorted(ids))
    seen = {}
    missing_parents = []
    for row in inventory:
        task = row["task_id"]
        parent = row["origins"][0]["variant_of"]
        if parent in ids:
            families.link(task, parent, "variante dichiarata")
        elif parent is not None:
            missing_parents.append({"task_id": task, "parent": parent})
        for signal in signals(row):
            first = seen.setdefault(signal, task)
            families.link(first, task, signal[0])
    initial_family = {task: f"F-{families.find(task)}" for task in sorted(ids)}
    reviews = load_jsonl(REVIEW)
    required = candidate_pairs(inventory, refs, initial_family)
    reviewed_candidates = [
        {key: value for key, value in row.items() if key not in {"decision", "reason"}}
        for row in reviews
    ]
    if reviewed_candidates != required:
        raise ValueError("Le coppie revisionate devono corrispondere alla scansione iniziale")
    for row in reviews:
        if row["decision"] == "unisci":
            families.link(row["task_id_a"], row["task_id_b"], "revisione specifiche")
        elif row["decision"] != "mantieni_distinte":
            raise ValueError(f"Decisione sconosciuta: {row['decision']}")
    for row in reviews:
        if (row["decision"] == "mantieni_distinte"
                and families.find(row["task_id_a"]) == families.find(row["task_id_b"])):
            raise ValueError(f"Unione transitiva in conflitto con la revisione: {row['task_id_a']}")

    family_of = {task: f"F-{families.find(task)}" for task in sorted(ids)}
    mapped = [{**row, "family_id": family_of[row["task_id"]]} for row in inventory]
    for row in mapped:
        if row["split"] is not None:
            raise ValueError("L'inventario iniziale deve avere split vuoti")
        for signal in signals(row):
            if family_of[seen[signal]] != row["family_id"]:
                raise AssertionError(f"Vincolo non soddisfatto: {signal[0]}")
        parent = row["origins"][0]["variant_of"]
        if parent in ids and family_of[parent] != row["family_id"]:
            raise AssertionError(f"Variante separata: {row['task_id']}")

    remaining = candidate_pairs(inventory, refs, family_of)
    reviewed_separate = {
        frozenset((family_of[row["task_id_a"]], family_of[row["task_id_b"]]))
        for row in reviews if row["decision"] == "mantieni_distinte"
    }
    pending = [row for row in remaining
               if frozenset((row["family_id_a"], row["family_id_b"])) not in reviewed_separate]
    sizes = Counter(family_of.values())
    summary = {
        "dataset_sha256": hashlib.sha256(DATASET.read_bytes()).hexdigest(),
        "inventory_sha256": hashlib.sha256(args.inventory.read_bytes()).hexdigest(),
        "rows": len(mapped), "families": len(sizes),
        "singletons": sum(size == 1 for size in sizes.values()),
        "largest_families": dict(sizes.most_common(10)),
        "merge_links_by_reason": dict(Counter(link["reason"] for link in families.links)),
        "checked_normalized_bodies": len({row["normalized_completion_sha256"] for row in mapped}),
        "unassigned_splits": len(mapped),
        "missing_source_variants": missing_parents,
        "reviewed_pairs": dict(Counter(row["decision"] for row in reviews)),
        "initial_family_count": len(set(initial_family.values())),
        "review_pairs": len(pending),
        "review_pairs_by_signal": dict(Counter(row["signal"] for row in pending)),
        "input_tokens": sum(row["input_tokens"] for row in mapped),
        "assistant_targets": sum(row["assistant_targets"] for row in mapped),
    }
    args.out_dir.mkdir()
    write_jsonl(args.out_dir / "famiglie.jsonl", mapped)
    write_jsonl(args.out_dir / "collegamenti.jsonl", families.links)
    write_jsonl(args.out_dir / "coppie-da-rivedere.jsonl", pending)
    (args.out_dir / "riepilogo.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
