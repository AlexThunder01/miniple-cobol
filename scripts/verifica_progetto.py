"""Verifica un clone MiniPLE COBOL senza GPU o dipendenze Python aggiuntive."""

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
UPSTREAM = ROOT / "miniple-challenge"
DATA = ROOT / "dati/preparazione/v2"
TEST = ROOT / "dati/test-finale/v2"


def verify_files(root, files):
    for name, expected in files.items():
        path = root / name
        with path.open("rb") as source:
            actual = hashlib.file_digest(source, "sha256").hexdigest()
        if actual != expected:
            raise ValueError(f"SHA-256 inatteso per {path.relative_to(ROOT)}")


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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--checkpoint", action="store_true", help="Verifica anche il checkpoint 50B"
    )
    args = parser.parse_args()
    if not (UPSTREAM / "scripts/check_starter.py").is_file():
        parser.error(
            "Inizializzare il sottoprogetto con git submodule update --init --recursive."
        )
    try:
        expected = git_revision(ROOT, "HEAD:miniple-challenge")
        revision = git_revision(UPSTREAM, "HEAD")
        if revision != expected:
            raise ValueError(
                f"MiniPLE è a {revision}, il progetto richiede {expected}."
            )
        print(f"MiniPLE verificato al commit {revision}", flush=True)

        verify_files(DATA, checksums(DATA / "SHA256SUMS"))
        verify_files(TEST, checksums(TEST / "SHA256SUMS"))
        manifest = json.loads((TEST / "manifest-v2.json").read_text(encoding="utf-8"))
        verify_files(ROOT, manifest["inputs_sha256"])
        print("Impronte di training, sviluppo e test finale verificate", flush=True)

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
        parser.exit(1, f"Verifica fallita: {error}\n")


if __name__ == "__main__":
    main()
