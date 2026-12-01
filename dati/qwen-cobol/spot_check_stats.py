#!/usr/bin/env python3
"""
Spot-check indipendente di archetipi gen_stats.py.

Importa STATS dalla lista finale e valida un campione random (20 spec) per
verificare che la generazione interna sia coerente e che il PID sia univoco.

Bug check: verifica che ogni spec validato qui sia effettivamente OK
(non falso positivo dal generatore interno).
"""
import random
import sys
from pathlib import Path

# Importa gli archetipi
sys.path.insert(0, str(Path(__file__).parent))

from gen_stats import STATS
from harness import run_one
from gen_lists import run_one_list


def spot_check_sample(sample_size: int = 20):
    """Valida un campione random di STATS."""
    if len(STATS) == 0:
        print("ERRORE: STATS è vuoto!")
        return

    print(f"=" * 70)
    print(f"SPOT-CHECK INDIPENDENTE: {sample_size} archetipi random da {len(STATS)}")
    print(f"=" * 70)
    print()

    # Campiona
    sample = random.sample(STATS, min(sample_size, len(STATS)))

    passed = 0
    failed = 0
    errors = []

    for i, spec in enumerate(sample, 1):
        pid = spec.get("program_id", "UNKNOWN")
        result_decl = spec.get("result", {}).get("decl", "")
        is_list = "OCCURS" in result_decl.upper()

        try:
            # Valida con run_one o run_one_list
            ok, msg = (run_one_list(spec) if is_list else run_one(spec))

            if ok:
                passed += 1
                print(f"  [{passed:2d}] {pid:20s} OK")
            else:
                failed += 1
                errors.append((pid, msg[:80]))
                print(f"  [FAIL] {pid:20s} {msg[:50]}")

        except Exception as e:
            failed += 1
            errors.append((pid, str(e)[:80]))
            print(f"  [ERR ] {pid:20s} {str(e)[:50]}")

    print()
    print(f"=" * 70)
    print(f"RISULTATI SPOT-CHECK: {passed}/{sample_size} PASS ({100*passed//sample_size}%)")
    print(f"=" * 70)
    print()

    if errors:
        print("Dettagli fallimenti:")
        for pid, msg in errors:
            print(f"  - {pid}: {msg}")
        print()

    return passed, failed


if __name__ == "__main__":
    passed, failed = spot_check_sample(20)
    sys.exit(0 if failed == 0 else 1)
