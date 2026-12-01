#!/usr/bin/env python3
"""
Prototipo di validazione per le 4 nuove categorie.
Testa UN archetipo da ogni categoria prima di scalare.
"""
from gen_records import (
    _mk_merge_tables, _mk_dedup_by_key, _mk_multi_condition, _mk_rank_by_value
)
from gen_lists import run_one_list

def test_merge():
    print("\n[TEST] MERGE-KEY prototipo...")
    keys1 = [10, 20, 30]
    values1 = [100, 200, 300]
    keys2 = [20, 40]
    values2 = [150, 500]

    spec = _mk_merge_tables("REC2-MERGE-PROTO", keys1, values1, keys2, values2)
    print(f"  Expect: {spec['test']['expect']}")

    ok, msg = run_one_list(spec)
    print(f"  Result: {'PASS' if ok else 'FAIL'} - {msg}")
    return ok

def test_dedup():
    print("\n[TEST] DEDUP-KEY prototipo...")
    keys = [1, 2, 1, 3, 2, 3, 1]
    values = [10, 20, 15, 30, 25, 35, 12]

    spec = _mk_dedup_by_key("REC2-DEDUP-PROTO", keys, values)
    print(f"  Expect: {spec['test']['expect']}")

    ok, msg = run_one_list(spec)
    print(f"  Result: {'PASS' if ok else 'FAIL'} - {msg}")
    return ok

def test_multi_cond():
    print("\n[TEST] MULTI-COND prototipo...")
    keys = [1, 2, 3, 4, 5]
    values = [50, 75, 120, 150, 200]
    threshold1 = 60
    threshold2 = 160

    spec = _mk_multi_condition("REC2-MULTI-PROTO", keys, values, threshold1, threshold2)
    print(f"  Expect: {spec['test']['expect']}")

    ok, msg = run_one_list(spec)
    print(f"  Result: {'PASS' if ok else 'FAIL'} - {msg}")
    return ok

def test_rank():
    print("\n[TEST] RANK prototipo...")
    keys = [10, 20, 30, 40, 50]
    values = [100, 300, 150, 200, 250]

    spec = _mk_rank_by_value("REC2-RANK-PROTO", keys, values)
    print(f"  Expect: {spec['test']['expect']}")

    ok, msg = run_one_list(spec)
    print(f"  Result: {'PASS' if ok else 'FAIL'} - {msg}")
    return ok

if __name__ == "__main__":
    results = []
    results.append(("MERGE", test_merge()))
    results.append(("DEDUP", test_dedup()))
    results.append(("MULTI-COND", test_multi_cond()))
    results.append(("RANK", test_rank()))

    print("\n" + "="*50)
    print("[RESULTS]")
    for cat, ok in results:
        print(f"  {cat}: {'✓ PASS' if ok else '✗ FAIL'}")

    all_pass = all(ok for _, ok in results)
    print(f"\nOverall: {'✓ ALL PASS' if all_pass else '✗ SOME FAILED'}")
