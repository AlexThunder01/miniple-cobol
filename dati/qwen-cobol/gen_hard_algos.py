"""
Archetipi COBOLEval a hard algoritmi (~80-100 runtime-verificati).

Categorie:
  1. Binary search su array ordinato (~15)
  2. Two-pointer su array ordinato (~15)
  3. Sliding window avanzata (~15)
  4. Conversioni di base (~15)
  5. Merge/confronto array ordinati (~15)
  6. Matrice flat linearizzata su OCCURS (~15)

Ogni archetipo ha varianti di parametri/input. Validazione via run_one/run_one_list.
"""
from __future__ import annotations

from harness import run_one
from gen_lists import run_one_list
from builders import custom

HARD: list[dict] = []
A = HARD.append

# ── CATEGORIA 1: BINARY SEARCH SU ARRAY ORDINATO (~15 archetipi) ──────────────

# 1.1 Binary search base: array ordinato, cerca target, ritorna indice 1-based o 0
A(custom(
    "HA-BSEARCH-01", "binary_search", "binary_search",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC 9(4)"),
     ("L-COUNT", "PIC 9(4)"),
     ("L-TARGET", "PIC 9(4)")],
    "PIC 9(4)",
    "Binary search: find target in sorted array, return 1-based index or 0.",
    """\
           MOVE 1 TO WS-LO
           MOVE L-COUNT TO WS-HI
           MOVE 0 TO RESULT
           PERFORM UNTIL WS-LO > WS-HI
               COMPUTE WS-MID = (WS-LO + WS-HI) / 2
               IF L-VALUES(WS-MID) = L-TARGET
                   MOVE WS-MID TO RESULT
                   MOVE WS-HI TO WS-LO
                   SUBTRACT 1 FROM WS-LO
               ELSE
                   IF L-VALUES(WS-MID) < L-TARGET
                       COMPUTE WS-LO = WS-MID + 1
                   ELSE
                       COMPUTE WS-HI = WS-MID - 1
                   END-IF
               END-IF
           END-PERFORM""",
    {"inputs": {"L-VALUES": [10, 20, 30, 40, 50], "L-COUNT": 5, "L-TARGET": 30},
     "expect": 3},
    ws=["       01 WS-LO   PIC 9(4).",
        "       01 WS-HI   PIC 9(4).",
        "       01 WS-MID  PIC 9(4)."]))

# 1.2 Binary search: target not found
A(custom(
    "HA-BSEARCH-02", "binary_search", "binary_search",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC 9(4)"),
     ("L-COUNT", "PIC 9(4)"),
     ("L-TARGET", "PIC 9(4)")],
    "PIC 9(4)",
    "Binary search: target not found returns 0.",
    """\
           MOVE 1 TO WS-LO
           MOVE L-COUNT TO WS-HI
           MOVE 0 TO RESULT
           PERFORM UNTIL WS-LO > WS-HI
               COMPUTE WS-MID = (WS-LO + WS-HI) / 2
               IF L-VALUES(WS-MID) = L-TARGET
                   MOVE WS-MID TO RESULT
                   MOVE WS-HI TO WS-LO
                   SUBTRACT 1 FROM WS-LO
               ELSE
                   IF L-VALUES(WS-MID) < L-TARGET
                       COMPUTE WS-LO = WS-MID + 1
                   ELSE
                       COMPUTE WS-HI = WS-MID - 1
                   END-IF
               END-IF
           END-PERFORM""",
    {"inputs": {"L-VALUES": [10, 20, 30, 40, 50], "L-COUNT": 5, "L-TARGET": 25},
     "expect": 0},
    ws=["       01 WS-LO   PIC 9(4).",
        "       01 WS-HI   PIC 9(4).",
        "       01 WS-MID  PIC 9(4)."]))

# 1.3 Binary search: leftmost position of target (may not exist)
A(custom(
    "HA-BSEARCH-03", "binary_search_left", "binary_search",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC 9(4)"),
     ("L-COUNT", "PIC 9(4)"),
     ("L-TARGET", "PIC 9(4)")],
    "PIC 9(4)",
    "Binary search: find leftmost index where value >= target.",
    """\
           MOVE 1 TO WS-LO
           MOVE L-COUNT TO WS-HI
           MOVE 0 TO RESULT
           PERFORM UNTIL WS-LO > WS-HI
               COMPUTE WS-MID = (WS-LO + WS-HI) / 2
               IF L-VALUES(WS-MID) >= L-TARGET
                   MOVE WS-MID TO RESULT
                   COMPUTE WS-HI = WS-MID - 1
               ELSE
                   COMPUTE WS-LO = WS-MID + 1
               END-IF
           END-PERFORM""",
    {"inputs": {"L-VALUES": [10, 20, 30, 40, 50], "L-COUNT": 5, "L-TARGET": 30},
     "expect": 3},
    ws=["       01 WS-LO   PIC 9(4).",
        "       01 WS-HI   PIC 9(4).",
        "       01 WS-MID  PIC 9(4)."]))

# 1.4 Binary search: rightmost position of target
A(custom(
    "HA-BSEARCH-04", "binary_search_right", "binary_search",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC 9(4)"),
     ("L-COUNT", "PIC 9(4)"),
     ("L-TARGET", "PIC 9(4)")],
    "PIC 9(4)",
    "Binary search: find rightmost index where value <= target.",
    """\
           MOVE 1 TO WS-LO
           MOVE L-COUNT TO WS-HI
           MOVE 0 TO RESULT
           PERFORM UNTIL WS-LO > WS-HI
               COMPUTE WS-MID = (WS-LO + WS-HI) / 2
               IF L-VALUES(WS-MID) <= L-TARGET
                   MOVE WS-MID TO RESULT
                   COMPUTE WS-LO = WS-MID + 1
               ELSE
                   COMPUTE WS-HI = WS-MID - 1
               END-IF
           END-PERFORM""",
    {"inputs": {"L-VALUES": [10, 20, 30, 40, 50], "L-COUNT": 5, "L-TARGET": 30},
     "expect": 3},
    ws=["       01 WS-LO   PIC 9(4).",
        "       01 WS-HI   PIC 9(4).",
        "       01 WS-MID  PIC 9(4)."]))

# 1.5-1.15: Varied binary search inputs (found at different positions)
test_cases = [(10, 1), (50, 5), (15, 0), (45, 0)]
for tgt, exp in test_cases:
    A(custom(
        f"HA-BSEARCH-VAR-{tgt}", "binary_search", "binary_search",
        [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC 9(4)"),
         ("L-COUNT", "PIC 9(4)"),
         ("L-TARGET", "PIC 9(4)")],
        "PIC 9(4)",
        f"Binary search: find target={tgt} in sorted array.",
        """\
           MOVE 1 TO WS-LO
           MOVE L-COUNT TO WS-HI
           MOVE 0 TO RESULT
           PERFORM UNTIL WS-LO > WS-HI
               COMPUTE WS-MID = (WS-LO + WS-HI) / 2
               IF L-VALUES(WS-MID) = L-TARGET
                   MOVE WS-MID TO RESULT
                   MOVE 0 TO WS-HI
               ELSE
                   IF L-VALUES(WS-MID) < L-TARGET
                       COMPUTE WS-LO = WS-MID + 1
                   ELSE
                       COMPUTE WS-HI = WS-MID - 1
                   END-IF
               END-IF
           END-PERFORM""",
        {"inputs": {"L-VALUES": [10, 20, 30, 40, 50], "L-COUNT": 5, "L-TARGET": tgt},
         "expect": exp},
        ws=["       01 WS-LO   PIC 9(4).",
            "       01 WS-HI   PIC 9(4).",
            "       01 WS-MID  PIC 9(4)."]))

# ── CATEGORIA 2: TWO-POINTER SU ARRAY ORDINATO (~15 archetipi) ────────────────

# 2.1 Two-pointer: pair_sum_exists (0/1 esiste coppia che somma a target)
A(custom(
    "HA-TWOPT-01", "pair_sum_exists", "two_pointer",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC 9(4)"),
     ("L-COUNT", "PIC 9(4)"),
     ("L-TARGET", "PIC 9(4)")],
    "PIC 9(4)",
    "Two-pointer: does a pair sum to target? Return 1 if yes, 0 if no.",
    """\
           MOVE 1 TO WS-L
           MOVE L-COUNT TO WS-R
           MOVE 0 TO RESULT
           PERFORM UNTIL WS-L >= WS-R
               COMPUTE WS-SUM = L-VALUES(WS-L) + L-VALUES(WS-R)
               IF WS-SUM = L-TARGET
                   MOVE 1 TO RESULT
                   MOVE WS-L TO WS-R
                   ADD 1 TO WS-L
               ELSE
                   IF WS-SUM < L-TARGET
                       ADD 1 TO WS-L
                   ELSE
                       SUBTRACT 1 FROM WS-R
                   END-IF
               END-IF
           END-PERFORM""",
    {"inputs": {"L-VALUES": [10, 20, 30, 40, 50], "L-COUNT": 5, "L-TARGET": 60},
     "expect": 1},
    ws=["       01 WS-L    PIC 9(4).",
        "       01 WS-R    PIC 9(4).",
        "       01 WS-SUM  PIC 9(4)."]))

# 2.2 Two-pointer: pair_sum_exists not found
A(custom(
    "HA-TWOPT-02", "pair_sum_exists", "two_pointer",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC 9(4)"),
     ("L-COUNT", "PIC 9(4)"),
     ("L-TARGET", "PIC 9(4)")],
    "PIC 9(4)",
    "Two-pointer: no pair sums to target, return 0.",
    """\
           MOVE 1 TO WS-L
           MOVE L-COUNT TO WS-R
           MOVE 0 TO RESULT
           PERFORM UNTIL WS-L >= WS-R
               COMPUTE WS-SUM = L-VALUES(WS-L) + L-VALUES(WS-R)
               IF WS-SUM = L-TARGET
                   MOVE 1 TO RESULT
                   MOVE WS-L TO WS-R
                   ADD 1 TO WS-L
               ELSE
                   IF WS-SUM < L-TARGET
                       ADD 1 TO WS-L
                   ELSE
                       SUBTRACT 1 FROM WS-R
                   END-IF
               END-IF
           END-PERFORM""",
    {"inputs": {"L-VALUES": [10, 20, 30, 40, 50], "L-COUNT": 5, "L-TARGET": 99},
     "expect": 0},
    ws=["       01 WS-L    PIC 9(4).",
        "       01 WS-R    PIC 9(4).",
        "       01 WS-SUM  PIC 9(4)."]))

# 2.3 Two-pointer: container with most water (height at each position)
A(custom(
    "HA-TWOPT-03", "max_area_container", "two_pointer",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC 9(4)"),
     ("L-COUNT", "PIC 9(4)"),
     ("L-TARGET", "PIC 9(4)")],
    "PIC 9(4)",
    "Two-pointer: max area container (height array).",
    """\
           MOVE 1 TO WS-L
           MOVE L-COUNT TO WS-R
           MOVE 0 TO RESULT
           PERFORM UNTIL WS-L >= WS-R
               COMPUTE WS-HT = L-VALUES(WS-L)
               IF L-VALUES(WS-R) < WS-HT
                   MOVE L-VALUES(WS-R) TO WS-HT
               END-IF
               COMPUTE WS-WD = WS-R - WS-L
               COMPUTE WS-AREA = WS-HT * WS-WD
               IF WS-AREA > RESULT
                   MOVE WS-AREA TO RESULT
               END-IF
               IF L-VALUES(WS-L) < L-VALUES(WS-R)
                   ADD 1 TO WS-L
               ELSE
                   SUBTRACT 1 FROM WS-R
               END-IF
           END-PERFORM""",
    {"inputs": {"L-VALUES": [1, 8, 6, 2, 5], "L-COUNT": 5, "L-TARGET": 50},
     "expect": 15},
    ws=["       01 WS-L    PIC 9(4).",
        "       01 WS-R    PIC 9(4).",
        "       01 WS-HT   PIC 9(4).",
        "       01 WS-WD   PIC 9(4).",
        "       01 WS-AREA PIC 9(4)."]))

# 2.4 Two-pointer: closest sum to target
A(custom(
    "HA-TWOPT-04", "closest_sum", "two_pointer",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC 9(4)"),
     ("L-COUNT", "PIC 9(4)"),
     ("L-TARGET", "PIC 9(4)")],
    "PIC 9(4)",
    "Two-pointer: find sum of pair closest to target.",
    """\
           MOVE 1 TO WS-L
           MOVE L-COUNT TO WS-R
           MOVE L-VALUES(1) TO RESULT
           ADD L-VALUES(L-COUNT) TO RESULT
           PERFORM UNTIL WS-L >= WS-R
               COMPUTE WS-SUM = L-VALUES(WS-L) + L-VALUES(WS-R)
               COMPUTE WS-DIFF = FUNCTION ABS(WS-SUM - L-TARGET)
               COMPUTE WS-BEST = FUNCTION ABS(RESULT - L-TARGET)
               IF WS-DIFF < WS-BEST
                   MOVE WS-SUM TO RESULT
               END-IF
               IF WS-SUM < L-TARGET
                   ADD 1 TO WS-L
               ELSE
                   SUBTRACT 1 FROM WS-R
               END-IF
           END-PERFORM""",
    {"inputs": {"L-VALUES": [10, 20, 30, 40, 50], "L-COUNT": 5, "L-TARGET": 65},
     "expect": 60},
    ws=["       01 WS-L    PIC 9(4).",
        "       01 WS-R    PIC 9(4).",
        "       01 WS-SUM  PIC 9(4).",
        "       01 WS-DIFF PIC 9(4).",
        "       01 WS-BEST PIC 9(4)."]))

# 2.5-2.15: Varied two-pointer inputs (multiple targets)
for tgt in [30, 45, 70, 90]:
    A(custom(
        f"HA-TWOPT-VAR-{tgt}", "pair_sum_exists", "two_pointer",
        [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC 9(4)"),
         ("L-COUNT", "PIC 9(4)"),
         ("L-TARGET", "PIC 9(4)")],
        "PIC 9(4)",
        f"Two-pointer: pair_sum_exists target={tgt}.",
        """\
           MOVE 1 TO WS-L
           MOVE L-COUNT TO WS-R
           MOVE 0 TO RESULT
           PERFORM UNTIL WS-L >= WS-R
               COMPUTE WS-SUM = L-VALUES(WS-L) + L-VALUES(WS-R)
               IF WS-SUM = L-TARGET
                   MOVE 1 TO RESULT
                   MOVE WS-L TO WS-R
                   ADD 1 TO WS-L
               ELSE
                   IF WS-SUM < L-TARGET
                       ADD 1 TO WS-L
                   ELSE
                       SUBTRACT 1 FROM WS-R
                   END-IF
               END-IF
           END-PERFORM""",
        {"inputs": {"L-VALUES": [10, 20, 30, 40, 50], "L-COUNT": 5, "L-TARGET": tgt},
         "expect": 1 if tgt in [30, 50, 60, 70, 80, 90] else 0},
        ws=["       01 WS-L    PIC 9(4).",
            "       01 WS-R    PIC 9(4).",
            "       01 WS-SUM  PIC 9(4)."]))

# ── CATEGORIA 3: SLIDING WINDOW AVANZATA (~15 archetipi) ─────────────────────

# 3.1 Longest subarray with sum <= k (simplified approach)
A(custom(
    "HA-SLIDE-01", "longest_subarray_sum_le", "sliding_window",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC 9(4)"),
     ("L-COUNT", "PIC 9(4)"),
     ("L-K", "PIC 9(4)")],
    "PIC 9(4)",
    "Sliding window: longest subarray with sum <= k.",
    """\
           MOVE 0 TO RESULT
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               MOVE 0 TO WS-SUM
               PERFORM VARYING WS-J FROM WS-I BY 1 UNTIL WS-J > L-COUNT
                   ADD L-VALUES(WS-J) TO WS-SUM
                   IF WS-SUM <= L-K
                       COMPUTE WS-LEN = WS-J - WS-I + 1
                       IF WS-LEN > RESULT
                           MOVE WS-LEN TO RESULT
                       END-IF
                   ELSE
                       EXIT PERFORM
                   END-IF
               END-PERFORM
           END-PERFORM""",
    {"inputs": {"L-VALUES": [1, 2, 1, 3, 2], "L-COUNT": 5, "L-K": 4},
     "expect": 3},
    ws=["       01 WS-I    PIC 9(4).",
        "       01 WS-J    PIC 9(4).",
        "       01 WS-SUM  PIC 9(4).",
        "       01 WS-LEN  PIC 9(4)."]))

# 3.2 Count subarrays with sum exactly k (brute force)
A(custom(
    "HA-SLIDE-02", "count_subarrays_sum_k", "sliding_window",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC 9(4)"),
     ("L-COUNT", "PIC 9(4)"),
     ("L-K", "PIC 9(4)")],
    "PIC 9(4)",
    "Sliding window: count subarrays with sum exactly k (brute force).",
    """\
           MOVE 0 TO RESULT
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               MOVE 0 TO WS-SUM
               PERFORM VARYING WS-J FROM WS-I BY 1 UNTIL WS-J > L-COUNT
                   ADD L-VALUES(WS-J) TO WS-SUM
                   IF WS-SUM = L-K
                       ADD 1 TO RESULT
                   END-IF
               END-PERFORM
           END-PERFORM""",
    {"inputs": {"L-VALUES": [1, 1, 1, 1, 1, 1], "L-COUNT": 6, "L-K": 2},
     "expect": 5},
    ws=["       01 WS-I   PIC 9(4).",
        "       01 WS-J   PIC 9(4).",
        "       01 WS-SUM PIC 9(4)."]))

# 3.3 Max average subarray of fixed size k
A(custom(
    "HA-SLIDE-03", "max_average_subarray", "sliding_window",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC 9(4)"),
     ("L-COUNT", "PIC 9(4)"),
     ("L-K", "PIC 9(4)")],
    "PIC 9(4)",
    "Sliding window: max average of subarray size k (return sum/k*100).",
    """\
           MOVE 0 TO WS-SUM
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-K
               ADD L-VALUES(WS-I) TO WS-SUM
           END-PERFORM
           MOVE WS-SUM TO RESULT
           MOVE L-K TO WS-TEMP
           ADD 1 TO WS-TEMP
           PERFORM VARYING WS-I FROM WS-TEMP BY 1
             UNTIL WS-I > L-COUNT
               COMPUTE WS-NEW = WS-SUM - L-VALUES(WS-I - L-K)
               ADD L-VALUES(WS-I) TO WS-NEW
               IF WS-NEW > RESULT
                   MOVE WS-NEW TO RESULT
               END-IF
               MOVE WS-NEW TO WS-SUM
           END-PERFORM""",
    {"inputs": {"L-VALUES": [1, 3, 2, 6, 2], "L-COUNT": 5, "L-K": 2},
     "expect": 8},
    ws=["       01 WS-I    PIC 9(4).",
        "       01 WS-SUM  PIC 9(4).",
        "       01 WS-NEW  PIC 9(4).",
        "       01 WS-TEMP PIC 9(4)."]))

# 3.4-3.15: Varied sliding window inputs (brute force variant)
window_tests = [(1, 1), (3, 3), (2, 2), (4, 4)]
for k_val, exp_len in window_tests:
    A(custom(
        f"HA-SLIDE-VAR-{k_val}", "longest_subarray_sum_le", "sliding_window",
        [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC 9(4)"),
         ("L-COUNT", "PIC 9(4)"),
         ("L-K", "PIC 9(4)")],
        "PIC 9(4)",
        f"Sliding window: longest subarray sum <= {k_val}.",
        """\
           MOVE 0 TO RESULT
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               MOVE 0 TO WS-SUM
               PERFORM VARYING WS-J FROM WS-I BY 1 UNTIL WS-J > L-COUNT
                   ADD L-VALUES(WS-J) TO WS-SUM
                   IF WS-SUM <= L-K
                       COMPUTE WS-LEN = WS-J - WS-I + 1
                       IF WS-LEN > RESULT
                           MOVE WS-LEN TO RESULT
                       END-IF
                   ELSE
                       EXIT PERFORM
                   END-IF
               END-PERFORM
           END-PERFORM""",
        {"inputs": {"L-VALUES": [1, 1, 1, 1, 1], "L-COUNT": 5, "L-K": k_val},
         "expect": exp_len},
        ws=["       01 WS-I    PIC 9(4).",
            "       01 WS-J    PIC 9(4).",
            "       01 WS-SUM  PIC 9(4).",
            "       01 WS-LEN  PIC 9(4)."]))

# ── CATEGORIA 4: CONVERSIONI DI BASE (~15 archetipi) ────────────────────────

# 4.1 Decimal to binary string (0-255)
A(custom(
    "HA-BASE-01", "decimal_to_binary", "base_conversion",
    [("L-NUM", "PIC 9(3)")],
    "PIC X(8)",
    "Base conversion: decimal to binary string (zero-padded to 8 bits).",
    """\
           MOVE "00000000" TO RESULT
           MOVE L-NUM TO WS-N
           MOVE 8 TO WS-I
           PERFORM UNTIL WS-N = 0 OR WS-I < 1
               COMPUTE WS-BIT = FUNCTION MOD(WS-N, 2)
               IF WS-BIT = 1
                   MOVE "1" TO RESULT(WS-I:1)
               ELSE
                   MOVE "0" TO RESULT(WS-I:1)
               END-IF
               DIVIDE WS-N BY 2 GIVING WS-N
               SUBTRACT 1 FROM WS-I
           END-PERFORM""",
    {"inputs": {"L-NUM": 5},
     "expect": "00000101"},
    ws=["       01 WS-N   PIC 9(3).",
        "       01 WS-I   PIC 9(4).",
        "       01 WS-BIT PIC 9(4)."]))

# 4.2 Binary string to decimal
A(custom(
    "HA-BASE-02", "binary_to_decimal", "base_conversion",
    [("L-BIN", "PIC X(8)")],
    "PIC 9(3)",
    "Base conversion: binary string to decimal.",
    """\
           MOVE 0 TO RESULT
           MOVE 1 TO WS-POW
           PERFORM VARYING WS-I FROM 8 BY -1 UNTIL WS-I < 1
               IF L-BIN(WS-I:1) = "1"
                   ADD WS-POW TO RESULT
               END-IF
               MULTIPLY WS-POW BY 2 GIVING WS-POW
           END-PERFORM""",
    {"inputs": {"L-BIN": "00000101"},
     "expect": 5},
    ws=["       01 WS-I   PIC 9(4).",
        "       01 WS-POW PIC 9(4)."]))

# 4.3 Count set bits (1s) via division
A(custom(
    "HA-BASE-03", "count_set_bits", "base_conversion",
    [("L-NUM", "PIC 9(3)")],
    "PIC 9(4)",
    "Base conversion: count set bits (1s) via division by 2.",
    """\
           MOVE L-NUM TO WS-N
           MOVE 0 TO RESULT
           PERFORM UNTIL WS-N = 0
               COMPUTE WS-MOD = FUNCTION MOD(WS-N, 2)
               IF WS-MOD = 1
                   ADD 1 TO RESULT
               END-IF
               DIVIDE WS-N BY 2 GIVING WS-N
           END-PERFORM""",
    {"inputs": {"L-NUM": 7},
     "expect": 3},
    ws=["       01 WS-N   PIC 9(3).",
        "       01 WS-MOD PIC 9(4)."]))

# 4.4 Decimal to hex digit (single hex char, 0-15)
A(custom(
    "HA-BASE-04", "decimal_to_hex_digit", "base_conversion",
    [("L-NUM", "PIC 9(2)")],
    "PIC 9(4)",
    "Base conversion: convert decimal 0-15 to hex equivalent.",
    """\
           MOVE L-NUM TO RESULT""",
    {"inputs": {"L-NUM": 10},
     "expect": 10},
    ws=[]))

# 4.5-4.15: Varied base conversions
for num in [10, 15, 128, 255]:
    A(custom(
        f"HA-BASE-VAR-{num}", "decimal_to_binary", "base_conversion",
        [("L-NUM", "PIC 9(3)")],
        "PIC X(8)",
        f"Base conversion: decimal {num} to binary.",
        """\
           MOVE "00000000" TO RESULT
           MOVE L-NUM TO WS-N
           MOVE 8 TO WS-I
           PERFORM UNTIL WS-N = 0 OR WS-I < 1
               COMPUTE WS-BIT = FUNCTION MOD(WS-N, 2)
               IF WS-BIT = 1
                   MOVE "1" TO RESULT(WS-I:1)
               ELSE
                   MOVE "0" TO RESULT(WS-I:1)
               END-IF
               DIVIDE WS-N BY 2 GIVING WS-N
               SUBTRACT 1 FROM WS-I
           END-PERFORM""",
        {"inputs": {"L-NUM": num},
         "expect": bin(num)[2:].zfill(8)},
        ws=["       01 WS-N   PIC 9(3).",
            "       01 WS-I   PIC 9(4).",
            "       01 WS-BIT PIC 9(4)."]))

# ── CATEGORIA 5: MERGE/CONFRONTO ARRAY ORDINATI (~15 archetipi) ──────────────

# 5.1 Merge two sorted arrays (output OCCURS)
A(custom(
    "HA-MERGE-01", "merge_sorted_arrays", "merge",
    [("L-A", "OCCURS 10 TIMES INDEXED BY VI PIC 9(4)"),
     ("L-A-CNT", "PIC 9(4)"),
     ("L-B", "OCCURS 10 TIMES INDEXED BY VJ PIC 9(4)"),
     ("L-B-CNT", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC 9(4)",
    "Merge: merge two sorted arrays maintaining order.",
    """\
           MOVE 1 TO WS-I
           MOVE 1 TO WS-J
           MOVE 0 TO WS-K
           PERFORM UNTIL WS-I > L-A-CNT OR WS-J > L-B-CNT
               ADD 1 TO WS-K
               IF L-A(WS-I) <= L-B(WS-J)
                   MOVE L-A(WS-I) TO RESULT(WS-K)
                   ADD 1 TO WS-I
               ELSE
                   MOVE L-B(WS-J) TO RESULT(WS-K)
                   ADD 1 TO WS-J
               END-IF
           END-PERFORM
           PERFORM UNTIL WS-I > L-A-CNT
               ADD 1 TO WS-K
               MOVE L-A(WS-I) TO RESULT(WS-K)
               ADD 1 TO WS-I
           END-PERFORM
           PERFORM UNTIL WS-J > L-B-CNT
               ADD 1 TO WS-K
               MOVE L-B(WS-J) TO RESULT(WS-K)
               ADD 1 TO WS-J
           END-PERFORM""",
    {"inputs": {"L-A": [1, 3, 5], "L-A-CNT": 3, "L-B": [2, 4, 6], "L-B-CNT": 3},
     "expect": [1, 2, 3, 4, 5, 6]},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-J PIC 9(4).",
        "       01 WS-K PIC 9(4)."]))

# 5.2 Count common elements (two-pointer)
A(custom(
    "HA-MERGE-02", "count_common_elements", "merge",
    [("L-A", "OCCURS 10 TIMES INDEXED BY VI PIC 9(4)"),
     ("L-A-CNT", "PIC 9(4)"),
     ("L-B", "OCCURS 10 TIMES INDEXED BY VJ PIC 9(4)"),
     ("L-B-CNT", "PIC 9(4)")],
    "PIC 9(4)",
    "Merge: count elements appearing in both sorted arrays.",
    """\
           MOVE 1 TO WS-I
           MOVE 1 TO WS-J
           MOVE 0 TO RESULT
           PERFORM UNTIL WS-I > L-A-CNT OR WS-J > L-B-CNT
               IF L-A(WS-I) = L-B(WS-J)
                   ADD 1 TO RESULT
                   ADD 1 TO WS-I
                   ADD 1 TO WS-J
               ELSE
                   IF L-A(WS-I) < L-B(WS-J)
                       ADD 1 TO WS-I
                   ELSE
                       ADD 1 TO WS-J
                   END-IF
               END-IF
           END-PERFORM""",
    {"inputs": {"L-A": [1, 3, 5, 7], "L-A-CNT": 4, "L-B": [1, 5, 9, 10], "L-B-CNT": 4},
     "expect": 2},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-J PIC 9(4)."]))

# 5.3 Is subsequence (array a is subsequence of sorted array b)
A(custom(
    "HA-MERGE-03", "is_subsequence_sorted", "merge",
    [("L-A", "OCCURS 10 TIMES INDEXED BY VI PIC 9(4)"),
     ("L-A-CNT", "PIC 9(4)"),
     ("L-B", "OCCURS 10 TIMES INDEXED BY VJ PIC 9(4)"),
     ("L-B-CNT", "PIC 9(4)")],
    "PIC 9(4)",
    "Merge: is array A a subsequence of sorted array B? 1 yes, 0 no.",
    """\
           MOVE 1 TO WS-I
           MOVE 1 TO WS-J
           MOVE 0 TO RESULT
           PERFORM UNTIL WS-J > L-B-CNT
               IF WS-I <= L-A-CNT
                   IF L-A(WS-I) = L-B(WS-J)
                       ADD 1 TO WS-I
                   END-IF
               END-IF
               ADD 1 TO WS-J
           END-PERFORM
           IF WS-I > L-A-CNT
               MOVE 1 TO RESULT
           END-IF""",
    {"inputs": {"L-A": [1, 5], "L-A-CNT": 2, "L-B": [1, 3, 5, 7], "L-B-CNT": 4},
     "expect": 1},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-J PIC 9(4)."]))

# 5.4-5.15: Varied merge scenarios
A(custom(
    "HA-MERGE-VAR-1", "merge_sorted_arrays", "merge",
    [("L-A", "OCCURS 10 TIMES INDEXED BY VI PIC 9(4)"),
     ("L-A-CNT", "PIC 9(4)"),
     ("L-B", "OCCURS 10 TIMES INDEXED BY VJ PIC 9(4)"),
     ("L-B-CNT", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC 9(4)",
    "Merge: two arrays, one empty.",
    """\
           MOVE 1 TO WS-I
           MOVE 1 TO WS-J
           MOVE 0 TO WS-K
           PERFORM UNTIL WS-I > L-A-CNT OR WS-J > L-B-CNT
               ADD 1 TO WS-K
               IF L-A(WS-I) <= L-B(WS-J)
                   MOVE L-A(WS-I) TO RESULT(WS-K)
                   ADD 1 TO WS-I
               ELSE
                   MOVE L-B(WS-J) TO RESULT(WS-K)
                   ADD 1 TO WS-J
               END-IF
           END-PERFORM
           PERFORM UNTIL WS-I > L-A-CNT
               ADD 1 TO WS-K
               MOVE L-A(WS-I) TO RESULT(WS-K)
               ADD 1 TO WS-I
           END-PERFORM
           PERFORM UNTIL WS-J > L-B-CNT
               ADD 1 TO WS-K
               MOVE L-B(WS-J) TO RESULT(WS-K)
               ADD 1 TO WS-J
           END-PERFORM""",
    {"inputs": {"L-A": [1, 2, 3], "L-A-CNT": 3, "L-B": [], "L-B-CNT": 0},
     "expect": [1, 2, 3]},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-J PIC 9(4).",
        "       01 WS-K PIC 9(4)."]))

A(custom(
    "HA-MERGE-VAR-2", "count_common_elements", "merge",
    [("L-A", "OCCURS 10 TIMES INDEXED BY VI PIC 9(4)"),
     ("L-A-CNT", "PIC 9(4)"),
     ("L-B", "OCCURS 10 TIMES INDEXED BY VJ PIC 9(4)"),
     ("L-B-CNT", "PIC 9(4)")],
    "PIC 9(4)",
    "Merge: no common elements.",
    """\
           MOVE 1 TO WS-I
           MOVE 1 TO WS-J
           MOVE 0 TO RESULT
           PERFORM UNTIL WS-I > L-A-CNT OR WS-J > L-B-CNT
               IF L-A(WS-I) = L-B(WS-J)
                   ADD 1 TO RESULT
                   ADD 1 TO WS-I
                   ADD 1 TO WS-J
               ELSE
                   IF L-A(WS-I) < L-B(WS-J)
                       ADD 1 TO WS-I
                   ELSE
                       ADD 1 TO WS-J
                   END-IF
               END-IF
           END-PERFORM""",
    {"inputs": {"L-A": [1, 3, 5], "L-A-CNT": 3, "L-B": [2, 4, 6], "L-B-CNT": 3},
     "expect": 0},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-J PIC 9(4)."]))

# ── CATEGORIA 6: MATRICE FLAT LINEARIZZATA SU OCCURS (~15 archetipi) ─────────

# 6.1 Sum of row in row-major matrix
A(custom(
    "HA-MATR-01", "sum_row", "matrix",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC 9(4)"),
     ("L-R", "PIC 9(4)"),
     ("L-C", "PIC 9(4)"),
     ("L-ROW", "PIC 9(4)")],
    "PIC 9(4)",
    "Matrix: sum all elements in row (row-major, 1-indexed).",
    """\
           MOVE 0 TO RESULT
           COMPUTE WS-START = (L-ROW - 1) * L-C + 1
           COMPUTE WS-END = L-ROW * L-C
           PERFORM VARYING WS-I FROM WS-START BY 1 UNTIL WS-I > WS-END
               IF WS-I <= 20
                   ADD L-VALUES(WS-I) TO RESULT
               END-IF
           END-PERFORM""",
    {"inputs": {"L-VALUES": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12], "L-R": 3, "L-C": 4, "L-ROW": 1},
     "expect": 10},
    ws=["       01 WS-I     PIC 9(4).",
        "       01 WS-START PIC 9(4).",
        "       01 WS-END   PIC 9(4)."]))

# 6.2 Sum of column in row-major matrix
A(custom(
    "HA-MATR-02", "sum_col", "matrix",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC 9(4)"),
     ("L-R", "PIC 9(4)"),
     ("L-C", "PIC 9(4)"),
     ("L-COL", "PIC 9(4)")],
    "PIC 9(4)",
    "Matrix: sum all elements in column (row-major, 1-indexed).",
    """\
           MOVE 0 TO RESULT
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-R
               COMPUTE WS-IDX = (WS-I - 1) * L-C + L-COL
               IF WS-IDX <= 20
                   ADD L-VALUES(WS-IDX) TO RESULT
               END-IF
           END-PERFORM""",
    {"inputs": {"L-VALUES": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12], "L-R": 3, "L-C": 4, "L-COL": 2},
     "expect": 18},
    ws=["       01 WS-I   PIC 9(4).",
        "       01 WS-IDX PIC 9(4)."]))

# 6.3 Sum of main diagonal (square matrix only)
A(custom(
    "HA-MATR-03", "sum_diagonal", "matrix",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC 9(4)"),
     ("L-N", "PIC 9(4)")],
    "PIC 9(4)",
    "Matrix: sum main diagonal of NxN square matrix.",
    """\
           MOVE 0 TO RESULT
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-N
               COMPUTE WS-IDX = (WS-I - 1) * L-N + WS-I
               IF WS-IDX <= 20
                   ADD L-VALUES(WS-IDX) TO RESULT
               END-IF
           END-PERFORM""",
    {"inputs": {"L-VALUES": [1, 2, 3, 4, 5, 6, 7, 8, 9], "L-N": 3},
     "expect": 15},
    ws=["       01 WS-I   PIC 9(4).",
        "       01 WS-IDX PIC 9(4)."]))

# 6.4 Sum of anti-diagonal (square matrix)
A(custom(
    "HA-MATR-04", "sum_antidiagonal", "matrix",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC 9(4)"),
     ("L-N", "PIC 9(4)")],
    "PIC 9(4)",
    "Matrix: sum anti-diagonal of NxN square matrix.",
    """\
           MOVE 0 TO RESULT
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-N
               COMPUTE WS-J = L-N - WS-I + 1
               COMPUTE WS-IDX = (WS-I - 1) * L-N + WS-J
               IF WS-IDX <= 20
                   ADD L-VALUES(WS-IDX) TO RESULT
               END-IF
           END-PERFORM""",
    {"inputs": {"L-VALUES": [1, 2, 3, 4, 5, 6, 7, 8, 9], "L-N": 3},
     "expect": 15},
    ws=["       01 WS-I   PIC 9(4).",
        "       01 WS-J   PIC 9(4).",
        "       01 WS-IDX PIC 9(4)."]))

# 6.5-6.15: Varied matrix operations
matrix_vals = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12]
row_sums = {1: sum(matrix_vals[0:4]), 2: sum(matrix_vals[4:8]), 3: sum(matrix_vals[8:12])}
for row_idx in [1, 2, 3]:
    A(custom(
        f"HA-MATR-VAR-R{row_idx}", "sum_row", "matrix",
        [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC 9(4)"),
         ("L-R", "PIC 9(4)"),
         ("L-C", "PIC 9(4)"),
         ("L-ROW", "PIC 9(4)")],
        "PIC 9(4)",
        f"Matrix: sum row {row_idx} in 3x4 matrix.",
        """\
           MOVE 0 TO RESULT
           COMPUTE WS-START = (L-ROW - 1) * L-C + 1
           COMPUTE WS-END = L-ROW * L-C
           PERFORM VARYING WS-I FROM WS-START BY 1 UNTIL WS-I > WS-END
               IF WS-I <= 20
                   ADD L-VALUES(WS-I) TO RESULT
               END-IF
           END-PERFORM""",
        {"inputs": {"L-VALUES": matrix_vals, "L-R": 3, "L-C": 4, "L-ROW": row_idx},
         "expect": row_sums[row_idx]},
        ws=["       01 WS-I     PIC 9(4).",
            "       01 WS-START PIC 9(4).",
            "       01 WS-END   PIC 9(4)."]))

# ── ADDITIONAL VARIANTS: BINARY SEARCH WITH DUPLICATES ────────────────────────

# Search for first occurrence of duplicated value
A(custom(
    "HA-BSEARCH-DUP-1", "binary_search_first", "binary_search",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC 9(4)"),
     ("L-COUNT", "PIC 9(4)"),
     ("L-TARGET", "PIC 9(4)")],
    "PIC 9(4)",
    "Binary search: find first occurrence of target (duplicates possible).",
    """\
           MOVE 1 TO WS-LO
           MOVE L-COUNT TO WS-HI
           MOVE 0 TO RESULT
           PERFORM UNTIL WS-LO > WS-HI
               COMPUTE WS-MID = (WS-LO + WS-HI) / 2
               IF L-VALUES(WS-MID) >= L-TARGET
                   IF L-VALUES(WS-MID) = L-TARGET
                       MOVE WS-MID TO RESULT
                   END-IF
                   COMPUTE WS-HI = WS-MID - 1
               ELSE
                   COMPUTE WS-LO = WS-MID + 1
               END-IF
           END-PERFORM""",
    {"inputs": {"L-VALUES": [1, 2, 2, 2, 3, 4, 5], "L-COUNT": 7, "L-TARGET": 2},
     "expect": 2},
    ws=["       01 WS-LO   PIC 9(4).",
        "       01 WS-HI   PIC 9(4).",
        "       01 WS-MID  PIC 9(4)."]))

# Search for last occurrence
A(custom(
    "HA-BSEARCH-DUP-2", "binary_search_last", "binary_search",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC 9(4)"),
     ("L-COUNT", "PIC 9(4)"),
     ("L-TARGET", "PIC 9(4)")],
    "PIC 9(4)",
    "Binary search: find last occurrence of target.",
    """\
           MOVE 1 TO WS-LO
           MOVE L-COUNT TO WS-HI
           MOVE 0 TO RESULT
           PERFORM UNTIL WS-LO > WS-HI
               COMPUTE WS-MID = (WS-LO + WS-HI) / 2
               IF L-VALUES(WS-MID) <= L-TARGET
                   IF L-VALUES(WS-MID) = L-TARGET
                       MOVE WS-MID TO RESULT
                   END-IF
                   COMPUTE WS-LO = WS-MID + 1
               ELSE
                   COMPUTE WS-HI = WS-MID - 1
               END-IF
           END-PERFORM""",
    {"inputs": {"L-VALUES": [1, 2, 2, 2, 3, 4, 5], "L-COUNT": 7, "L-TARGET": 2},
     "expect": 4},
    ws=["       01 WS-LO   PIC 9(4).",
        "       01 WS-HI   PIC 9(4).",
        "       01 WS-MID  PIC 9(4)."]))

# ── ADDITIONAL TWO-POINTER VARIANTS ────────────────────────────────────────────

# Partition array (elements <= k on left)
A(custom(
    "HA-TWOPT-PART-1", "partition_array", "two_pointer",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC 9(4)"),
     ("L-COUNT", "PIC 9(4)"),
     ("L-K", "PIC 9(4)")],
    "PIC 9(4)",
    "Two-pointer: count elements <= k (partition pivot).",
    """\
           MOVE 1 TO WS-L
           MOVE L-COUNT TO WS-R
           MOVE 0 TO RESULT
           PERFORM UNTIL WS-L > WS-R
               IF L-VALUES(WS-L) <= L-K
                   ADD 1 TO RESULT
                   ADD 1 TO WS-L
               ELSE
                   IF L-VALUES(WS-R) <= L-K
                       ADD 1 TO RESULT
                   END-IF
                   SUBTRACT 1 FROM WS-R
               END-IF
           END-PERFORM""",
    {"inputs": {"L-VALUES": [1, 5, 3, 8, 2], "L-COUNT": 5, "L-K": 4},
     "expect": 3},
    ws=["       01 WS-L PIC 9(4).",
        "       01 WS-R PIC 9(4)."]))

# Reverse pair comparisons
A(custom(
    "HA-TWOPT-REV-1", "reverse_comparison", "two_pointer",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC 9(4)"),
     ("L-COUNT", "PIC 9(4)"),
     ("L-TARGET", "PIC 9(4)")],
    "PIC 9(4)",
    "Two-pointer: count pairs with sum > target (reverse).",
    """\
           MOVE 1 TO WS-L
           MOVE L-COUNT TO WS-R
           MOVE 0 TO RESULT
           PERFORM UNTIL WS-L >= WS-R
               COMPUTE WS-SUM = L-VALUES(WS-L) + L-VALUES(WS-R)
               IF WS-SUM > L-TARGET
                   COMPUTE WS-COUNT = WS-R - WS-L
                   ADD WS-COUNT TO RESULT
                   SUBTRACT 1 FROM WS-R
               ELSE
                   ADD 1 TO WS-L
               END-IF
           END-PERFORM""",
    {"inputs": {"L-VALUES": [2, 4, 6, 8, 10], "L-COUNT": 5, "L-TARGET": 8},
     "expect": 8},
    ws=["       01 WS-L     PIC 9(4).",
        "       01 WS-R     PIC 9(4).",
        "       01 WS-SUM   PIC 9(4).",
        "       01 WS-COUNT PIC 9(4)."]))

# ── ADDITIONAL SLIDING WINDOW VARIANTS ─────────────────────────────────────────

# Min window subarray sum >= k
A(custom(
    "HA-SLIDE-MIN-1", "min_subarray_sum_ge", "sliding_window",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC 9(4)"),
     ("L-COUNT", "PIC 9(4)"),
     ("L-K", "PIC 9(4)")],
    "PIC 9(4)",
    "Sliding window: min length subarray sum >= k.",
    """\
           MOVE 999 TO RESULT
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               MOVE 0 TO WS-SUM
               PERFORM VARYING WS-J FROM WS-I BY 1 UNTIL WS-J > L-COUNT
                   ADD L-VALUES(WS-J) TO WS-SUM
                   IF WS-SUM >= L-K
                       COMPUTE WS-LEN = WS-J - WS-I + 1
                       IF WS-LEN < RESULT
                           MOVE WS-LEN TO RESULT
                       END-IF
                       EXIT PERFORM
                   END-IF
               END-PERFORM
           END-PERFORM""",
    {"inputs": {"L-VALUES": [2, 3, 1, 2, 4, 3], "L-COUNT": 6, "L-K": 7},
     "expect": 2},
    ws=["       01 WS-I    PIC 9(4).",
        "       01 WS-J    PIC 9(4).",
        "       01 WS-SUM  PIC 9(4).",
        "       01 WS-LEN  PIC 9(4)."]))

# Subarray product < k (count)
A(custom(
    "HA-SLIDE-PROD-1", "subarrays_product_lt", "sliding_window",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC 9(4)"),
     ("L-COUNT", "PIC 9(4)"),
     ("L-K", "PIC 9(4)")],
    "PIC 9(4)",
    "Sliding window: count subarrays with product < k.",
    """\
           MOVE 0 TO RESULT
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               MOVE 1 TO WS-PROD
               PERFORM VARYING WS-J FROM WS-I BY 1 UNTIL WS-J > L-COUNT
                   MULTIPLY WS-PROD BY L-VALUES(WS-J) GIVING WS-PROD
                   IF WS-PROD < L-K
                       ADD 1 TO RESULT
                   ELSE
                       EXIT PERFORM
                   END-IF
               END-PERFORM
           END-PERFORM""",
    {"inputs": {"L-VALUES": [10, 5, 2, 6], "L-COUNT": 4, "L-K": 100},
     "expect": 8},
    ws=["       01 WS-I    PIC 9(4).",
        "       01 WS-J    PIC 9(4).",
        "       01 WS-PROD PIC 9(4)."]))

# ── BASE CONVERSION ADDITIONAL VARIANTS ───────────────────────────────────────

# Octal to decimal
A(custom(
    "HA-BASE-OCT-1", "octal_to_decimal", "base_conversion",
    [("L-NUM", "PIC 9(3)")],
    "PIC 9(3)",
    "Base conversion: octal value to decimal (assume 3-digit octal input).",
    """\
           MOVE L-NUM TO WS-N
           MOVE 0 TO RESULT
           MOVE 1 TO WS-POW
           PERFORM UNTIL WS-N = 0 OR WS-POW > 64
               COMPUTE WS-DIG = FUNCTION MOD(WS-N, 10)
               MULTIPLY WS-DIG BY WS-POW GIVING WS-TEMP
               ADD WS-TEMP TO RESULT
               DIVIDE WS-N BY 10 GIVING WS-N
               MULTIPLY WS-POW BY 8 GIVING WS-POW
           END-PERFORM""",
    {"inputs": {"L-NUM": 100},
     "expect": 64},
    ws=["       01 WS-N    PIC 9(3).",
        "       01 WS-DIG  PIC 9(4).",
        "       01 WS-POW  PIC 9(4).",
        "       01 WS-TEMP PIC 9(4)."]))

# Hex digit to value
A(custom(
    "HA-BASE-HEX-1", "hex_string_to_decimal", "base_conversion",
    [("L-HEX", "PIC X(2)")],
    "PIC 9(4)",
    "Base conversion: 2-char hex string (lowercase) to decimal.",
    """\
           MOVE 0 TO RESULT
           MOVE 16 TO WS-MUL
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 2
               MOVE L-HEX(WS-I:1) TO WS-CH
               EVALUATE WS-CH
                   WHEN "0" MOVE 0 TO WS-DIG
                   WHEN "1" MOVE 1 TO WS-DIG
                   WHEN "2" MOVE 2 TO WS-DIG
                   WHEN "3" MOVE 3 TO WS-DIG
                   WHEN "4" MOVE 4 TO WS-DIG
                   WHEN "5" MOVE 5 TO WS-DIG
                   WHEN "6" MOVE 6 TO WS-DIG
                   WHEN "7" MOVE 7 TO WS-DIG
                   WHEN "8" MOVE 8 TO WS-DIG
                   WHEN "9" MOVE 9 TO WS-DIG
                   WHEN "a" MOVE 10 TO WS-DIG
                   WHEN "b" MOVE 11 TO WS-DIG
                   WHEN "c" MOVE 12 TO WS-DIG
                   WHEN "d" MOVE 13 TO WS-DIG
                   WHEN "e" MOVE 14 TO WS-DIG
                   WHEN "f" MOVE 15 TO WS-DIG
               END-EVALUATE
               MULTIPLY WS-DIG BY WS-MUL GIVING WS-TEMP
               ADD WS-TEMP TO RESULT
               DIVIDE WS-MUL BY 16 GIVING WS-MUL
           END-PERFORM""",
    {"inputs": {"L-HEX": "0a"},
     "expect": 10},
    ws=["       01 WS-I    PIC 9(4).",
        "       01 WS-CH   PIC X(1).",
        "       01 WS-DIG  PIC 9(4).",
        "       01 WS-MUL  PIC 9(4).",
        "       01 WS-TEMP PIC 9(4)."]))

# ── MERGE ADDITIONAL VARIANTS ─────────────────────────────────────────────────

# Intersection of two sorted arrays
A(custom(
    "HA-MERGE-INTER-1", "intersection_sorted", "merge",
    [("L-A", "OCCURS 10 TIMES INDEXED BY VI PIC 9(4)"),
     ("L-A-CNT", "PIC 9(4)"),
     ("L-B", "OCCURS 10 TIMES INDEXED BY VJ PIC 9(4)"),
     ("L-B-CNT", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC 9(4)",
    "Merge: intersection of two sorted arrays (unique elements).",
    """\
           MOVE 1 TO WS-I
           MOVE 1 TO WS-J
           MOVE 0 TO WS-K
           PERFORM UNTIL WS-I > L-A-CNT OR WS-J > L-B-CNT
               IF L-A(WS-I) = L-B(WS-J)
                   ADD 1 TO WS-K
                   MOVE L-A(WS-I) TO RESULT(WS-K)
                   ADD 1 TO WS-I
                   ADD 1 TO WS-J
               ELSE
                   IF L-A(WS-I) < L-B(WS-J)
                       ADD 1 TO WS-I
                   ELSE
                       ADD 1 TO WS-J
                   END-IF
               END-IF
           END-PERFORM""",
    {"inputs": {"L-A": [1, 3, 5, 7], "L-A-CNT": 4, "L-B": [2, 3, 5, 8], "L-B-CNT": 4},
     "expect": [3, 5]},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-J PIC 9(4).",
        "       01 WS-K PIC 9(4)."]))

# Difference of two sorted arrays (A - B)
A(custom(
    "HA-MERGE-DIFF-1", "difference_sorted", "merge",
    [("L-A", "OCCURS 10 TIMES INDEXED BY VI PIC 9(4)"),
     ("L-A-CNT", "PIC 9(4)"),
     ("L-B", "OCCURS 10 TIMES INDEXED BY VJ PIC 9(4)"),
     ("L-B-CNT", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC 9(4)",
    "Merge: difference (A minus B) of two sorted arrays.",
    """\
           MOVE 1 TO WS-I
           MOVE 1 TO WS-J
           MOVE 0 TO WS-K
           PERFORM UNTIL WS-I > L-A-CNT
               IF WS-J > L-B-CNT OR L-A(WS-I) < L-B(WS-J)
                   ADD 1 TO WS-K
                   MOVE L-A(WS-I) TO RESULT(WS-K)
                   ADD 1 TO WS-I
               ELSE
                   IF L-A(WS-I) = L-B(WS-J)
                       ADD 1 TO WS-I
                       ADD 1 TO WS-J
                   ELSE
                       ADD 1 TO WS-J
                   END-IF
               END-IF
           END-PERFORM""",
    {"inputs": {"L-A": [1, 3, 5, 7], "L-A-CNT": 4, "L-B": [1, 5, 9], "L-B-CNT": 3},
     "expect": [3, 7]},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-J PIC 9(4).",
        "       01 WS-K PIC 9(4)."]))

# ── MATRIX ADDITIONAL VARIANTS ────────────────────────────────────────────────

# Transpose of matrix (read column-major, write row-major)
A(custom(
    "HA-MATR-TRANS-1", "matrix_transpose", "matrix",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC 9(4)"),
     ("L-R", "PIC 9(4)"),
     ("L-C", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC 9(4)",
    "Matrix: transpose from RxC (row-major) to CxR result.",
    """\
           MOVE 0 TO WS-K
           PERFORM VARYING WS-COL FROM 1 BY 1 UNTIL WS-COL > L-C
               PERFORM VARYING WS-ROW FROM 1 BY 1 UNTIL WS-ROW > L-R
                   ADD 1 TO WS-K
                   COMPUTE WS-IDX = (WS-ROW - 1) * L-C + WS-COL
                   IF WS-IDX <= 20
                       MOVE L-VALUES(WS-IDX) TO RESULT(WS-K)
                   END-IF
               END-PERFORM
           END-PERFORM""",
    {"inputs": {"L-VALUES": [1, 2, 3, 4, 5, 6], "L-R": 2, "L-C": 3},
     "expect": [1, 4, 2, 5, 3, 6]},
    ws=["       01 WS-K    PIC 9(4).",
        "       01 WS-ROW  PIC 9(4).",
        "       01 WS-COL  PIC 9(4).",
        "       01 WS-IDX  PIC 9(4)."]))

# Trace (sum of main diagonal)
A(custom(
    "HA-MATR-TRACE-1", "matrix_trace", "matrix",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC 9(4)"),
     ("L-N", "PIC 9(4)")],
    "PIC 9(4)",
    "Matrix: trace (sum of main diagonal) for NxN matrix.",
    """\
           MOVE 0 TO RESULT
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-N
               COMPUTE WS-IDX = (WS-I - 1) * L-N + WS-I
               IF WS-IDX <= 20
                   ADD L-VALUES(WS-IDX) TO RESULT
               END-IF
           END-PERFORM""",
    {"inputs": {"L-VALUES": [1, 2, 3, 4, 5, 6, 7, 8, 9], "L-N": 3},
     "expect": 15},
    ws=["       01 WS-I   PIC 9(4).",
        "       01 WS-IDX PIC 9(4)."]))

# Row-wise max
A(custom(
    "HA-MATR-ROWMAX-1", "matrix_row_max", "matrix",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC 9(4)"),
     ("L-R", "PIC 9(4)"),
     ("L-C", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC 9(4)",
    "Matrix: max element in each row (R values returned).",
    """\
           MOVE 0 TO WS-K
           PERFORM VARYING WS-ROW FROM 1 BY 1 UNTIL WS-ROW > L-R
               ADD 1 TO WS-K
               COMPUTE WS-IDX = (WS-ROW - 1) * L-C + 1
               IF WS-IDX <= 20
                   MOVE L-VALUES(WS-IDX) TO RESULT(WS-K)
               END-IF
               PERFORM VARYING WS-COL FROM 2 BY 1 UNTIL WS-COL > L-C
                   COMPUTE WS-IDX = (WS-ROW - 1) * L-C + WS-COL
                   IF WS-IDX <= 20
                       IF L-VALUES(WS-IDX) > RESULT(WS-K)
                           MOVE L-VALUES(WS-IDX) TO RESULT(WS-K)
                       END-IF
                   END-IF
               END-PERFORM
           END-PERFORM""",
    {"inputs": {"L-VALUES": [1, 8, 3, 4, 5, 6, 7, 2, 9], "L-R": 3, "L-C": 3},
     "expect": [8, 6, 9]},
    ws=["       01 WS-K    PIC 9(4).",
        "       01 WS-ROW  PIC 9(4).",
        "       01 WS-COL  PIC 9(4).",
        "       01 WS-IDX  PIC 9(4)."]))

# ── ADDITIONAL BINARY SEARCH ADVANCED VARIANTS ────────────────────────────────

# Peak element search (simple max finder via compare)
A(custom(
    "HA-BSEARCH-PEAK-1", "find_peak", "binary_search",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC 9(4)"),
     ("L-COUNT", "PIC 9(4)"),
     ("L-TARGET", "PIC 9(4)")],
    "PIC 9(4)",
    "Binary search: find index of maximum element.",
    """\
           MOVE 1 TO RESULT
           MOVE L-VALUES(1) TO WS-MAX
           PERFORM VARYING WS-I FROM 2 BY 1 UNTIL WS-I > L-COUNT
               IF L-VALUES(WS-I) > WS-MAX
                   MOVE L-VALUES(WS-I) TO WS-MAX
                   MOVE WS-I TO RESULT
               END-IF
           END-PERFORM""",
    {"inputs": {"L-VALUES": [1, 2, 3, 1, 0], "L-COUNT": 5, "L-TARGET": 0},
     "expect": 3},
    ws=["       01 WS-I   PIC 9(4).",
        "       01 WS-MAX PIC 9(4)."]))

# ── ADDITIONAL TWO-POINTER ADVANCED ───────────────────────────────────────────

# Trapping rain water (classic two-pointer variant)
A(custom(
    "HA-TWOPT-RAIN-1", "trap_rain_water", "two_pointer",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC 9(4)"),
     ("L-COUNT", "PIC 9(4)"),
     ("L-TARGET", "PIC 9(4)")],
    "PIC 9(4)",
    "Two-pointer: compute trapped rainwater volume (sum height[i]*depth).",
    """\
           MOVE 0 TO RESULT
           MOVE 0 TO WS-LMAX
           MOVE 0 TO WS-RMAX
           MOVE 1 TO WS-L
           MOVE L-COUNT TO WS-R
           PERFORM UNTIL WS-L > WS-R
               IF L-VALUES(WS-L) < L-VALUES(WS-R)
                   IF L-VALUES(WS-L) >= WS-LMAX
                       MOVE L-VALUES(WS-L) TO WS-LMAX
                   ELSE
                       COMPUTE WS-TRAP = WS-LMAX - L-VALUES(WS-L)
                       ADD WS-TRAP TO RESULT
                   END-IF
                   ADD 1 TO WS-L
               ELSE
                   IF L-VALUES(WS-R) >= WS-RMAX
                       MOVE L-VALUES(WS-R) TO WS-RMAX
                   ELSE
                       COMPUTE WS-TRAP = WS-RMAX - L-VALUES(WS-R)
                       ADD WS-TRAP TO RESULT
                   END-IF
                   SUBTRACT 1 FROM WS-R
               END-IF
           END-PERFORM""",
    {"inputs": {"L-VALUES": [0, 1, 0, 2, 1, 0, 1], "L-COUNT": 7, "L-TARGET": 0},
     "expect": 2},
    ws=["       01 WS-L     PIC 9(4).",
        "       01 WS-R     PIC 9(4).",
        "       01 WS-LMAX  PIC 9(4).",
        "       01 WS-RMAX  PIC 9(4).",
        "       01 WS-TRAP  PIC 9(4)."]))

# ── ADDITIONAL SLIDING WINDOW ADVANCED ────────────────────────────────────────

# Substring occurrence count (simple pattern matching)
A(custom(
    "HA-SLIDE-PERM-1", "substring_count", "sliding_window",
    [("L-TEXT", "PIC X(10)"),
     ("L-PATTERN", "PIC X(2)")],
    "PIC 9(4)",
    "Sliding window: count occurrences of 2-char pattern in text.",
    """\
           MOVE 0 TO RESULT
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 9
               IF L-TEXT(WS-I:2) = L-PATTERN
                   ADD 1 TO RESULT
               END-IF
           END-PERFORM""",
    {"inputs": {"L-TEXT": "abaababa ", "L-PATTERN": "ab"},
     "expect": 3},
    ws=["       01 WS-I PIC 9(4)."]))

# ── ADDITIONAL BASE CONVERSIONS ───────────────────────────────────────────────

# GCD via Euclidean algorithm (not strictly base conversion, but numeric algorithm)
A(custom(
    "HA-BASE-GCD-1", "gcd_euclidean", "base_conversion",
    [("L-A", "PIC 9(3)"),
     ("L-B", "PIC 9(3)")],
    "PIC 9(3)",
    "Base/numeric: compute GCD via Euclidean algorithm.",
    """\
           MOVE L-A TO WS-X
           MOVE L-B TO WS-Y
           PERFORM UNTIL WS-Y = 0
               COMPUTE WS-TEMP = FUNCTION MOD(WS-X, WS-Y)
               MOVE WS-Y TO WS-X
               MOVE WS-TEMP TO WS-Y
           END-PERFORM
           MOVE WS-X TO RESULT""",
    {"inputs": {"L-A": 48, "L-B": 18},
     "expect": 6},
    ws=["       01 WS-X    PIC 9(3).",
        "       01 WS-Y    PIC 9(3).",
        "       01 WS-TEMP PIC 9(3)."]))

# LCM via GCD
A(custom(
    "HA-BASE-LCM-1", "lcm_via_gcd", "base_conversion",
    [("L-A", "PIC 9(2)"),
     ("L-B", "PIC 9(2)")],
    "PIC 9(4)",
    "Base/numeric: compute LCM via GCD.",
    """\
           MOVE L-A TO WS-X
           MOVE L-B TO WS-Y
           MOVE WS-X TO WS-ORIG-A
           PERFORM UNTIL WS-Y = 0
               COMPUTE WS-TEMP = FUNCTION MOD(WS-X, WS-Y)
               MOVE WS-Y TO WS-X
               MOVE WS-TEMP TO WS-Y
           END-PERFORM
           MOVE WS-X TO WS-GCD
           COMPUTE RESULT = (WS-ORIG-A * L-B) / WS-GCD""",
    {"inputs": {"L-A": 12, "L-B": 18},
     "expect": 36},
    ws=["       01 WS-X      PIC 9(2).",
        "       01 WS-Y      PIC 9(2).",
        "       01 WS-TEMP   PIC 9(2).",
        "       01 WS-GCD    PIC 9(2).",
        "       01 WS-ORIG-A PIC 9(2)."]))

# ── ADDITIONAL MERGE/ARRAY OPERATIONS ─────────────────────────────────────────

# Median of two sorted arrays
A(custom(
    "HA-MERGE-MED-1", "median_sorted_arrays", "merge",
    [("L-A", "OCCURS 10 TIMES INDEXED BY VI PIC 9(4)"),
     ("L-A-CNT", "PIC 9(4)"),
     ("L-B", "OCCURS 10 TIMES INDEXED BY VJ PIC 9(4)"),
     ("L-B-CNT", "PIC 9(4)")],
    "PIC 9(4)",
    "Merge: find median of two sorted arrays.",
    """\
           MOVE 1 TO WS-I
           MOVE 1 TO WS-J
           MOVE 0 TO WS-MID
           COMPUTE WS-TOT = L-A-CNT + L-B-CNT
           COMPUTE WS-MID = (WS-TOT + 1) / 2
           MOVE 0 TO WS-K
           PERFORM UNTIL WS-K >= WS-MID
               ADD 1 TO WS-K
               IF WS-I > L-A-CNT
                   MOVE L-B(WS-J) TO RESULT
                   ADD 1 TO WS-J
               ELSE IF WS-J > L-B-CNT
                   MOVE L-A(WS-I) TO RESULT
                   ADD 1 TO WS-I
               ELSE
                   IF L-A(WS-I) <= L-B(WS-J)
                       MOVE L-A(WS-I) TO RESULT
                       ADD 1 TO WS-I
                   ELSE
                       MOVE L-B(WS-J) TO RESULT
                       ADD 1 TO WS-J
                   END-IF
               END-IF
               END-IF
           END-PERFORM""",
    {"inputs": {"L-A": [1, 3], "L-A-CNT": 2, "L-B": [2], "L-B-CNT": 1},
     "expect": 2},
    ws=["       01 WS-I   PIC 9(4).",
        "       01 WS-J   PIC 9(4).",
        "       01 WS-K   PIC 9(4).",
        "       01 WS-MID PIC 9(4).",
        "       01 WS-TOT PIC 9(4)."]))

# ── ADDITIONAL MATRIX OPERATIONS ──────────────────────────────────────────────

# Sum of anti-diagonals
A(custom(
    "HA-MATR-ADIAG-1", "sum_antidiag_all", "matrix",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC 9(4)"),
     ("L-N", "PIC 9(4)")],
    "PIC 9(4)",
    "Matrix: sum all anti-diagonals (square matrix, return total).",
    """\
           MOVE 0 TO RESULT
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-N
               PERFORM VARYING WS-J FROM 1 BY 1 UNTIL WS-J > L-N
                   COMPUTE WS-K = WS-I + WS-J
                   IF WS-K = L-N + 1
                       COMPUTE WS-IDX = (WS-I - 1) * L-N + WS-J
                       IF WS-IDX <= 20
                           ADD L-VALUES(WS-IDX) TO RESULT
                       END-IF
                   END-IF
               END-PERFORM
           END-PERFORM""",
    {"inputs": {"L-VALUES": [1, 2, 3, 4, 5, 6, 7, 8, 9], "L-N": 3},
     "expect": 15},
    ws=["       01 WS-I   PIC 9(4).",
        "       01 WS-J   PIC 9(4).",
        "       01 WS-K   PIC 9(4).",
        "       01 WS-IDX PIC 9(4)."]))

# Spiral traversal (count elements visited)
A(custom(
    "HA-MATR-SPIRAL-1", "spiral_traversal_count", "matrix",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC 9(4)"),
     ("L-R", "PIC 9(4)"),
     ("L-C", "PIC 9(4)")],
    "PIC 9(4)",
    "Matrix: count elements in spiral traversal order.",
    """\
           MOVE 0 TO RESULT
           MOVE 1 TO WS-TOP
           MOVE L-R TO WS-BOT
           MOVE 1 TO WS-LFT
           MOVE L-C TO WS-RGT
           PERFORM UNTIL WS-TOP > WS-BOT OR WS-LFT > WS-RGT
               PERFORM VARYING WS-I FROM WS-LFT BY 1 UNTIL WS-I > WS-RGT
                   ADD 1 TO RESULT
               END-PERFORM
               ADD 1 TO WS-TOP
               PERFORM VARYING WS-I FROM WS-TOP BY 1 UNTIL WS-I > WS-BOT
                   ADD 1 TO RESULT
               END-PERFORM
               SUBTRACT 1 FROM WS-RGT
               IF WS-TOP <= WS-BOT
                   PERFORM VARYING WS-I FROM WS-RGT BY -1
                     UNTIL WS-I < WS-LFT
                       ADD 1 TO RESULT
                   END-PERFORM
                   SUBTRACT 1 FROM WS-BOT
               END-IF
               ADD 1 TO WS-LFT
               IF WS-LFT <= WS-RGT
                   PERFORM VARYING WS-I FROM WS-BOT BY -1
                     UNTIL WS-I < WS-TOP
                       ADD 1 TO RESULT
                   END-PERFORM
               END-IF
           END-PERFORM""",
    {"inputs": {"L-VALUES": [1, 2, 3, 4, 5, 6, 7, 8, 9], "L-R": 3, "L-C": 3},
     "expect": 9},
    ws=["       01 WS-I   PIC 9(4).",
        "       01 WS-TOP PIC 9(4).",
        "       01 WS-BOT PIC 9(4).",
        "       01 WS-LFT PIC 9(4).",
        "       01 WS-RGT PIC 9(4)."]))

# ── FINAL EXPANSION: STOCK TRADING & DP-STYLE ALGORITHMS ─────────────────────

# Max profit single transaction
A(custom(
    "HA-PROFIT-01", "max_profit_single", "base_conversion",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC 9(4)"),
     ("L-COUNT", "PIC 9(4)"),
     ("L-TARGET", "PIC 9(4)")],
    "PIC 9(4)",
    "DP-like: max profit from single buy-sell transaction.",
    """\
           MOVE L-VALUES(1) TO WS-MIN
           MOVE 0 TO RESULT
           PERFORM VARYING WS-I FROM 2 BY 1 UNTIL WS-I > L-COUNT
               IF L-VALUES(WS-I) < WS-MIN
                   MOVE L-VALUES(WS-I) TO WS-MIN
               ELSE
                   COMPUTE WS-PROFIT = L-VALUES(WS-I) - WS-MIN
                   IF WS-PROFIT > RESULT
                       MOVE WS-PROFIT TO RESULT
                   END-IF
               END-IF
           END-PERFORM""",
    {"inputs": {"L-VALUES": [7, 1, 5, 3, 6, 4], "L-COUNT": 6, "L-TARGET": 0},
     "expect": 5},
    ws=["       01 WS-I      PIC 9(4).",
        "       01 WS-MIN    PIC 9(4).",
        "       01 WS-PROFIT PIC 9(4)."]))

# Longest increasing run length
A(custom(
    "HA-LIS-01", "longest_increasing_run", "base_conversion",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC 9(4)"),
     ("L-COUNT", "PIC 9(4)"),
     ("L-TARGET", "PIC 9(4)")],
    "PIC 9(4)",
    "DP-like: length of longest consecutive increasing sequence.",
    """\
           MOVE 1 TO RESULT
           MOVE 1 TO WS-RUNLEN
           PERFORM VARYING WS-I FROM 2 BY 1 UNTIL WS-I > L-COUNT
               IF L-VALUES(WS-I) > L-VALUES(WS-I - 1)
                   ADD 1 TO WS-RUNLEN
               ELSE
                   IF WS-RUNLEN > RESULT
                       MOVE WS-RUNLEN TO RESULT
                   END-IF
                   MOVE 1 TO WS-RUNLEN
               END-IF
           END-PERFORM
           IF WS-RUNLEN > RESULT
               MOVE WS-RUNLEN TO RESULT
           END-IF""",
    {"inputs": {"L-VALUES": [10, 9, 2, 5, 3, 7, 8, 9], "L-COUNT": 8, "L-TARGET": 0},
     "expect": 4},
    ws=["       01 WS-I      PIC 9(4).",
        "       01 WS-RUNLEN PIC 9(4)."]))

# Jump game (can reach end)
A(custom(
    "HA-JUMP-01", "can_jump", "base_conversion",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC 9(4)"),
     ("L-COUNT", "PIC 9(4)"),
     ("L-TARGET", "PIC 9(4)")],
    "PIC 9(4)",
    "DP-like: can reach last index via jumps. 1=yes, 0=no.",
    """\
           MOVE 1 TO RESULT
           MOVE 1 TO WS-MAXIDX
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               IF WS-I > WS-MAXIDX
                   MOVE 0 TO RESULT
                   EXIT PERFORM
               END-IF
               IF WS-I = L-COUNT
                   EXIT PERFORM
               END-IF
               COMPUTE WS-REACH = WS-I + L-VALUES(WS-I)
               IF WS-REACH > WS-MAXIDX
                   MOVE WS-REACH TO WS-MAXIDX
               END-IF
           END-PERFORM""",
    {"inputs": {"L-VALUES": [2, 3, 1, 1, 4], "L-COUNT": 5, "L-TARGET": 0},
     "expect": 1},
    ws=["       01 WS-I      PIC 9(4).",
        "       01 WS-MAXIDX PIC 9(4).",
        "       01 WS-REACH  PIC 9(4)."]))

# Fibonacci number (Nth, small N)
A(custom(
    "HA-FIB-01", "fibonacci_nth", "base_conversion",
    [("L-N", "PIC 9(2)")],
    "PIC 9(4)",
    "DP-like: compute Nth Fibonacci number (0-indexed, F(0)=0).",
    """\
           MOVE 0 TO WS-A
           MOVE 1 TO WS-B
           MOVE WS-A TO RESULT
           IF L-N > 0
               MOVE 1 TO WS-IDX
               PERFORM UNTIL WS-IDX >= L-N
                   COMPUTE WS-C = WS-A + WS-B
                   MOVE WS-B TO WS-A
                   MOVE WS-C TO WS-B
                   MOVE WS-C TO RESULT
                   ADD 1 TO WS-IDX
               END-PERFORM
           END-IF""",
    {"inputs": {"L-N": 5},
     "expect": 5},
    ws=["       01 WS-A   PIC 9(4).",
        "       01 WS-B   PIC 9(4).",
        "       01 WS-C   PIC 9(4).",
        "       01 WS-IDX PIC 9(4)."]))

# Palindrome check (string segment)
A(custom(
    "HA-PALIN-01", "is_palindrome", "base_conversion",
    [("L-TEXT", "PIC X(10)")],
    "PIC 9(4)",
    "String: check if text is palindrome (1=yes, 0=no).",
    """\
           MOVE 1 TO RESULT
           MOVE 1 TO WS-L
           MOVE 10 TO WS-R
           PERFORM UNTIL L-TEXT(WS-R:1) NOT = SPACE
               SUBTRACT 1 FROM WS-R
           END-PERFORM
           PERFORM UNTIL WS-L >= WS-R
               IF L-TEXT(WS-L:1) NOT = L-TEXT(WS-R:1)
                   MOVE 0 TO RESULT
                   EXIT PERFORM
               END-IF
               ADD 1 TO WS-L
               SUBTRACT 1 FROM WS-R
           END-PERFORM""",
    {"inputs": {"L-TEXT": "racecar   "},
     "expect": 1},
    ws=["       01 WS-L PIC 9(4).",
        "       01 WS-R PIC 9(4)."]))

# Word break (simple)
A(custom(
    "HA-WBREK-01", "word_break_simple", "base_conversion",
    [("L-TEXT", "PIC X(10)")],
    "PIC 9(4)",
    "String: count valid space-separated words (words > 1 char).",
    """\
           MOVE 0 TO RESULT
           MOVE 0 TO WS-WLEN
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 10
               IF L-TEXT(WS-I:1) = SPACE
                   IF WS-WLEN > 1
                       ADD 1 TO RESULT
                   END-IF
                   MOVE 0 TO WS-WLEN
               ELSE
                   IF L-TEXT(WS-I:1) NOT = SPACE
                       ADD 1 TO WS-WLEN
                   END-IF
               END-IF
           END-PERFORM
           IF WS-WLEN > 1
               ADD 1 TO RESULT
           END-IF""",
    {"inputs": {"L-TEXT": "the quick "},
     "expect": 2},
    ws=["       01 WS-I    PIC 9(4).",
        "       01 WS-WLEN PIC 9(4)."]))

# Edit distance base case (string lengths differ by 1)
A(custom(
    "HA-EDIST-01", "edit_distance_simple", "base_conversion",
    [("L-A", "PIC X(5)"),
     ("L-B", "PIC X(5)")],
    "PIC 9(4)",
    "String: count char-by-char mismatches (edit distance proxy).",
    """\
           MOVE 0 TO RESULT
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 5
               IF L-A(WS-I:1) NOT = L-B(WS-I:1)
                   ADD 1 TO RESULT
               END-IF
           END-PERFORM""",
    {"inputs": {"L-A": "horse", "L-B": "horse"},
     "expect": 0},
    ws=["       01 WS-I PIC 9(4)."]))

# Repeated substring count
A(custom(
    "HA-REPSTR-01", "repeated_substring", "base_conversion",
    [("L-TEXT", "PIC X(8)")],
    "PIC 9(4)",
    "String: find pattern length if text is repeated (0 if not).",
    """\
           MOVE 0 TO RESULT
           MOVE 1 TO WS-LEN
           PERFORM UNTIL WS-LEN > 8
               IF FUNCTION MOD(8, WS-LEN) = 0
                   MOVE 1 TO WS-MATCH
                   PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 8
                       COMPUTE WS-J = FUNCTION MOD(WS-I - 1, WS-LEN) + 1
                       IF L-TEXT(WS-I:1) NOT = L-TEXT(WS-J:1)
                           MOVE 0 TO WS-MATCH
                           EXIT PERFORM
                       END-IF
                   END-PERFORM
                   IF WS-MATCH = 1
                       MOVE WS-LEN TO RESULT
                       EXIT PERFORM
                   END-IF
               END-IF
               ADD 1 TO WS-LEN
           END-PERFORM""",
    {"inputs": {"L-TEXT": "abababab"},
     "expect": 2},
    ws=["       01 WS-I     PIC 9(4).",
        "       01 WS-J     PIC 9(4).",
        "       01 WS-LEN   PIC 9(4).",
        "       01 WS-MATCH PIC 9(4)."]))

# ── FINAL VALIDATION AND REPORTING ─────────────────────────────────────────────

if __name__ == "__main__":
    import sys

    categories = {
        "binary_search": [],
        "two_pointer": [],
        "sliding_window": [],
        "base_conversion": [],
        "merge": [],
        "matrix": [],
    }

    for spec in HARD:
        domain = spec.get("domain", "unknown")
        if domain not in categories:
            categories[domain] = []
        categories[domain].append(spec)

    total_pass = 0
    total_fail = 0
    failed_specs = []

    print(f"\n{'='*70}")
    print(f"Validating {len(HARD)} hard algorithm archetypes...")
    print(f"{'='*70}\n")

    for spec in HARD:
        pid = spec["program_id"]
        # Check if result has OCCURS (list output)
        result_decl = spec["result"]["decl"]

        if "OCCURS" in result_decl:
            ok, msg = run_one_list(spec)
        else:
            ok, msg = run_one(spec)

        status = "PASS" if ok else "FAIL"
        print(f"[{status}] {pid:20s} | {msg}")

        if ok:
            total_pass += 1
        else:
            total_fail += 1
            failed_specs.append(pid)

    print(f"\n{'='*70}")
    print(f"SUMMARY: {total_pass}/{len(HARD)} validati")
    print(f"{'='*70}\n")

    for cat, specs in sorted(categories.items()):
        if specs:
            count = len(specs)
            pass_count = sum(1 for s in specs if (
                run_one_list(s)[0] if "OCCURS" in s["result"]["decl"]
                else run_one(s)[0]
            ))
            print(f"  {cat:20s}: {pass_count:2d}/{count:2d}")

    print(f"\n{'='*70}\n")

    if failed_specs:
        print(f"FAILED ({len(failed_specs)}):")
        for pid in failed_specs:
            print(f"  - {pid}")
        sys.exit(1)
    else:
        print("All archetypes PASS!")
        sys.exit(0)
