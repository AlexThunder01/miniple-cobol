"""
Archetipi COBOLEval "skill mirror" — runtime-verificati.

Questi archetipi insegnano al modello le abilità LOGICHE critiche che fallisce:
- Doppio loop per confrontare tutte le coppie (i < j)
- Sliding window su array
- Edge-case espliciti (array vuoto, divisione per zero, etc.)
- Parsing/tokenizzazione di stringhe
- Logica booleana composta con più condizioni

Ogni archetipi ha PROGRAM-ID, task, e nome DIVERSI da quelli in COBOLEval
per evitare contaminazione, ma la stessa ABILITÀ è esercitata.

Validatori:
  - run_one(spec): per output scalari (numero o stringa)
  - run_one_list(spec): per output OCCURS (lista di numeri)
"""

from __future__ import annotations

from builders import custom
from harness import run_one
from gen_lists import run_one_list


# ==================== DOPPIO LOOP / CONFRONTO COPPIE ====================

MIRRORS = [
    # 1. Conta coppie (i < j) dove sum(i,j) == K
    custom(
        "MIR-PAIR-SUM-K",
        "count_pairs_sum",
        "mirror",
        [
            ("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
            ("L-COUNT", "PIC 9(4)"),
            ("PAIR-SUM", "PIC S9(9)"),
        ],
        "PIC 9(4)",
        [
            "Conta coppie (i < j) dove L-VALUES[i] + L-VALUES[j] == PAIR-SUM.",
            ">>> count_pairs_sum([1, 2, 3, 4, 5], K=6)",
            "2 (1+5, 2+4)",
        ],
        (
            "           MOVE 0 TO RESULT\n"
            "           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I >= L-COUNT\n"
            "               COMPUTE WS-J = WS-I + 1\n"
            "               PERFORM UNTIL WS-J > L-COUNT\n"
            "                   IF L-VALUES(WS-I) + L-VALUES(WS-J) = PAIR-SUM\n"
            "                       ADD 1 TO RESULT\n"
            "                   END-IF\n"
            "                   ADD 1 TO WS-J\n"
            "               END-PERFORM\n"
            "           END-PERFORM"
        ),
        {"inputs": {"L-VALUES": [1, 2, 3, 4, 5], "L-COUNT": 5, "PAIR-SUM": 6},
         "expect": "2"},
        ws=["       01 WS-I   PIC 9(4).", "       01 WS-J   PIC 9(4)."],
    ),

    # 2. Max prodotto tra coppie distinte
    custom(
        "MIR-PAIR-PROD-MAX",
        "max_pair_product",
        "mirror",
        [
            ("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
            ("L-COUNT", "PIC 9(4)"),
        ],
        "PIC S9(9)",
        [
            "Massimo prodotto tra coppie di elementi distinti.",
            ">>> max_pair_product([2, 3, 5, 1])",
            "15 (3 * 5)",
        ],
        (
            "           MOVE -999999 TO RESULT\n"
            "           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I >= L-COUNT\n"
            "               COMPUTE WS-J = WS-I + 1\n"
            "               PERFORM UNTIL WS-J > L-COUNT\n"
            "                   COMPUTE WS-PROD = L-VALUES(WS-I) * L-VALUES(WS-J)\n"
            "                   IF WS-PROD > RESULT\n"
            "                       MOVE WS-PROD TO RESULT\n"
            "                   END-IF\n"
            "                   ADD 1 TO WS-J\n"
            "               END-PERFORM\n"
            "           END-PERFORM"
        ),
        {"inputs": {"L-VALUES": [2, 3, 5, 1], "L-COUNT": 4},
         "expect": "15"},
        ws=[
            "       01 WS-I   PIC 9(4).",
            "       01 WS-J   PIC 9(4).",
            "       01 WS-PROD PIC S9(9).",
        ],
    ),

    # 3. Conta coppie adiacenti uguali
    custom(
        "MIR-ADJACENT-EQUAL",
        "count_adjacent_eq",
        "mirror",
        [
            ("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
            ("L-COUNT", "PIC 9(4)"),
        ],
        "PIC 9(4)",
        [
            "Conta coppie (i, i+1) dove L-VALUES[i] == L-VALUES[i+1].",
            ">>> count_adjacent_eq([1, 1, 2, 2, 2, 3])",
            "3 (1-1, 2-2, 2-2)",
        ],
        (
            "           MOVE 0 TO RESULT\n"
            "           PERFORM VARYING WS-I FROM 1 BY 1\n"
            "               UNTIL WS-I >= L-COUNT\n"
            "               IF L-VALUES(WS-I) = L-VALUES(WS-I + 1)\n"
            "                   ADD 1 TO RESULT\n"
            "               END-IF\n"
            "           END-PERFORM"
        ),
        {"inputs": {"L-VALUES": [1, 1, 2, 2, 2, 3], "L-COUNT": 6},
         "expect": "3"},
        ws=["       01 WS-I   PIC 9(4)."],
    ),

    # 4. Esiste duplicato (0/1 booleano)
    custom(
        "MIR-HAS-DUPLICATE",
        "has_duplicate",
        "mirror",
        [
            ("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
            ("L-COUNT", "PIC 9(4)"),
        ],
        "PIC 9",
        [
            "Ritorna 1 se esiste almeno un duplicato, 0 altrimenti.",
            ">>> has_duplicate([1, 2, 3, 2])",
            "1",
        ],
        (
            "           MOVE 0 TO RESULT\n"
            "           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I >= L-COUNT\n"
            "               COMPUTE WS-J = WS-I + 1\n"
            "               PERFORM UNTIL WS-J > L-COUNT\n"
            "                   IF L-VALUES(WS-I) = L-VALUES(WS-J)\n"
            "                       MOVE 1 TO RESULT\n"
            "                   END-IF\n"
            "                   ADD 1 TO WS-J\n"
            "               END-PERFORM\n"
            "           END-PERFORM"
        ),
        {"inputs": {"L-VALUES": [1, 2, 3, 2], "L-COUNT": 4},
         "expect": "1"},
        ws=["       01 WS-I   PIC 9(4).", "       01 WS-J   PIC 9(4)."],
    ),

    # 5. Conta inversioni: i < j ma L-VALUES[i] > L-VALUES[j]
    custom(
        "MIR-COUNT-INVERSIONS",
        "count_inversions",
        "mirror",
        [
            ("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
            ("L-COUNT", "PIC 9(4)"),
        ],
        "PIC 9(4)",
        [
            "Conta inversioni: coppie (i<j) dove L-VALUES[i] > L-VALUES[j].",
            ">>> count_inversions([3, 1, 2])",
            "2 (3>1, 3>2)",
        ],
        (
            "           MOVE 0 TO RESULT\n"
            "           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I >= L-COUNT\n"
            "               COMPUTE WS-J = WS-I + 1\n"
            "               PERFORM UNTIL WS-J > L-COUNT\n"
            "                   IF L-VALUES(WS-I) > L-VALUES(WS-J)\n"
            "                       ADD 1 TO RESULT\n"
            "                   END-IF\n"
            "                   ADD 1 TO WS-J\n"
            "               END-PERFORM\n"
            "           END-PERFORM"
        ),
        {"inputs": {"L-VALUES": [3, 1, 2], "L-COUNT": 3},
         "expect": "2"},
        ws=["       01 WS-I   PIC 9(4).", "       01 WS-J   PIC 9(4)."],
    ),

    # 6. Conta coppie con differenza esatta K
    custom(
        "MIR-PAIR-DIFF-K",
        "count_pairs_diff",
        "mirror",
        [
            ("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
            ("L-COUNT", "PIC 9(4)"),
            ("DIFF-K", "PIC S9(9)"),
        ],
        "PIC 9(4)",
        [
            "Conta coppie (i<j) dove |L-VALUES[i] - L-VALUES[j]| == DIFF-K.",
            ">>> count_pairs_diff([1, 3, 4, 6], K=2)",
            "2 (1-3, 4-6)",
        ],
        (
            "           MOVE 0 TO RESULT\n"
            "           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I >= L-COUNT\n"
            "               COMPUTE WS-J = WS-I + 1\n"
            "               PERFORM UNTIL WS-J > L-COUNT\n"
            "                   COMPUTE WS-DIFF = FUNCTION ABS\n"
            "                       (L-VALUES(WS-I) - L-VALUES(WS-J))\n"
            "                   IF WS-DIFF = DIFF-K\n"
            "                       ADD 1 TO RESULT\n"
            "                   END-IF\n"
            "                   ADD 1 TO WS-J\n"
            "               END-PERFORM\n"
            "           END-PERFORM"
        ),
        {"inputs": {"L-VALUES": [1, 3, 4, 6], "L-COUNT": 4, "DIFF-K": 2},
         "expect": "2"},
        ws=[
            "       01 WS-I   PIC 9(4).",
            "       01 WS-J   PIC 9(4).",
            "       01 WS-DIFF PIC 9(9).",
        ],
    ),

    # 7. Distanza minima tra due elementi distinti
    custom(
        "MIR-CLOSEST-PAIR",
        "closest_pair_dist",
        "mirror",
        [
            ("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
            ("L-COUNT", "PIC 9(4)"),
        ],
        "PIC 9(9)",
        [
            "Minima distanza assoluta tra coppie di elementi distinti.",
            ">>> closest_pair_dist([5, 1, 8, 2])",
            "1 (1-2)",
        ],
        (
            "           MOVE 999999 TO RESULT\n"
            "           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I >= L-COUNT\n"
            "               COMPUTE WS-J = WS-I + 1\n"
            "               PERFORM UNTIL WS-J > L-COUNT\n"
            "                   COMPUTE WS-DIFF = FUNCTION ABS\n"
            "                       (L-VALUES(WS-I) - L-VALUES(WS-J))\n"
            "                   IF WS-DIFF < RESULT\n"
            "                       MOVE WS-DIFF TO RESULT\n"
            "                   END-IF\n"
            "                   ADD 1 TO WS-J\n"
            "               END-PERFORM\n"
            "           END-PERFORM"
        ),
        {"inputs": {"L-VALUES": [5, 1, 8, 2], "L-COUNT": 4},
         "expect": "1"},
        ws=[
            "       01 WS-I   PIC 9(4).",
            "       01 WS-J   PIC 9(4).",
            "       01 WS-DIFF PIC 9(9).",
        ],
    ),

    # 8. Tutti elementi in coppia sono distinti (0/1)
    custom(
        "MIR-ALL-PAIRS-UNIQUE",
        "all_pairs_unique",
        "mirror",
        [
            ("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
            ("L-COUNT", "PIC 9(4)"),
        ],
        "PIC 9",
        [
            "Ritorna 1 se ogni coppia (i<j) ha valori diversi, 0 se trovato un pair uguale.",
            ">>> all_pairs_unique([1, 2, 3, 4])",
            "1",
        ],
        (
            "           MOVE 1 TO RESULT\n"
            "           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I >= L-COUNT\n"
            "               COMPUTE WS-J = WS-I + 1\n"
            "               PERFORM UNTIL WS-J > L-COUNT\n"
            "                   IF L-VALUES(WS-I) = L-VALUES(WS-J)\n"
            "                       MOVE 0 TO RESULT\n"
            "                   END-IF\n"
            "                   ADD 1 TO WS-J\n"
            "               END-PERFORM\n"
            "           END-PERFORM"
        ),
        {"inputs": {"L-VALUES": [1, 2, 3, 4], "L-COUNT": 4},
         "expect": "1"},
        ws=["       01 WS-I   PIC 9(4).", "       01 WS-J   PIC 9(4)."],
    ),

    # ==================== SLIDING WINDOW ====================

    # 9. Massima somma di window di size K
    custom(
        "MIR-MAX-SUM-WINDOW",
        "max_sum_window",
        "mirror",
        [
            ("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
            ("L-COUNT", "PIC 9(4)"),
            ("WINDOW-K", "PIC 9(4)"),
        ],
        "PIC S9(9)",
        [
            "Massima somma di una finestra di K elementi consecutivi.",
            ">>> max_sum_window([1, 2, 3, 4, 5], K=3)",
            "12 (3+4+5)",
        ],
        (
            "           MOVE -999999 TO RESULT\n"
            "           PERFORM VARYING WS-I FROM 1 BY 1\n"
            "               UNTIL WS-I + WINDOW-K - 1 > L-COUNT\n"
            "               MOVE 0 TO WS-SUM\n"
            "               PERFORM VARYING WS-J FROM 0 BY 1\n"
            "                   UNTIL WS-J >= WINDOW-K\n"
            "                   COMPUTE WS-IDX = WS-I + WS-J\n"
            "                   ADD L-VALUES(WS-IDX) TO WS-SUM\n"
            "               END-PERFORM\n"
            "               IF WS-SUM > RESULT\n"
            "                   MOVE WS-SUM TO RESULT\n"
            "               END-IF\n"
            "           END-PERFORM"
        ),
        {"inputs": {"L-VALUES": [1, 2, 3, 4, 5], "L-COUNT": 5, "WINDOW-K": 3},
         "expect": "12"},
        ws=[
            "       01 WS-I   PIC 9(4).",
            "       01 WS-J   PIC 9(4).",
            "       01 WS-SUM PIC S9(9).",
            "       01 WS-IDX PIC 9(4).",
        ],
    ),

    # 10. Minimo in ogni finestra di size K (restituisce lista)
    custom(
        "MIR-MIN-IN-WINDOWS",
        "min_in_windows",
        "mirror",
        [
            ("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
            ("L-COUNT", "PIC 9(4)"),
            ("WINDOW-K", "PIC 9(4)"),
        ],
        "OCCURS 100 TIMES INDEXED BY NJ PIC S9(10)",
        [
            "Per ogni finestra di K elementi, restituisce il minimo.",
            ">>> min_in_windows([3, 1, 4, 1, 5], K=3)",
            "[1, 1, 1] (min(3,1,4)=1, min(1,4,1)=1, min(4,1,5)=1)",
        ],
        (
            "           MOVE 0 TO WS-OUT-IDX\n"
            "           PERFORM VARYING WS-I FROM 1 BY 1\n"
            "               UNTIL WS-I + WINDOW-K - 1 > L-COUNT\n"
            "               MOVE 999999 TO WS-MIN\n"
            "               PERFORM VARYING WS-J FROM 0 BY 1\n"
            "                   UNTIL WS-J >= WINDOW-K\n"
            "                   COMPUTE WS-IDX = WS-I + WS-J\n"
            "                   IF L-VALUES(WS-IDX) < WS-MIN\n"
            "                       MOVE L-VALUES(WS-IDX) TO WS-MIN\n"
            "                   END-IF\n"
            "               END-PERFORM\n"
            "               ADD 1 TO WS-OUT-IDX\n"
            "               MOVE WS-MIN TO RESULT(WS-OUT-IDX)\n"
            "           END-PERFORM"
        ),
        {"inputs": {"L-VALUES": [3, 1, 4, 1, 5], "L-COUNT": 5, "WINDOW-K": 3},
         "expect": [1, 1, 1]},
        ws=[
            "       01 WS-I   PIC 9(4).",
            "       01 WS-J   PIC 9(4).",
            "       01 WS-MIN PIC S9(9).",
            "       01 WS-IDX PIC 9(4).",
            "       01 WS-OUT-IDX PIC 9(4).",
        ],
    ),

    # 11. Conta finestre con somma > THRESHOLD
    custom(
        "MIR-COUNT-WINDOWS-ABOVE",
        "count_windows_above",
        "mirror",
        [
            ("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
            ("L-COUNT", "PIC 9(4)"),
            ("WINDOW-K", "PIC 9(4)"),
            ("THRESHOLD", "PIC S9(9)"),
        ],
        "PIC 9(4)",
        [
            "Conta quante finestre di K elementi hanno somma > THRESHOLD.",
            ">>> count_windows_above([1, 2, 3, 4, 5], K=2, T=5)",
            "3 (1+2=3 no, 2+3=5 no, 3+4=7 si, 4+5=9 si)",
        ],
        (
            "           MOVE 0 TO RESULT\n"
            "           PERFORM VARYING WS-I FROM 1 BY 1\n"
            "               UNTIL WS-I + WINDOW-K - 1 > L-COUNT\n"
            "               MOVE 0 TO WS-SUM\n"
            "               PERFORM VARYING WS-J FROM 0 BY 1\n"
            "                   UNTIL WS-J >= WINDOW-K\n"
            "                   COMPUTE WS-IDX = WS-I + WS-J\n"
            "                   ADD L-VALUES(WS-IDX) TO WS-SUM\n"
            "               END-PERFORM\n"
            "               IF WS-SUM > THRESHOLD\n"
            "                   ADD 1 TO RESULT\n"
            "               END-IF\n"
            "           END-PERFORM"
        ),
        {"inputs": {
            "L-VALUES": [1, 2, 3, 4, 5],
            "L-COUNT": 5,
            "WINDOW-K": 2,
            "THRESHOLD": 5,
        },
         "expect": "2"},
        ws=[
            "       01 WS-I   PIC 9(4).",
            "       01 WS-J   PIC 9(4).",
            "       01 WS-SUM PIC S9(9).",
            "       01 WS-IDX PIC 9(4).",
        ],
    ),

    # 12. Lunghezza massima di sub-array tutto positivo
    custom(
        "MIR-LONGEST-POS-WINDOW",
        "longest_positive_subarray",
        "mirror",
        [
            ("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
            ("L-COUNT", "PIC 9(4)"),
        ],
        "PIC 9(4)",
        [
            "Lunghezza massima di una sottosequenza contigua di elementi > 0.",
            ">>> longest_positive([1, -1, 2, 3, -2, 4, 5])",
            "2 (2+3)",
        ],
        (
            "           MOVE 0 TO RESULT\n"
            "           MOVE 0 TO WS-CURRENT\n"
            "           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT\n"
            "               IF L-VALUES(WS-I) > 0\n"
            "                   ADD 1 TO WS-CURRENT\n"
            "               ELSE\n"
            "                   IF WS-CURRENT > RESULT\n"
            "                       MOVE WS-CURRENT TO RESULT\n"
            "                   END-IF\n"
            "                   MOVE 0 TO WS-CURRENT\n"
            "               END-IF\n"
            "           END-PERFORM\n"
            "           IF WS-CURRENT > RESULT\n"
            "               MOVE WS-CURRENT TO RESULT\n"
            "           END-IF"
        ),
        {"inputs": {"L-VALUES": [1, -1, 2, 3, -2, 4, 5], "L-COUNT": 7},
         "expect": "2"},
        ws=["       01 WS-I   PIC 9(4).", "       01 WS-CURRENT PIC 9(4)."],
    ),

    # ==================== EDGE-CASE ESPLICITI ====================

    # 13. Divisione sicura: ritorna 0 se Y=0
    custom(
        "MIR-SAFE-DIVIDE",
        "safe_divide",
        "mirror",
        [
            ("NUMERATOR", "PIC S9(9)"),
            ("DENOMINATOR", "PIC S9(9)"),
        ],
        "PIC S9(9)",
        [
            "X / Y, ritorna 0 se Y=0.",
            ">>> safe_divide(10, 2)",
            "5",
        ],
        (
            "           IF DENOMINATOR = 0\n"
            "               MOVE 0 TO RESULT\n"
            "           ELSE\n"
            "               COMPUTE RESULT = NUMERATOR / DENOMINATOR\n"
            "           END-IF"
        ),
        {"inputs": {"NUMERATOR": 10, "DENOMINATOR": 2}, "expect": "5"},
    ),

    # 14. Media sicura: array count, ritorna 0 se count=0
    custom(
        "MIR-SAFE-AVG",
        "safe_average",
        "mirror",
        [
            ("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
            ("L-COUNT", "PIC 9(4)"),
        ],
        "PIC S9(9)",
        [
            "Media elementi, ritorna 0 se array vuoto.",
            ">>> safe_average([2, 4, 6], count=3)",
            "4",
        ],
        (
            "           IF L-COUNT = 0\n"
            "               MOVE 0 TO RESULT\n"
            "           ELSE\n"
            "               MOVE 0 TO WS-SUM\n"
            "               PERFORM VARYING WS-I FROM 1 BY 1\n"
            "                   UNTIL WS-I > L-COUNT\n"
            "                   ADD L-VALUES(WS-I) TO WS-SUM\n"
            "               END-PERFORM\n"
            "               COMPUTE RESULT = WS-SUM / L-COUNT\n"
            "           END-IF"
        ),
        {"inputs": {"L-VALUES": [2, 4, 6], "L-COUNT": 3}, "expect": "4"},
        ws=["       01 WS-I   PIC 9(4).", "       01 WS-SUM PIC S9(9)."],
    ),

    # 15. Max sicuro: sentinella -999999 se array vuoto
    custom(
        "MIR-SAFE-MAX",
        "safe_max",
        "mirror",
        [
            ("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
            ("L-COUNT", "PIC 9(4)"),
        ],
        "PIC S9(9)",
        [
            "Massimo elemento, ritorna -999999 se array vuoto.",
            ">>> safe_max([3, 1, 4], count=3)",
            "4",
        ],
        (
            "           IF L-COUNT = 0\n"
            "               MOVE -999999 TO RESULT\n"
            "           ELSE\n"
            "               MOVE L-VALUES(1) TO RESULT\n"
            "               PERFORM VARYING WS-I FROM 2 BY 1\n"
            "                   UNTIL WS-I > L-COUNT\n"
            "                   IF L-VALUES(WS-I) > RESULT\n"
            "                       MOVE L-VALUES(WS-I) TO RESULT\n"
            "                   END-IF\n"
            "               END-PERFORM\n"
            "           END-IF"
        ),
        {"inputs": {"L-VALUES": [3, 1, 4], "L-COUNT": 3}, "expect": "4"},
        ws=["       01 WS-I   PIC 9(4)."],
    ),

    # 16. Primo elemento o default (0 se array vuoto)
    custom(
        "MIR-FIRST-OR-DEFAULT",
        "first_or_zero",
        "mirror",
        [
            ("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
            ("L-COUNT", "PIC 9(4)"),
        ],
        "PIC S9(9)",
        [
            "Primo elemento, 0 se array vuoto.",
            ">>> first_or_default([5, 2, 1], count=3)",
            "5",
        ],
        (
            "           IF L-COUNT = 0\n"
            "               MOVE 0 TO RESULT\n"
            "           ELSE\n"
            "               MOVE L-VALUES(1) TO RESULT\n"
            "           END-IF"
        ),
        {"inputs": {"L-VALUES": [5, 2, 1], "L-COUNT": 3}, "expect": "5"},
    ),

    # 17. Ultimo elemento o 0 se array vuoto
    custom(
        "MIR-LAST-OR-ZERO",
        "last_or_zero",
        "mirror",
        [
            ("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
            ("L-COUNT", "PIC 9(4)"),
        ],
        "PIC S9(9)",
        [
            "Ultimo elemento, 0 se array vuoto.",
            ">>> last_or_zero([5, 2, 1], count=3)",
            "1",
        ],
        (
            "           IF L-COUNT = 0\n"
            "               MOVE 0 TO RESULT\n"
            "           ELSE\n"
            "               MOVE L-VALUES(L-COUNT) TO RESULT\n"
            "           END-IF"
        ),
        {"inputs": {"L-VALUES": [5, 2, 1], "L-COUNT": 3}, "expect": "1"},
    ),

    # 18. Sum / count sicuro (0 se count=0)
    custom(
        "MIR-SUM-OVER-COUNT",
        "sum_over_count",
        "mirror",
        [
            ("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
            ("L-COUNT", "PIC 9(4)"),
        ],
        "PIC S9(9)",
        [
            "Somma / count, ritorna 0 se count=0.",
            ">>> sum_over_count([10, 20, 30], count=3)",
            "20",
        ],
        (
            "           IF L-COUNT = 0\n"
            "               MOVE 0 TO RESULT\n"
            "           ELSE\n"
            "               MOVE 0 TO WS-SUM\n"
            "               PERFORM VARYING WS-I FROM 1 BY 1\n"
            "                   UNTIL WS-I > L-COUNT\n"
            "                   ADD L-VALUES(WS-I) TO WS-SUM\n"
            "               END-PERFORM\n"
            "               COMPUTE RESULT = WS-SUM / L-COUNT\n"
            "           END-IF"
        ),
        {"inputs": {"L-VALUES": [10, 20, 30], "L-COUNT": 3}, "expect": "20"},
        ws=["       01 WS-I   PIC 9(4).", "       01 WS-SUM PIC S9(9)."],
    ),

    # ==================== PARSING / TOKENIZZAZIONE STRINGA ====================

    # 19. Conta token separati da space
    custom(
        "MIR-COUNT-TOKENS-SPACE",
        "count_tokens",
        "mirror",
        [("L-TEXT", "PIC X(100)")],
        "PIC 9(4)",
        [
            "Conta token (parole) separate da space in stringa.",
            ">>> count_tokens('hello world test')",
            "3",
        ],
        (
            "           MOVE 0 TO RESULT\n"
            "           MOVE 0 TO WS-IN-TOKEN\n"
            "           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 100\n"
            "               IF L-TEXT(WS-I:1) NOT = SPACE\n"
            "                   IF WS-IN-TOKEN = 0\n"
            "                       ADD 1 TO RESULT\n"
            "                       MOVE 1 TO WS-IN-TOKEN\n"
            "                   END-IF\n"
            "               ELSE\n"
            "                   MOVE 0 TO WS-IN-TOKEN\n"
            "               END-IF\n"
            "           END-PERFORM"
        ),
        {"inputs": {"L-TEXT": "hello world test"}, "expect": "3"},
        ws=["       01 WS-I   PIC 9(4).", "       01 WS-IN-TOKEN PIC 9."],
    ),

    # 20. Somma di numeri space-separated in stringa
    custom(
        "MIR-SUM-NUMS-SPACE",
        "sum_numbers_space",
        "mirror",
        [("L-TEXT", "PIC X(100)")],
        "PIC S9(9)",
        [
            "Somma di numeri separati da space in stringa (es: '1 2 3').",
            ">>> sum_numbers_space('1 2 3')",
            "6",
        ],
        (
            "           MOVE 0 TO RESULT\n"
            "           MOVE 0 TO WS-NUM\n"
            "           MOVE 0 TO WS-IN-NUM\n"
            "           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 100\n"
            "               EVALUATE TRUE\n"
            "                   WHEN L-TEXT(WS-I:1) >= '0' AND\n"
            "                       L-TEXT(WS-I:1) <= '9'\n"
            "                       COMPUTE WS-DIGIT =\n"
            "                           FUNCTION ORD(L-TEXT(WS-I:1))\n"
            "                           - FUNCTION ORD('0')\n"
            "                       COMPUTE WS-NUM = WS-NUM * 10 +\n"
            "                           WS-DIGIT\n"
            "                       MOVE 1 TO WS-IN-NUM\n"
            "                   WHEN WS-IN-NUM = 1\n"
            "                       ADD WS-NUM TO RESULT\n"
            "                       MOVE 0 TO WS-NUM\n"
            "                       MOVE 0 TO WS-IN-NUM\n"
            "               END-EVALUATE\n"
            "           END-PERFORM\n"
            "           IF WS-IN-NUM = 1\n"
            "               ADD WS-NUM TO RESULT\n"
            "           END-IF"
        ),
        {"inputs": {"L-TEXT": "1 2 3"}, "expect": "6"},
        ws=[
            "       01 WS-I   PIC 9(4).",
            "       01 WS-NUM PIC S9(9).",
            "       01 WS-IN-NUM PIC 9.",
            "       01 WS-DIGIT PIC 9.",
        ],
    ),

    # 21. Massimo numero space-separated
    custom(
        "MIR-MAX-NUM-SPACE",
        "max_number_space",
        "mirror",
        [("L-TEXT", "PIC X(100)")],
        "PIC S9(9)",
        [
            "Massimo numero in stringa space-separated.",
            ">>> max_number_space('5 3 8 2')",
            "8",
        ],
        (
            "           MOVE -999999 TO RESULT\n"
            "           MOVE 0 TO WS-NUM\n"
            "           MOVE 0 TO WS-IN-NUM\n"
            "           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 100\n"
            "               EVALUATE TRUE\n"
            "                   WHEN L-TEXT(WS-I:1) >= '0' AND\n"
            "                       L-TEXT(WS-I:1) <= '9'\n"
            "                       COMPUTE WS-DIGIT =\n"
            "                           FUNCTION ORD(L-TEXT(WS-I:1))\n"
            "                           - FUNCTION ORD('0')\n"
            "                       COMPUTE WS-NUM = WS-NUM * 10 +\n"
            "                           WS-DIGIT\n"
            "                       MOVE 1 TO WS-IN-NUM\n"
            "                   WHEN WS-IN-NUM = 1\n"
            "                       IF WS-NUM > RESULT\n"
            "                           MOVE WS-NUM TO RESULT\n"
            "                       END-IF\n"
            "                       MOVE 0 TO WS-NUM\n"
            "                       MOVE 0 TO WS-IN-NUM\n"
            "               END-EVALUATE\n"
            "           END-PERFORM\n"
            "           IF WS-IN-NUM = 1 AND WS-NUM > RESULT\n"
            "               MOVE WS-NUM TO RESULT\n"
            "           END-IF"
        ),
        {"inputs": {"L-TEXT": "5 3 8 2"}, "expect": "8"},
        ws=[
            "       01 WS-I   PIC 9(4).",
            "       01 WS-NUM PIC S9(9).",
            "       01 WS-IN-NUM PIC 9.",
            "       01 WS-DIGIT PIC 9.",
        ],
    ),

    # 22. Conta occorrenze di character
    custom(
        "MIR-COUNT-CHAR-FREQ",
        "count_char",
        "mirror",
        [
            ("L-TEXT", "PIC X(100)"),
            ("TARGET-CHAR", "PIC X"),
        ],
        "PIC 9(4)",
        [
            "Conta quante volte TARGET-CHAR appare in L-TEXT.",
            ">>> count_char('hello', 'l')",
            "2",
        ],
        (
            "           MOVE 0 TO RESULT\n"
            "           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 100\n"
            "               IF L-TEXT(WS-I:1) = TARGET-CHAR\n"
            "                   ADD 1 TO RESULT\n"
            "               END-IF\n"
            "           END-PERFORM"
        ),
        {"inputs": {"L-TEXT": "hello", "TARGET-CHAR": "l"}, "expect": "2"},
        ws=["       01 WS-I   PIC 9(4)."],
    ),

    # 23. Conta cifre (0-9) in stringa
    custom(
        "MIR-DIGIT-COUNT",
        "count_digits",
        "mirror",
        [("L-TEXT", "PIC X(100)")],
        "PIC 9(4)",
        [
            "Conta quante cifre 0-9 appare in L-TEXT.",
            ">>> count_digits('abc123def')",
            "3",
        ],
        (
            "           MOVE 0 TO RESULT\n"
            "           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 100\n"
            "               IF L-TEXT(WS-I:1) >= '0' AND <= '9'\n"
            "                   ADD 1 TO RESULT\n"
            "               END-IF\n"
            "           END-PERFORM"
        ),
        {"inputs": {"L-TEXT": "abc123def"}, "expect": "3"},
        ws=["       01 WS-I   PIC 9(4)."],
    ),

    # ==================== LOGICA BOOLEANA COMPOSTA ====================

    # 24. Tutti elementi > 0 (0/1 booleano)
    custom(
        "MIR-ALL-POSITIVE",
        "all_positive",
        "mirror",
        [
            ("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
            ("L-COUNT", "PIC 9(4)"),
        ],
        "PIC 9",
        [
            "Ritorna 1 se TUTTI elementi > 0, 0 altrimenti.",
            ">>> all_positive([1, 2, 3])",
            "1",
        ],
        (
            "           MOVE 1 TO RESULT\n"
            "           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT\n"
            "               IF L-VALUES(WS-I) <= 0\n"
            "                   MOVE 0 TO RESULT\n"
            "               END-IF\n"
            "           END-PERFORM"
        ),
        {"inputs": {"L-VALUES": [1, 2, 3], "L-COUNT": 3}, "expect": "1"},
        ws=["       01 WS-I   PIC 9(4)."],
    ),

    # 25. Almeno un elemento < 0 (0/1 booleano)
    custom(
        "MIR-ANY-NEGATIVE",
        "any_negative",
        "mirror",
        [
            ("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
            ("L-COUNT", "PIC 9(4)"),
        ],
        "PIC 9",
        [
            "Ritorna 1 se ALMENO un elemento < 0, 0 altrimenti.",
            ">>> any_negative([1, -2, 3])",
            "1",
        ],
        (
            "           MOVE 0 TO RESULT\n"
            "           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT\n"
            "               IF L-VALUES(WS-I) < 0\n"
            "                   MOVE 1 TO RESULT\n"
            "               END-IF\n"
            "           END-PERFORM"
        ),
        {"inputs": {"L-VALUES": [1, -2, 3], "L-COUNT": 3}, "expect": "1"},
        ws=["       01 WS-I   PIC 9(4)."],
    ),

    # 26. Esattamente uno zero (0/1 booleano)
    custom(
        "MIR-EXACTLY-ONE-ZERO",
        "exactly_one_zero",
        "mirror",
        [
            ("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
            ("L-COUNT", "PIC 9(4)"),
        ],
        "PIC 9",
        [
            "Ritorna 1 se ESATTAMENTE un elemento = 0, 0 altrimenti.",
            ">>> exactly_one_zero([1, 0, 3])",
            "1",
        ],
        (
            "           MOVE 0 TO WS-ZERO-COUNT\n"
            "           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT\n"
            "               IF L-VALUES(WS-I) = 0\n"
            "                   ADD 1 TO WS-ZERO-COUNT\n"
            "               END-IF\n"
            "           END-PERFORM\n"
            "           IF WS-ZERO-COUNT = 1\n"
            "               MOVE 1 TO RESULT\n"
            "           ELSE\n"
            "               MOVE 0 TO RESULT\n"
            "           END-IF"
        ),
        {"inputs": {"L-VALUES": [1, 0, 3], "L-COUNT": 3}, "expect": "1"},
        ws=["       01 WS-I   PIC 9(4).", "       01 WS-ZERO-COUNT PIC 9(4)."],
    ),

    # 27. Maggioranza positiva (0/1: più della metà positivi)
    custom(
        "MIR-MAJORITY-POSITIVE",
        "majority_positive",
        "mirror",
        [
            ("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
            ("L-COUNT", "PIC 9(4)"),
        ],
        "PIC 9",
        [
            "Ritorna 1 se PIÙ DELLA METÀ elementi > 0, 0 altrimenti.",
            ">>> majority_positive([1, 2, -1])",
            "1 (2 su 3 positivi)",
        ],
        (
            "           MOVE 0 TO WS-POS-COUNT\n"
            "           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT\n"
            "               IF L-VALUES(WS-I) > 0\n"
            "                   ADD 1 TO WS-POS-COUNT\n"
            "               END-IF\n"
            "           END-PERFORM\n"
            "           COMPUTE WS-HALF = L-COUNT / 2\n"
            "           IF WS-POS-COUNT > WS-HALF\n"
            "               MOVE 1 TO RESULT\n"
            "           ELSE\n"
            "               MOVE 0 TO RESULT\n"
            "           END-IF"
        ),
        {"inputs": {"L-VALUES": [1, 2, -1], "L-COUNT": 3}, "expect": "1"},
        ws=[
            "       01 WS-I   PIC 9(4).",
            "       01 WS-POS-COUNT PIC 9(4).",
            "       01 WS-HALF PIC 9(4).",
        ],
    ),

    # 28. Tutti stesso segno (0/1: tutti >=0 oppure tutti <=0)
    custom(
        "MIR-ALL-SAME-SIGN",
        "all_same_sign",
        "mirror",
        [
            ("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
            ("L-COUNT", "PIC 9(4)"),
        ],
        "PIC 9",
        [
            "Ritorna 1 se TUTTI stesso segno (tutti >=0 o tutti <=0), 0 altrimenti.",
            ">>> all_same_sign([1, 2, 3])",
            "1",
        ],
        (
            "           MOVE 1 TO WS-ALL-NEG\n"
            "           MOVE 1 TO WS-ALL-POS\n"
            "           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT\n"
            "               IF L-VALUES(WS-I) < 0\n"
            "                   MOVE 0 TO WS-ALL-POS\n"
            "               ELSE\n"
            "                   MOVE 0 TO WS-ALL-NEG\n"
            "               END-IF\n"
            "           END-PERFORM\n"
            "           IF WS-ALL-NEG = 1 OR WS-ALL-POS = 1\n"
            "               MOVE 1 TO RESULT\n"
            "           ELSE\n"
            "               MOVE 0 TO RESULT\n"
            "           END-IF"
        ),
        {"inputs": {"L-VALUES": [1, 2, 3], "L-COUNT": 3}, "expect": "1"},
        ws=[
            "       01 WS-I   PIC 9(4).",
            "       01 WS-ALL-NEG PIC 9.",
            "       01 WS-ALL-POS PIC 9.",
        ],
    ),

    # 29. Tutti pari (0/1 booleano)
    custom(
        "MIR-ALL-EVEN",
        "all_even",
        "mirror",
        [
            ("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
            ("L-COUNT", "PIC 9(4)"),
        ],
        "PIC 9",
        [
            "Ritorna 1 se TUTTI elementi pari, 0 altrimenti.",
            ">>> all_even([2, 4, 6])",
            "1",
        ],
        (
            "           MOVE 1 TO RESULT\n"
            "           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT\n"
            "               COMPUTE WS-MOD = FUNCTION MOD(L-VALUES(WS-I), 2)\n"
            "               IF WS-MOD NOT = 0\n"
            "                   MOVE 0 TO RESULT\n"
            "               END-IF\n"
            "           END-PERFORM"
        ),
        {"inputs": {"L-VALUES": [2, 4, 6], "L-COUNT": 3}, "expect": "1"},
        ws=["       01 WS-I   PIC 9(4).", "       01 WS-MOD PIC 9."],
    ),

    # 30. Esiste duplicato (0/1 booleano, da differenziare da MIR-HAS-DUPLICATE con una abilità simile)
    custom(
        "MIR-ANY-DUPLICATE",
        "any_duplicate",
        "mirror",
        [
            ("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
            ("L-COUNT", "PIC 9(4)"),
        ],
        "PIC 9",
        [
            "Ritorna 1 se ALMENO un duplicato esiste, 0 altrimenti (variante di MIR-HAS-DUPLICATE).",
            ">>> any_duplicate([1, 1, 2])",
            "1",
        ],
        (
            "           MOVE 0 TO RESULT\n"
            "           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I >= L-COUNT\n"
            "               COMPUTE WS-J = WS-I + 1\n"
            "               PERFORM UNTIL WS-J > L-COUNT\n"
            "                   IF L-VALUES(WS-I) = L-VALUES(WS-J)\n"
            "                       MOVE 1 TO RESULT\n"
            "                   END-IF\n"
            "                   ADD 1 TO WS-J\n"
            "               END-PERFORM\n"
            "           END-PERFORM"
        ),
        {"inputs": {"L-VALUES": [1, 1, 2], "L-COUNT": 3}, "expect": "1"},
        ws=["       01 WS-I   PIC 9(4).", "       01 WS-J   PIC 9(4)."],
    ),

    # ==================== EXTRA: COMBINAZIONI SOFT ====================

    # 31. Count positivo + negativo
    custom(
        "MIR-COUNT-POS-NEG",
        "count_pos_neg",
        "mirror",
        [
            ("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
            ("L-COUNT", "PIC 9(4)"),
        ],
        "PIC 9(4)",
        [
            "Conta elementi: quanti > 0 (ritorna il count di positivi).",
            ">>> count_pos_neg([1, -2, 3])",
            "2",
        ],
        (
            "           MOVE 0 TO RESULT\n"
            "           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT\n"
            "               IF L-VALUES(WS-I) > 0\n"
            "                   ADD 1 TO RESULT\n"
            "               END-IF\n"
            "           END-PERFORM"
        ),
        {"inputs": {"L-VALUES": [1, -2, 3], "L-COUNT": 3}, "expect": "2"},
        ws=["       01 WS-I   PIC 9(4)."],
    ),

    # 32. Sum array safe (ritorna 0 se array vuoto)
    custom(
        "MIR-SUM-SAFE",
        "sum_safe",
        "mirror",
        [
            ("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
            ("L-COUNT", "PIC 9(4)"),
        ],
        "PIC S9(9)",
        [
            "Somma elementi array, 0 se vuoto.",
            ">>> sum_safe([1, 2, 3], count=3)",
            "6",
        ],
        (
            "           IF L-COUNT = 0\n"
            "               MOVE 0 TO RESULT\n"
            "           ELSE\n"
            "               MOVE 0 TO RESULT\n"
            "               PERFORM VARYING WS-I FROM 1 BY 1\n"
            "                   UNTIL WS-I > L-COUNT\n"
            "                   ADD L-VALUES(WS-I) TO RESULT\n"
            "               END-PERFORM\n"
            "           END-IF"
        ),
        {"inputs": {"L-VALUES": [1, 2, 3], "L-COUNT": 3}, "expect": "6"},
        ws=["       01 WS-I   PIC 9(4)."],
    ),

    # 33. Product di tutti elementi (se count=0, ritorna 1)
    custom(
        "MIR-PRODUCT-SAFE",
        "product_safe",
        "mirror",
        [
            ("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
            ("L-COUNT", "PIC 9(4)"),
        ],
        "PIC S9(9)",
        [
            "Prodotto elementi array, 1 se vuoto.",
            ">>> product_safe([2, 3, 4], count=3)",
            "24",
        ],
        (
            "           IF L-COUNT = 0\n"
            "               MOVE 1 TO RESULT\n"
            "           ELSE\n"
            "               MOVE 1 TO RESULT\n"
            "               PERFORM VARYING WS-I FROM 1 BY 1\n"
            "                   UNTIL WS-I > L-COUNT\n"
            "                   COMPUTE RESULT = RESULT * L-VALUES(WS-I)\n"
            "               END-PERFORM\n"
            "           END-IF"
        ),
        {"inputs": {"L-VALUES": [2, 3, 4], "L-COUNT": 3}, "expect": "24"},
        ws=["       01 WS-I   PIC 9(4)."],
    ),

    # 34. Min elemento (sentinella 999999 se vuoto)
    custom(
        "MIR-SAFE-MIN",
        "safe_min",
        "mirror",
        [
            ("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
            ("L-COUNT", "PIC 9(4)"),
        ],
        "PIC S9(9)",
        [
            "Minimo elemento array, 999999 se vuoto.",
            ">>> safe_min([5, 2, 8], count=3)",
            "2",
        ],
        (
            "           IF L-COUNT = 0\n"
            "               MOVE 999999 TO RESULT\n"
            "           ELSE\n"
            "               MOVE L-VALUES(1) TO RESULT\n"
            "               PERFORM VARYING WS-I FROM 2 BY 1\n"
            "                   UNTIL WS-I > L-COUNT\n"
            "                   IF L-VALUES(WS-I) < RESULT\n"
            "                       MOVE L-VALUES(WS-I) TO RESULT\n"
            "                   END-IF\n"
            "               END-PERFORM\n"
            "           END-IF"
        ),
        {"inputs": {"L-VALUES": [5, 2, 8], "L-COUNT": 3}, "expect": "2"},
        ws=["       01 WS-I   PIC 9(4)."],
    ),

    # 35. Count elementi in range [MIN, MAX]
    custom(
        "MIR-COUNT-IN-RANGE",
        "count_in_range",
        "mirror",
        [
            ("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
            ("L-COUNT", "PIC 9(4)"),
            ("RANGE-MIN", "PIC S9(9)"),
            ("RANGE-MAX", "PIC S9(9)"),
        ],
        "PIC 9(4)",
        [
            "Conta elementi in range [MIN, MAX] (inclusive).",
            ">>> count_in_range([1, 2, 3, 4, 5], MIN=2, MAX=4)",
            "3 (2, 3, 4)",
        ],
        (
            "           MOVE 0 TO RESULT\n"
            "           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT\n"
            "               IF L-VALUES(WS-I) >= RANGE-MIN AND\n"
            "                   L-VALUES(WS-I) <= RANGE-MAX\n"
            "                   ADD 1 TO RESULT\n"
            "               END-IF\n"
            "           END-PERFORM"
        ),
        {
            "inputs": {
                "L-VALUES": [1, 2, 3, 4, 5],
                "L-COUNT": 5,
                "RANGE-MIN": 2,
                "RANGE-MAX": 4,
            },
            "expect": "3",
        },
        ws=["       01 WS-I   PIC 9(4)."],
    ),

    # 36. First index dove L-VALUES[i] > THRESHOLD (0 se non trovato)
    custom(
        "MIR-FIRST-INDEX-ABOVE",
        "first_index_above",
        "mirror",
        [
            ("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
            ("L-COUNT", "PIC 9(4)"),
            ("THRESHOLD", "PIC S9(9)"),
        ],
        "PIC 9(4)",
        [
            "Primo indice (1-based) dove L-VALUES > THRESHOLD, 0 se non trovato.",
            ">>> first_index_above([1, 2, 3, 5], T=3)",
            "4 (L-VALUES(4) = 5 > 3)",
        ],
        (
            "           MOVE 0 TO RESULT\n"
            "           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT\n"
            "               IF L-VALUES(WS-I) > THRESHOLD\n"
            "                   MOVE WS-I TO RESULT\n"
            "                   MOVE L-COUNT TO WS-I  *> break loop\n"
            "               END-IF\n"
            "           END-PERFORM"
        ),
        {
            "inputs": {"L-VALUES": [1, 2, 3, 5], "L-COUNT": 4, "THRESHOLD": 3},
            "expect": "4",
        },
        ws=["       01 WS-I   PIC 9(4)."],
    ),

    # 37. Count elementi uguali a VALUE
    custom(
        "MIR-COUNT-EQUAL-VALUE",
        "count_equal",
        "mirror",
        [
            ("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
            ("L-COUNT", "PIC 9(4)"),
            ("TARGET-VALUE", "PIC S9(9)"),
        ],
        "PIC 9(4)",
        [
            "Conta quanti elementi == TARGET-VALUE.",
            ">>> count_equal([1, 2, 2, 3, 2], VALUE=2)",
            "3",
        ],
        (
            "           MOVE 0 TO RESULT\n"
            "           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT\n"
            "               IF L-VALUES(WS-I) = TARGET-VALUE\n"
            "                   ADD 1 TO RESULT\n"
            "               END-IF\n"
            "           END-PERFORM"
        ),
        {
            "inputs": {"L-VALUES": [1, 2, 2, 3, 2], "L-COUNT": 5, "TARGET-VALUE": 2},
            "expect": "3",
        },
        ws=["       01 WS-I   PIC 9(4)."],
    ),

    # 38. Differenza max - min
    custom(
        "MIR-RANGE-DIFF",
        "range_diff",
        "mirror",
        [
            ("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
            ("L-COUNT", "PIC 9(4)"),
        ],
        "PIC S9(9)",
        [
            "Differenza tra max e min elemento.",
            ">>> range_diff([1, 5, 3, 2])",
            "4 (5 - 1)",
        ],
        (
            "           IF L-COUNT = 0\n"
            "               MOVE 0 TO RESULT\n"
            "           ELSE\n"
            "               MOVE L-VALUES(1) TO WS-MIN\n"
            "               MOVE L-VALUES(1) TO WS-MAX\n"
            "               PERFORM VARYING WS-I FROM 2 BY 1\n"
            "                   UNTIL WS-I > L-COUNT\n"
            "                   IF L-VALUES(WS-I) > WS-MAX\n"
            "                       MOVE L-VALUES(WS-I) TO WS-MAX\n"
            "                   END-IF\n"
            "                   IF L-VALUES(WS-I) < WS-MIN\n"
            "                       MOVE L-VALUES(WS-I) TO WS-MIN\n"
            "                   END-IF\n"
            "               END-PERFORM\n"
            "               COMPUTE RESULT = WS-MAX - WS-MIN\n"
            "           END-IF"
        ),
        {"inputs": {"L-VALUES": [1, 5, 3, 2], "L-COUNT": 4}, "expect": "4"},
        ws=[
            "       01 WS-I   PIC 9(4).",
            "       01 WS-MIN PIC S9(9).",
            "       01 WS-MAX PIC S9(9).",
        ],
    ),

    # 39. Somma di elementi in range [i, j] (prefix sum simulato)
    custom(
        "MIR-SUM-RANGE",
        "sum_range",
        "mirror",
        [
            ("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
            ("L-COUNT", "PIC 9(4)"),
            ("RANGE-START", "PIC 9(4)"),
            ("RANGE-END", "PIC 9(4)"),
        ],
        "PIC S9(9)",
        [
            "Somma elementi da indice START a END (1-based, inclusive).",
            ">>> sum_range([1, 2, 3, 4, 5], START=2, END=4)",
            "9 (2+3+4)",
        ],
        (
            "           MOVE 0 TO RESULT\n"
            "           PERFORM VARYING WS-I FROM RANGE-START BY 1\n"
            "               UNTIL WS-I > RANGE-END\n"
            "               ADD L-VALUES(WS-I) TO RESULT\n"
            "           END-PERFORM"
        ),
        {
            "inputs": {
                "L-VALUES": [1, 2, 3, 4, 5],
                "L-COUNT": 5,
                "RANGE-START": 2,
                "RANGE-END": 4,
            },
            "expect": "9",
        },
        ws=["       01 WS-I   PIC 9(4)."],
    ),

    # 40. AND booleano: (> THRESHOLD1) AND (< THRESHOLD2)
    custom(
        "MIR-COUNT-BETWEEN",
        "count_between",
        "mirror",
        [
            ("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
            ("L-COUNT", "PIC 9(4)"),
            ("MIN-VAL", "PIC S9(9)"),
            ("MAX-VAL", "PIC S9(9)"),
        ],
        "PIC 9(4)",
        [
            "Conta elementi strettamente tra MIN-VAL e MAX-VAL (MIN < x < MAX).",
            ">>> count_between([1, 2, 3, 4, 5], MIN=2, MAX=4)",
            "1 (solo 3)",
        ],
        (
            "           MOVE 0 TO RESULT\n"
            "           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT\n"
            "               IF L-VALUES(WS-I) > MIN-VAL AND\n"
            "                   L-VALUES(WS-I) < MAX-VAL\n"
            "                   ADD 1 TO RESULT\n"
            "               END-IF\n"
            "           END-PERFORM"
        ),
        {
            "inputs": {
                "L-VALUES": [1, 2, 3, 4, 5],
                "L-COUNT": 5,
                "MIN-VAL": 2,
                "MAX-VAL": 4,
            },
            "expect": "1",
        },
        ws=["       01 WS-I   PIC 9(4)."],
    ),

    # 41. Count elementi NON uguali a VALUE
    custom(
        "MIR-COUNT-NOT-EQUAL",
        "count_not_equal",
        "mirror",
        [
            ("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
            ("L-COUNT", "PIC 9(4)"),
            ("TARGET-VALUE", "PIC S9(9)"),
        ],
        "PIC 9(4)",
        [
            "Conta quanti elementi != TARGET-VALUE.",
            ">>> count_not_equal([1, 2, 2, 3, 2], VALUE=2)",
            "2",
        ],
        (
            "           MOVE 0 TO RESULT\n"
            "           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT\n"
            "               IF L-VALUES(WS-I) NOT = TARGET-VALUE\n"
            "                   ADD 1 TO RESULT\n"
            "               END-IF\n"
            "           END-PERFORM"
        ),
        {
            "inputs": {"L-VALUES": [1, 2, 2, 3, 2], "L-COUNT": 5, "TARGET-VALUE": 2},
            "expect": "2",
        },
        ws=["       01 WS-I   PIC 9(4)."],
    ),

    # 42. Moltiplicazione cumulativa (prodotto da 1 a count)
    custom(
        "MIR-MULTIPLY-CUMULATIVE",
        "multiply_cumulative",
        "mirror",
        [
            ("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
            ("L-COUNT", "PIC 9(4)"),
        ],
        "OCCURS 100 TIMES INDEXED BY NJ PIC S9(10)",
        [
            "Prodotto cumulativo: ogni posizione i contiene il prodotto di (1..i).",
            ">>> multiply_cumulative([1, 2, 3, 4])",
            "[1, 2, 6, 24]",
        ],
        (
            "           MOVE 0 TO WS-OUT-IDX\n"
            "           MOVE 1 TO WS-PROD\n"
            "           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT\n"
            "               COMPUTE WS-PROD = WS-PROD * L-VALUES(WS-I)\n"
            "               ADD 1 TO WS-OUT-IDX\n"
            "               MOVE WS-PROD TO RESULT(WS-OUT-IDX)\n"
            "           END-PERFORM"
        ),
        {
            "inputs": {"L-VALUES": [1, 2, 3, 4], "L-COUNT": 4},
            "expect": [1, 2, 6, 24],
        },
        ws=[
            "       01 WS-I   PIC 9(4).",
            "       01 WS-OUT-IDX PIC 9(4).",
            "       01 WS-PROD PIC S9(9).",
        ],
    ),

    # 43. Somma cumulativa
    custom(
        "MIR-CUMULATIVE-SUM",
        "cumulative_sum",
        "mirror",
        [
            ("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
            ("L-COUNT", "PIC 9(4)"),
        ],
        "OCCURS 100 TIMES INDEXED BY NJ PIC S9(10)",
        [
            "Somma cumulativa: ogni posizione i contiene la somma di (1..i).",
            ">>> cumulative_sum([1, 2, 3, 4])",
            "[1, 3, 6, 10]",
        ],
        (
            "           MOVE 0 TO WS-OUT-IDX\n"
            "           MOVE 0 TO WS-SUM\n"
            "           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT\n"
            "               ADD L-VALUES(WS-I) TO WS-SUM\n"
            "               ADD 1 TO WS-OUT-IDX\n"
            "               MOVE WS-SUM TO RESULT(WS-OUT-IDX)\n"
            "           END-PERFORM"
        ),
        {
            "inputs": {"L-VALUES": [1, 2, 3, 4], "L-COUNT": 4},
            "expect": [1, 3, 6, 10],
        },
        ws=[
            "       01 WS-I   PIC 9(4).",
            "       01 WS-OUT-IDX PIC 9(4).",
            "       01 WS-SUM PIC S9(9).",
        ],
    ),

    # 44. Differenze consecutive: [a[1]-a[0], a[2]-a[1], ...]
    custom(
        "MIR-CONSECUTIVE-DIFF",
        "consecutive_diff",
        "mirror",
        [
            ("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
            ("L-COUNT", "PIC 9(4)"),
        ],
        "OCCURS 100 TIMES INDEXED BY NJ PIC S9(10)",
        [
            "Differenze consecutive: [a[1]-a[0], a[2]-a[1], ...].",
            ">>> consecutive_diff([1, 3, 5, 4])",
            "[2, 2, -1]",
        ],
        (
            "           MOVE 0 TO WS-OUT-IDX\n"
            "           PERFORM VARYING WS-I FROM 1 BY 1\n"
            "               UNTIL WS-I >= L-COUNT\n"
            "               COMPUTE WS-DIFF = L-VALUES(WS-I + 1) -\n"
            "                   L-VALUES(WS-I)\n"
            "               ADD 1 TO WS-OUT-IDX\n"
            "               MOVE WS-DIFF TO RESULT(WS-OUT-IDX)\n"
            "           END-PERFORM"
        ),
        {
            "inputs": {"L-VALUES": [1, 3, 5, 4], "L-COUNT": 4},
            "expect": [2, 2, -1],
        },
        ws=[
            "       01 WS-I   PIC 9(4).",
            "       01 WS-OUT-IDX PIC 9(4).",
            "       01 WS-DIFF PIC S9(9).",
        ],
    ),

    # 45. Elementi ao quadrato (filtrate solo positivi)
    custom(
        "MIR-SQUARE-POSITIVES",
        "square_positives",
        "mirror",
        [
            ("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
            ("L-COUNT", "PIC 9(4)"),
        ],
        "OCCURS 100 TIMES INDEXED BY NJ PIC S9(10)",
        [
            "Quadrati dei soli elementi positivi.",
            ">>> square_positives([-1, 2, -3, 4])",
            "[4, 16] (2² e 4²)",
        ],
        (
            "           MOVE 0 TO WS-OUT-IDX\n"
            "           PERFORM VARYING WS-I FROM 1 BY 1\n"
            "               UNTIL WS-I > L-COUNT\n"
            "               IF L-VALUES(WS-I) > 0\n"
            "                   ADD 1 TO WS-OUT-IDX\n"
            "                   COMPUTE WS-SQ =\n"
            "                       L-VALUES(WS-I) * L-VALUES(WS-I)\n"
            "                   MOVE WS-SQ TO RESULT(WS-OUT-IDX)\n"
            "               END-IF\n"
            "           END-PERFORM"
        ),
        {
            "inputs": {"L-VALUES": [-1, 2, -3, 4], "L-COUNT": 4},
            "expect": [4, 16],
        },
        ws=[
            "       01 WS-I   PIC 9(4).",
            "       01 WS-OUT-IDX PIC 9(4).",
            "       01 WS-SQ PIC S9(9).",
        ],
    ),

    # 46. Modulo di ogni elemento
    custom(
        "MIR-MOD-EACH",
        "mod_each",
        "mirror",
        [
            ("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
            ("L-COUNT", "PIC 9(4)"),
            ("DIVISOR", "PIC S9(9)"),
        ],
        "OCCURS 100 TIMES INDEXED BY NJ PIC S9(10)",
        [
            "Modulo per ogni elemento (x % DIVISOR).",
            ">>> mod_each([5, 7, 3, 9], DIVISOR=3)",
            "[2, 1, 0, 0]",
        ],
        (
            "           MOVE 0 TO WS-OUT-IDX\n"
            "           PERFORM VARYING WS-I FROM 1 BY 1\n"
            "               UNTIL WS-I > L-COUNT\n"
            "               ADD 1 TO WS-OUT-IDX\n"
            "               COMPUTE WS-MOD = FUNCTION MOD\n"
            "                   (L-VALUES(WS-I), DIVISOR)\n"
            "               MOVE WS-MOD TO RESULT(WS-OUT-IDX)\n"
            "           END-PERFORM"
        ),
        {
            "inputs": {"L-VALUES": [5, 7, 3, 9], "L-COUNT": 4, "DIVISOR": 3},
            "expect": [2, 1, 0, 0],
        },
        ws=[
            "       01 WS-I   PIC 9(4).",
            "       01 WS-OUT-IDX PIC 9(4).",
            "       01 WS-MOD PIC S9(9).",
        ],
    ),

    # 47. Minimo fra due elementi
    custom(
        "MIR-MIN-TWO",
        "min_two",
        "mirror",
        [
            ("VALUE-A", "PIC S9(9)"),
            ("VALUE-B", "PIC S9(9)"),
        ],
        "PIC S9(9)",
        [
            "Minimo tra due valori.",
            ">>> min_two(5, 3)",
            "3",
        ],
        (
            "           IF VALUE-A < VALUE-B\n"
            "               MOVE VALUE-A TO RESULT\n"
            "           ELSE\n"
            "               MOVE VALUE-B TO RESULT\n"
            "           END-IF"
        ),
        {"inputs": {"VALUE-A": 5, "VALUE-B": 3}, "expect": "3"},
    ),

    # 48. Massimo fra tre elementi
    custom(
        "MIR-MAX-THREE",
        "max_three",
        "mirror",
        [
            ("VALUE-A", "PIC S9(9)"),
            ("VALUE-B", "PIC S9(9)"),
            ("VALUE-C", "PIC S9(9)"),
        ],
        "PIC S9(9)",
        [
            "Massimo tra tre valori.",
            ">>> max_three(5, 3, 7)",
            "7",
        ],
        (
            "           MOVE VALUE-A TO RESULT\n"
            "           IF VALUE-B > RESULT\n"
            "               MOVE VALUE-B TO RESULT\n"
            "           END-IF\n"
            "           IF VALUE-C > RESULT\n"
            "               MOVE VALUE-C TO RESULT\n"
            "           END-IF"
        ),
        {"inputs": {"VALUE-A": 5, "VALUE-B": 3, "VALUE-C": 7}, "expect": "7"},
    ),

    # 49. Valore assoluto
    custom(
        "MIR-ABSOLUTE-VALUE",
        "absolute_value",
        "mirror",
        [("VALUE-X", "PIC S9(9)")],
        "PIC S9(9)",
        [
            "Valore assoluto di un numero.",
            ">>> absolute_value(-5)",
            "5",
        ],
        (
            "           IF VALUE-X < 0\n"
            "               COMPUTE RESULT = VALUE-X * -1\n"
            "           ELSE\n"
            "               MOVE VALUE-X TO RESULT\n"
            "           END-IF"
        ),
        {"inputs": {"VALUE-X": -5}, "expect": "5"},
    ),

    # 50. Segno di un numero (-1, 0, 1)
    custom(
        "MIR-SIGN-OF-VALUE",
        "sign_of",
        "mirror",
        [("VALUE-X", "PIC S9(9)")],
        "PIC S9",
        [
            "Segno di un numero: -1 se negativo, 0 se zero, 1 se positivo.",
            ">>> sign_of(-5)",
            "-1",
        ],
        (
            "           IF VALUE-X < 0\n"
            "               MOVE -1 TO RESULT\n"
            "           ELSE IF VALUE-X = 0\n"
            "               MOVE 0 TO RESULT\n"
            "           ELSE\n"
            "               MOVE 1 TO RESULT\n"
            "           END-IF\n"
            "           END-IF"
        ),
        {"inputs": {"VALUE-X": -5}, "expect": "-1"},
    ),
]


def run_all_mirrors():
    """Valida tutti gli archetipi MIRRORS."""
    total = len(MIRRORS)
    passed = 0
    failed = []

    for i, spec in enumerate(MIRRORS, 1):
        pid = spec["program_id"]

        # Determina se è output lista o scalare
        if "OCCURS" in spec["result"]["decl"]:
            ok, msg = run_one_list(spec)
        else:
            ok, msg = run_one(spec)

        if ok:
            print(f"✓ {i:2d}. {pid:25s} PASS")
            passed += 1
        else:
            print(f"✗ {i:2d}. {pid:25s} FAIL - {msg[:60]}")
            failed.append((pid, msg))

    print()
    print(f"=" * 70)
    print(f"Risultati: {passed}/{total} PASS")
    if failed:
        print(f"\nFalliti ({len(failed)}):")
        for pid, msg in failed:
            print(f"  - {pid}: {msg[:80]}")
    else:
        print("Tutti validati! ✓")
    print(f"=" * 70)


if __name__ == "__main__":
    run_all_mirrors()
