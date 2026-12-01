"""Quick summary di gen_mirrors.py per categoria."""

categories = {
    "Doppio loop / Confronto coppie": [
        "MIR-PAIR-SUM-K", "MIR-PAIR-PROD-MAX", "MIR-ADJACENT-EQUAL",
        "MIR-HAS-DUPLICATE", "MIR-COUNT-INVERSIONS", "MIR-PAIR-DIFF-K",
        "MIR-CLOSEST-PAIR", "MIR-ALL-PAIRS-UNIQUE", "MIR-ANY-DUPLICATE"
    ],
    "Sliding window": [
        "MIR-MAX-SUM-WINDOW", "MIR-MIN-IN-WINDOWS", "MIR-COUNT-WINDOWS-ABOVE",
        "MIR-LONGEST-POS-WINDOW"
    ],
    "Edge-case espliciti": [
        "MIR-SAFE-DIVIDE", "MIR-SAFE-AVG", "MIR-SAFE-MAX",
        "MIR-FIRST-OR-DEFAULT", "MIR-LAST-OR-ZERO", "MIR-SUM-OVER-COUNT",
        "MIR-SAFE-MIN", "MIR-SUM-SAFE", "MIR-PRODUCT-SAFE"
    ],
    "Parsing / Tokenizzazione": [
        "MIR-COUNT-TOKENS-SPACE", "MIR-SUM-NUMS-SPACE", "MIR-MAX-NUM-SPACE",
        "MIR-COUNT-CHAR-FREQ", "MIR-DIGIT-COUNT"
    ],
    "Logica booleana composta": [
        "MIR-ALL-POSITIVE", "MIR-ANY-NEGATIVE", "MIR-EXACTLY-ONE-ZERO",
        "MIR-MAJORITY-POSITIVE", "MIR-ALL-SAME-SIGN", "MIR-ALL-EVEN"
    ],
    "Riduzione / Aggregazione": [
        "MIR-COUNT-POS-NEG", "MIR-COUNT-IN-RANGE", "MIR-FIRST-INDEX-ABOVE",
        "MIR-COUNT-EQUAL-VALUE", "MIR-RANGE-DIFF", "MIR-COUNT-NOT-EQUAL"
    ],
    "Range / Subarray": [
        "MIR-SUM-RANGE", "MIR-COUNT-BETWEEN"
    ],
    "Operazioni cumulative e differenze": [
        "MIR-MULTIPLY-CUMULATIVE", "MIR-CUMULATIVE-SUM", "MIR-CONSECUTIVE-DIFF"
    ],
    "Trasformazioni elemento-wise": [
        "MIR-SQUARE-POSITIVES", "MIR-MOD-EACH"
    ],
    "Operazioni scalari base": [
        "MIR-MIN-TWO", "MIR-MAX-THREE", "MIR-ABSOLUTE-VALUE", "MIR-SIGN-OF-VALUE"
    ]
}

total_by_cat = {}
total_overall = 0

for cat, items in categories.items():
    count = len(items)
    total_by_cat[cat] = count
    total_overall += count
    print(f"\n{cat}: {count}")
    for item in items:
        print(f"  - {item}")

print(f"\n{'='*70}")
print(f"TOTALE: {total_overall} archetipi")
print(f"{'='*70}")
