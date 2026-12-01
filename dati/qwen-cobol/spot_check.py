#!/usr/bin/env python3
"""
Spot-check indipendente: carica 25 record casuali dalla cache validata
e rivaldida con run_one_list direttamente.
"""
import json
import random
from pathlib import Path
from gen_lists import run_one_list

def main():
    cache_file = Path(__file__).parent / "gen_records_validated_cache.json"
    if not cache_file.exists():
        print("[ERROR] Cache not found!")
        return

    records = json.loads(cache_file.read_text())
    print(f"[SPOT-CHECK] Loaded {len(records)} validated records from cache")

    # Campiona 25 record casuali
    sample_size = min(25, len(records))
    sample = random.sample(records, sample_size)

    print(f"[SPOT-CHECK] Validating {sample_size} random records...")
    print()

    passed = 0
    failed_pids = []

    for i, spec in enumerate(sample, 1):
        pid = spec["program_id"]
        is_list = "OCCURS" in spec["result"]["decl"].upper()

        if is_list:
            ok, msg = run_one_list(spec)
        else:
            # Scalare: usa run_one
            from harness import run_one
            ok, msg = run_one(spec)

        status = "✓ PASS" if ok else "✗ FAIL"
        print(f"  {i:2d}. {pid:30s}: {status}")

        if ok:
            passed += 1
        else:
            failed_pids.append(pid)

    print()
    print("="*60)
    print(f"[SPOT-CHECK] Result: {passed}/{sample_size} PASS")
    if failed_pids:
        print(f"[SPOT-CHECK] Failed: {', '.join(failed_pids)}")
    print("="*60)

if __name__ == "__main__":
    main()
