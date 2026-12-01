"""
Assembla e valida il dataset SFT in formato COBOLEval da programs.PROGRAMS.

Per ogni voce:
  1. build_skeleton(spec)         → skeleton COBOLEval (prompt)
  2. assemble(skeleton, compl.)   → programma intero
  3. compile_ok()                 → scarta se non compila (cobc -w -fixed -c)
  4. DecontamGuard.check()        → scarta se collide con COBOLEval
  5. emette riga SFT in out/sft_coboleval.jsonl

Schema SFT (compatibile con extract_code di decontaminate_coboleval.py: il
blocco ```cobol nel messaggio assistant contiene il PROGRAM-ID):
  {
    "source": "claude_authored_coboleval",
    "task_id": "<PROGRAM-ID>",
    "entry_point": "<entry_point>",
    "domain": "<dominio>",
    "messages": [
      {"role": "user",      "content": <skeleton/prompt COBOLEval>},
      {"role": "assistant", "content": "```cobol\\n<programma intero>\\n```"}
    ],
    "completion": "<solo la parte dopo WORKING-STORAGE SECTION.>",
    "full_program": "<programma intero, ordine skeleton>"
  }

Uso:
  python3 dati/build_dataset.py            # valida + scrive out/sft_coboleval.jsonl
  python3 dati/build_dataset.py --dump-cob # scrive anche i .cob in out/cob/
"""
from __future__ import annotations

import argparse
import json
import multiprocessing as mp
from pathlib import Path

from coboleval_format import assemble, build_skeleton, compile_ok, program_id
from decontam_guard import DecontamGuard
from harness import run_one
from programs import PROGRAMS
from programs_ext import EXT
from gen_strings import STRINGS
from gen_numeric_extra import NUMERIC
from gen_lists import LISTS, run_one_list
from gen_mirrors import MIRRORS
from style_variants import build_variants

try:
    from gen_idiom_variants import IDIOMS
except ImportError:          # il file arriva da un agente separato
    IDIOMS = []
try:
    from gen_compound import COMPOUND
except ImportError:
    COMPOUND = []
try:
    from gen_decimal import DECIMAL
except ImportError:
    DECIMAL = []
try:
    from gen_hard_algos import HARD
except ImportError:
    HARD = []
try:
    from gen_matrix_ops import MATRIX
except ImportError:
    MATRIX = []
try:
    from gen_records import RECORDS
except ImportError:
    RECORDS = []
try:
    from gen_text import TEXT_PROCESS
except ImportError:
    TEXT_PROCESS = []
try:
    from gen_stats import STATS
except ImportError:
    STATS = []

# Base + varianti di stile (rename deterministici, 1 per task, stesso expect).
# Cap complessivo: max 2 varianti per task (rename + idiom) → max 3 sample/task.
# I set delle ondate 2026-07-02/03 (COMPOUND/DECIMAL/HARD/MATRIX/RECORDS/
# TEXT_PROCESS/STATS) sono già diversi per costruzione (pipeline/parametri
# distinti, esempi genuinamente più lunghi) → NIENTE build_variants su di
# loro (eviterebbe di gonfiare artificialmente il conteggio con rename
# superficiali, e l'utente ha chiesto esempi genuinamente nuovi).
_TARGETED = STRINGS + NUMERIC + LISTS + MIRRORS
_WAVE2 = COMPOUND + DECIMAL + HARD + MATRIX + RECORDS + TEXT_PROCESS + STATS
PROGRAMS = PROGRAMS + EXT + _TARGETED + IDIOMS + build_variants(_TARGETED) + _WAVE2

HERE = Path(__file__).resolve().parent
OUT_DIR = HERE / "out"


def build_user_prompt(skeleton: str) -> str:
    """Il prompt utente è lo skeleton COBOLEval (contiene già le istruzioni)."""
    return (
        "Complete the following GnuCOBOL subprogram. Fill in the "
        "WORKING-STORAGE SECTION and the PROCEDURE DIVISION, store the answer "
        "in RESULT, and end with GOBACK and END PROGRAM.\n\n"
        f"```cobol\n{skeleton}\n```"
    )


_worker_guard: DecontamGuard | None = None
_worker_dump_dir: Path | None = None


def _init_worker(dump_dir: str | None) -> None:
    # DecontamGuard() qui NON clona (il main l'ha già fatto prima di aprire il
    # Pool) → ogni worker legge solo il jsonl locale, nessuna race sul git clone.
    global _worker_guard, _worker_dump_dir
    _worker_guard = DecontamGuard()
    _worker_dump_dir = Path(dump_dir) if dump_dir else None


def _process_one(spec: dict) -> tuple[str, str, dict | str]:
    pid = spec["program_id"].upper()
    skeleton = build_skeleton(spec)
    full = assemble(skeleton, spec["completion"])

    ok, err = compile_ok(full)
    if not ok:
        return "CFAIL", pid, err

    cont, reason, tid = _worker_guard.check(full)
    if cont:
        return "DECON", pid, f"{reason} vs {tid}"

    if "test" in spec:
        is_list = "OCCURS" in spec["result"]["decl"].upper()
        rok, rmsg = run_one_list(spec) if is_list else run_one(spec)
        if not rok:
            return "RFAIL", pid, rmsg

    assert program_id(full) == pid, f"program-id mismatch {pid}"
    row = {
        "source": "claude_authored_coboleval",
        "task_id": pid,
        "entry_point": spec["entry_point"],
        "domain": spec["domain"],
        "messages": [
            {"role": "user", "content": build_user_prompt(skeleton)},
            {"role": "assistant", "content": f"```cobol\n{full}```"},
        ],
        "completion": spec["completion"],
        "full_program": full,
    }
    if _worker_dump_dir:
        (_worker_dump_dir / f"{pid}.cob").write_text(full)
    return "OK", pid, row


def main(dump_cob: bool, workers: int) -> None:
    OUT_DIR.mkdir(exist_ok=True)
    # Clona/carica UNA VOLTA nel main, prima di aprire il Pool (evita race sul
    # git clone quando N worker istanziano DecontamGuard() in parallelo).
    _bootstrap = DecontamGuard()
    print(f"Decontam guard: {_bootstrap.n_problems} problemi COBOLEval caricati\n")

    cob_dir = OUT_DIR / "cob"
    if dump_cob:
        cob_dir.mkdir(exist_ok=True)

    # Dedup PID: sequenziale, in-memory, prima del parallelismo (così ogni
    # worker vede solo spec già uniche per program-id).
    seen_pids: set[str] = set()
    n_dup = 0
    unique_specs: list[dict] = []
    for spec in PROGRAMS:
        pid = spec["program_id"].upper()
        if pid in seen_pids:
            print(f"[DUP ] {pid} — program-id duplicato, salto")
            n_dup += 1
            continue
        seen_pids.add(pid)
        unique_specs.append(spec)

    print(f"Validazione parallela di {len(unique_specs)} spec su {workers} worker...\n")
    rows: list[dict] = []
    n_compile_fail = n_decontam_fail = n_runtime_fail = 0
    dump_dir_arg = str(cob_dir) if dump_cob else None
    with mp.Pool(workers, initializer=_init_worker, initargs=(dump_dir_arg,)) as pool:
        for status, pid, payload in pool.imap_unordered(_process_one, unique_specs, chunksize=4):
            if status == "CFAIL":
                print(f"[CFAIL] {pid}")
                for line in str(payload).splitlines():
                    print(f"        {line}")
                n_compile_fail += 1
            elif status == "DECON":
                print(f"[DECON] {pid} — contaminato ({payload})")
                n_decontam_fail += 1
            elif status == "RFAIL":
                print(f"[RFAIL] {pid} — {payload}")
                n_runtime_fail += 1
            else:
                rows.append(payload)
                print(f"[OK   ] {pid:18s} ({payload['domain']})")

    out_file = OUT_DIR / "sft_coboleval.jsonl"
    with open(out_file, "w") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    print("\n" + "=" * 56)
    print(f"Validi (compile+decontam+run): {len(rows)}")
    print(f"Compile fail                : {n_compile_fail}")
    print(f"Decontam fail               : {n_decontam_fail}")
    print(f"Runtime fail                : {n_runtime_fail}")
    print(f"Duplicati program-id        : {n_dup}")
    domains = sorted({r["domain"] for r in rows})
    print(f"Domini distinti             : {len(domains)}")
    print(f"Scritto                     : {out_file}")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--dump-cob", action="store_true", help="scrivi anche i .cob in out/cob/")
    p.add_argument("--workers", type=int, default=8, help="processi paralleli per il gate")
    args = p.parse_args()
    main(args.dump_cob, args.workers)