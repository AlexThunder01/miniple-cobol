"""
Regressione di correttezza *runtime* su TUTTI i programmi di programs.PROGRAMS.

Per ogni programma con un campo `test`, l'harness genera un CALLER, esegue e
confronta RESULT col valore atteso (lo stesso degli esempi >>> nelle docstring).
Esce con codice != 0 se un caso fallisce → usabile in CI.

Uso:  python3 dati/runtime_test.py
"""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path

from harness import run_one
from programs import PROGRAMS


def main() -> int:
    d = Path(tempfile.mkdtemp(prefix="cobol_rt_"))
    n_ok = n_fail = n_skip = 0
    for spec in PROGRAMS:
        pid = spec["program_id"]
        if "test" not in spec:
            print(f"[SKIP] {pid}")
            n_skip += 1
            continue
        ok, msg = run_one(spec, d)
        if ok:
            n_ok += 1
        else:
            n_fail += 1
            print(f"[FAIL] {pid:22s} {msg}")
    print(f"\n{n_ok} pass, {n_fail} fail, {n_skip} skip su {len(PROGRAMS)} programmi")
    return 1 if n_fail else 0


if __name__ == "__main__":
    sys.exit(main())
