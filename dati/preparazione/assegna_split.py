"""Esporta uno split train/dev provvisorio con famiglie indivisibili."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import random

from raggruppa_famiglie import DATASET, load_jsonl, write_jsonl

MAP = Path(__file__).resolve().parent / "mappa-famiglie/famiglie.jsonl"
FIELDS = ("examples", "input_tokens", "assistant_targets")
DEFAULT_SEED = 1337
TRIALS = 512


def group_by_family(rows):
    groups = defaultdict(list)
    for row in rows:
        groups[row["family_id"]].append(row)
    if None in groups:
        raise ValueError("Mancano ID di famiglia")
    return dict(sorted(groups.items()))


def measure(rows):
    return {
        "examples": len(rows),
        "input_tokens": sum(row["input_tokens"] for row in rows),
        "assistant_targets": sum(row["assistant_targets"] for row in rows),
    }


def select_dev(groups, fraction, seed):
    if len(groups) < 2:
        raise ValueError("Servono almeno due famiglie")
    totals = measure([row for rows in groups.values() for row in rows])
    counts = {family: measure(rows) for family, rows in groups.items()}
    domains = {family: Counter(row["domain"] for row in rows) for family, rows in groups.items()}
    domain_totals = sum(domains.values(), Counter())
    desired = max(1, min(len(groups) - 1, round(len(groups) * fraction)))
    rng = random.Random(seed)

    def score(sample):
        sizes = {key: sum(counts[family][key] for family in sample) for key in FIELDS}
        size_error = sum(abs(sizes[key] / totals[key] - fraction) for key in FIELDS)
        dev_domains = sum((domains[family] for family in sample), Counter())
        domain_error = sum(abs(dev_domains[domain] - fraction * count)
                           for domain, count in domain_totals.items()) / totals["examples"]
        return size_error + domain_error

    return set(min((rng.sample(list(groups), desired) for _ in range(TRIALS)), key=score))


def check_disjoint(rows):
    for name in ("family_id", "normalized_completion_sha256", "prompt_sha256"):
        seen = {}
        for row in rows:
            previous = seen.setdefault(row[name], row["split"])
            if previous != row["split"]:
                raise ValueError(f"{name} condiviso fra train e dev: {row[name]}")


def formatted_record(row, references):
    source = references[row["dataset_line"] - 1]
    if source["task_id"] != row["task_id"]:
        raise ValueError(f"Riferimento non coerente: {row['task_id']}")
    return {
        "task_id": row["task_id"], "family_id": row["family_id"], "domain": row["domain"],
        "split": row["split"],
        "messages": [
            source["messages"][0],
            {"role": "assistant", "content": source["completion"]},
        ],
        "input_tokens": row["input_tokens"], "assistant_targets": row["assistant_targets"],
    }


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", type=Path, required=True)
    parser.add_argument("--fraction-dev", type=float, default=0.15)
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    args = parser.parse_args()
    if not 0 < args.fraction_dev < 1:
        parser.error("--fraction-dev deve essere fra 0 e 1")
    if args.out_dir.exists():
        parser.error("Indicare una nuova cartella di uscita")

    rows = load_jsonl(MAP)
    refs = load_jsonl(DATASET)
    ids = {row["task_id"] for row in rows}
    if len(ids) != len(rows) or ids != {row["task_id"] for row in refs} or len(refs) != len(rows):
        raise ValueError("Corpus e mappa differiscono")
    groups = group_by_family(rows)
    selected = select_dev(groups, args.fraction_dev, args.seed)
    assigned = [{**row, "split": "dev" if row["family_id"] in selected else "train"} for row in rows]
    check_disjoint(assigned)
    splits = {name: [row for row in assigned if row["split"] == name] for name in ("train", "dev")}
    args.out_dir.mkdir()
    write_jsonl(args.out_dir / "manifest.jsonl", assigned)
    report = {
        "status": "provvisorio_da_controllare_con_test_finale",
        "seed": args.seed, "target_fraction_dev": args.fraction_dev, "candidates": TRIALS,
        "corpus_sha256": sha(DATASET), "family_map_sha256": sha(MAP),
        "manifest_sha256": sha(args.out_dir / "manifest.jsonl"),
        "splits": {},
    }
    for name, split in splits.items():
        path = args.out_dir / f"{name}.jsonl"
        write_jsonl(path, (formatted_record(row, refs) for row in split))
        report["splits"][name] = {
            **measure(split), "families": len({row["family_id"] for row in split}),
            "examples_by_domain": dict(sorted(Counter(row["domain"] for row in split).items())),
            "sha256": sha(path),
        }
    (args.out_dir / "riepilogo.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n")
    for name, split in report["splits"].items():
        print(name, *(f"{field}={split[field]}" for field in ("families", *FIELDS)))


if __name__ == "__main__":
    main()
