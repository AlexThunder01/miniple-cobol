"""Verify a MiniPLE COBOL clone without a GPU or extra Python dependencies."""

import argparse
import hashlib
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UPSTREAM = ROOT / "miniple-challenge"
DATA = ROOT / "dati/preparazione/v2"
DEV = DATA.parent / "sviluppo-v2.1"
# More cases for the tasks in DEV. The prompts are the ones in DEV.
DEV_CASES = DATA.parent / "sviluppo-v2.2"
TEST = ROOT / "dati/test-finale/v2"
TEST_V3 = ROOT / "dati/test-finale/v3"


def verify_files(root, files):
    for name, expected in files.items():
        path = root / name
        with path.open("rb") as source:
            actual = hashlib.file_digest(source, "sha256").hexdigest()
        if actual != expected:
            raise ValueError(f"Unexpected SHA-256 for {path.relative_to(ROOT)}")


def checksums(path):
    return {
        name: digest
        for line in path.read_text(encoding="utf-8").splitlines()
        for digest, name in [line.split("  ", 1)]
    }


def git_revision(directory, ref):
    return subprocess.check_output(
        ["git", "-C", str(directory), "rev-parse", "--verify", ref], text=True
    ).strip()


def verify_training_v33():
    folder = DATA.parent / "v3.3"
    verify_files(folder, checksums(folder / "SHA256SUMS"))
    manifest = json.loads((folder / "riepilogo.json").read_text())
    verify_files(ROOT, manifest["inputs_sha256"])
    with (folder / "train.jsonl").open(encoding="utf-8") as file:
        rows = [json.loads(line) for line in file]
    tasks = {row["task_id"] for row in rows}
    families = {row["family_id"] for row in rows}
    domains = {(row["family_id"], row["domain"]) for row in rows}
    if len(tasks) != len(rows) or len(rows) != manifest["train_rows"]:
        raise ValueError("Missing or repeated V3.3 training IDs")
    if len(domains) != len(families) or len(families) != manifest["families"]:
        raise ValueError("Inconsistent V3.3 family assignments")
    for field in ("domain", "logic_category"):
        if Counter(row[field] for row in rows) != manifest[f"rows_by_{field}"]:
            raise ValueError(f"Incorrect V3.3 counts for {field}")
    for field in ("input_tokens", "assistant_targets"):
        if sum(row[field] for row in rows) != manifest[field]:
            raise ValueError(f"Incorrect V3.3 total for {field}")
    print(
        f"Verified training V3.3 with {len(rows)} tasks in {len(families)} families",
        flush=True,
    )


def verify_dev_cases():
    verify_files(DEV, checksums(DEV / "SHA256SUMS"))
    manifest = json.loads((DEV / "riepilogo.json").read_text())
    verify_files(ROOT, manifest["inputs_sha256"])
    with (DEV / "dev.jsonl").open(encoding="utf-8") as file:
        expected = [json.loads(line)["task_id"] for line in file]
    path = DEV / "casi.jsonl"
    with path.open(encoding="utf-8") as file:
        fixtures = [json.loads(line) for line in file]
    if [row["task_id"] for row in fixtures] != expected:
        raise ValueError("Functional cases do not match the development tasks")
    case_ids = set()
    for row in fixtures:
        if len(row["cases"]) < 2:
            raise ValueError(
                f"Expected at least two development cases for {row['task_id']}"
            )
        for case in row["cases"]:
            case_id = case["case_id"]
            if case_id in case_ids or not case_id.startswith(row["task_id"] + "-"):
                raise ValueError(f"Invalid development case ID: {case_id}")
            case_ids.add(case_id)
    print(
        f"Matched {len(case_ids)} development cases across {len(fixtures)} tasks",
        flush=True,
    )


def verify_more_dev_cases():
    """Check that v2.2 keeps the v2.1 cases of each task and adds new ones."""
    verify_files(DEV_CASES, checksums(DEV_CASES / "SHA256SUMS"))
    manifest = json.loads((DEV_CASES / "riepilogo.json").read_text(encoding="utf-8"))
    verify_files(ROOT, manifest["inputs_sha256"])
    with (DEV / "casi.jsonl").open(encoding="utf-8") as file:
        old = [json.loads(line) for line in file]
    with (DEV_CASES / "casi.jsonl").open(encoding="utf-8") as file:
        new = [json.loads(line) for line in file]
    for before, after in zip(old, new, strict=True):
        known = len(before["cases"])
        if {**after, "cases": after["cases"][:known]} != before:
            raise ValueError(f"Changed v2.1 case in {before['task_id']}")
        ids = [case["case_id"] for case in after["cases"]]
        if len(set(ids)) != len(ids) or len(ids) < manifest["min_cases"]:
            raise ValueError(f"Missing or repeated case in {before['task_id']}")
    total = sum(len(row["cases"]) for row in new)
    if total != manifest["cases"]:
        raise ValueError("Incorrect number of development v2.2 cases")
    print(f"Matched {total} development v2.2 cases across {len(new)} tasks", flush=True)


def verify_final_v3():
    """Check the frozen test, its sources, and the scripts that hold its rules."""
    verify_files(TEST_V3, checksums(TEST_V3 / "SHA256SUMS"))
    manifest = json.loads((TEST_V3 / "manifest-v3.json").read_text(encoding="utf-8"))
    verify_files(ROOT, manifest["inputs_sha256"])
    verify_files(ROOT, manifest["rules_sha256"])
    print(
        f"Verified final test V3 with {manifest['exercises']} tasks, "
        f"{manifest['hidden_cases']} hidden cases, and its scoring rules",
        flush=True,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--checkpoint", action="store_true", help="Also verify the 50B checkpoint"
    )
    args = parser.parse_args()
    if not (UPSTREAM / "scripts/check_starter.py").is_file():
        parser.error(
            "Initialize the submodule with git submodule update --init --recursive."
        )
    try:
        expected = git_revision(ROOT, "HEAD:miniple-challenge")
        revision = git_revision(UPSTREAM, "HEAD")
        if revision != expected:
            raise ValueError(
                f"MiniPLE is at {revision}, but this project requires {expected}."
            )
        print(f"Verified MiniPLE at commit {revision}", flush=True)

        verify_files(DATA, checksums(DATA / "SHA256SUMS"))
        verify_training_v33()
        verify_files(TEST, checksums(TEST / "SHA256SUMS"))
        manifest = json.loads((TEST / "manifest-v2.json").read_text(encoding="utf-8"))
        verify_files(ROOT, manifest["inputs_sha256"])
        print("Verified training, development, and final test checksums", flush=True)
        verify_final_v3()
        verify_dev_cases()
        verify_more_dev_cases()

        subprocess.run(
            [sys.executable, "scripts/check_starter.py"], cwd=UPSTREAM, check=True
        )
        subprocess.run(
            [
                sys.executable,
                "scripts/verify_artifacts.py",
                "--checkpoints",
                "50b" if args.checkpoint else "none",
            ],
            cwd=UPSTREAM,
            check=True,
        )
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"Verification failed: {error}\n")


if __name__ == "__main__":
    main()
