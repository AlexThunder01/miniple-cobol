"""Compare base and SFT results on the 50 frozen prompts."""

import argparse
import hashlib
import json
from pathlib import Path

from valuta_cobol import ROOT, rows


def successes(directory, name, ids):
    path = directory / f"{name}.jsonl"
    raw = rows(path)
    report = json.loads((directory / f"{name}.json").read_text())
    if (
        report["split"] != "finale"
        or report["generations_sha256"] != hashlib.sha256(path.read_bytes()).hexdigest()
        or [item["task_id"] for item in report["exercises"]] != ids
    ):
        raise ValueError(f"{name}: scores and generations do not match")
    if not raw:
        raise ValueError(f"{name}: missing generation settings")
    fields = (
        "prompts_sha256",
        "device",
        "torch",
        "max_new_tokens",
        "decoding",
        "dtype",
        "generator_sha256",
        "chat_sha256",
        "miniple_revision",
        "stopping",
        "few_shot",
        "few_shot_format",
    )
    # Older generators did not record the last three fields.
    conditions = {tuple(r.get(k) for k in fields) for r in raw}
    checkpoints = {row["checkpoint_sha256"] for row in raw}
    if len(conditions) != 1 or len(checkpoints) != 1:
        raise ValueError(
            f"{name}: multiple generation settings or checkpoints in one file"
        )
    return (
        {e["task_id"] for e in report["exercises"] if e["passed"]},
        conditions.pop(),
        (report["compiler"], report["scorer_sha256"]),
        checkpoints.pop(),
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dir", required=True, type=Path)
    parser.add_argument("--sft", choices=["famiglie", "righe"], required=True)
    args = parser.parse_args()
    prompt_file = ROOT / "dati/test-finale/v2/prompt.jsonl"
    ids = [row["task_id"] for row in rows(prompt_file)]
    base, first, compiler, base_sha = successes(args.dir, "base", ids)
    tuned, second, other, tuned_sha = successes(args.dir, args.sft, ids)
    if (
        first != second
        or compiler != other
        or first[0] != hashlib.sha256(prompt_file.read_bytes()).hexdigest()
    ):
        parser.error("Comparison settings or prompt hashes differ")
    manifest = json.loads(
        (ROOT / "miniple-challenge/baselines/manifest.json").read_text()
    )
    if base_sha != manifest["50b/final_l3_mix.pt"]["sha256"] or base_sha == tuned_sha:
        parser.error("Unexpected base or SFT checkpoint")
    print(
        json.dumps(
            dict(
                total=len(ids),
                base=len(base),
                sft=len(tuned),
                delta_pp=100 * (len(tuned) - len(base)) / len(ids),
                guadagni=sorted(tuned - base),
                perdite=sorted(base - tuned),
            ),
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
