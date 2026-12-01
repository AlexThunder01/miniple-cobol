"""
Decontam guard in-pipeline contro COBOLEval (HumanEval tradotto in COBOL).

Replica i tre segnali di scripts/decontaminate_coboleval.py, ma come *guard*
riusabile: dato un programma generato, dice se è contaminato PRIMA di salvarlo.

Segnali:
  1. PROGRAM-ID combacia con un program-id COBOLEval (o variante -CALL)
  2. un entry_point COBOLEval (>6 char) appare come token nel codice
  3. Jaccard di 5-grammi col prompt COBOLEval >= 0.55 (copia strutturale)

Clona COBOLEval (commit pinnato) in cache se assente.
"""
from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

COBOLEVAL_REPO = "https://github.com/BloopAI/COBOLEval.git"
COBOLEVAL_COMMIT = "0bb96c3114bb2bb28e221e9d6000614781f8609d"
DEFAULT_DIR = "/tmp/coboleval_decontam"
JACCARD_THRESHOLD = 0.55


def _tokens(text: str) -> set[str]:
    return set(re.findall(r"[A-Za-z0-9-]+", text.upper()))


def _ngrams(text: str, n: int = 5) -> set[str]:
    toks = re.findall(r"[A-Za-z0-9-]+", text.upper())
    return {" ".join(toks[i:i + n]) for i in range(len(toks) - n + 1)}


def _program_id(code: str) -> str | None:
    m = re.search(r"PROGRAM-ID\.\s+([A-Za-z0-9-]+)", code, re.IGNORECASE)
    return m.group(1).upper().rstrip(".") if m else None


def _jaccard(a: set, b: set) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


class DecontamGuard:
    def __init__(self, coboleval_dir: str = DEFAULT_DIR,
                 jaccard_threshold: float = JACCARD_THRESHOLD):
        self.threshold = jaccard_threshold
        problems = self._load(coboleval_dir)
        self.ce_pids: dict[str, str] = {}
        self.ce_entrypoints: dict[str, str] = {}
        self.ce_ngrams: list[tuple[str, set]] = []
        for p in problems:
            pid = _program_id(p["prompt"])
            if pid:
                self.ce_pids[pid] = p["task_id"]
                self.ce_pids[pid + "-CALL"] = p["task_id"]
            ep = p["entry_point"].upper().replace("_", "-")
            self.ce_entrypoints[ep] = p["task_id"]
            self.ce_ngrams.append((p["task_id"], _ngrams(p["prompt"], 5)))
        self.n_problems = len(problems)

    @staticmethod
    def _load(coboleval_dir: str) -> list[dict]:
        d = Path(coboleval_dir)
        if not d.exists():
            subprocess.run(["git", "clone", "--quiet", COBOLEVAL_REPO, str(d)], check=True)
            subprocess.run(["git", "checkout", "--quiet", COBOLEVAL_COMMIT],
                           cwd=str(d), check=True)
        jsonl = d / "data" / "CobolEval.jsonl"
        return [json.loads(l) for l in open(jsonl) if l.strip()]

    def check(self, code: str) -> tuple[bool, str | None, str | None]:
        """Ritorna (contaminato, motivo, task_id). motivo/task_id None se pulito."""
        pid = _program_id(code)
        if pid and pid in self.ce_pids:
            return True, "PROGRAM-ID", self.ce_pids[pid]

        code_toks = _tokens(code)
        for ep, tid in self.ce_entrypoints.items():
            if len(ep) > 6 and ep in code_toks:
                return True, "entry_point", tid

        cg = _ngrams(code, 5)
        best, best_tid = 0.0, None
        for tid, pg in self.ce_ngrams:
            j = _jaccard(cg, pg)
            if j > best:
                best, best_tid = j, tid
        if best >= self.threshold:
            return True, f"ngram:{best:.2f}", best_tid
        return False, None, None


if __name__ == "__main__":
    g = DecontamGuard()
    print(f"COBOLEval caricato: {g.n_problems} problemi, {len(g.ce_pids)} program-id")
    # Sanity: il primo prompt COBOLEval deve risultare contaminato
    probs = DecontamGuard._load(DEFAULT_DIR)
    cont, reason, tid = g.check(probs[0]["prompt"])
    print(f"self-check su prompt COBOLEval[0]: contaminato={cont} reason={reason} task={tid}")