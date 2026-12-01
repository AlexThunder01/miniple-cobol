"""
Estensione mirata: ARRAY + STRINGA con loop (batch 1).

Motivazione (analisi distribuzione COBOLEval 2026-06-29): il benchmark è dominato
da algoritmi su array (53% usa OCCURS) e stringhe (42% usa PIC X), spesso con
loop e doppi loop annidati (es. has_close_elements). I 313 esempi base di
programs.py sono invece 93% calcoli scalari (1 espressione COMPUTE). Questo
modulo colma il gap: ogni voce è un algoritmo array/stringa distinto, autorato a
mano, con un test runtime il cui `expect` è calcolato a mano.

Stessi 3 gate di build_dataset.py: compile + decontam + runtime.
NB: nomi e contenuti scelti per NON collidere con i 146 problemi COBOLEval
(no sum_squares/is_palindrome/ecc.) né con i 313 PROGRAM-ID di programs.py.
"""
from __future__ import annotations

from builders import custom, reduce_arr, scan_str

I = "PIC S9(9)"      # intero con segno
U = "PIC 9(9)"       # intero senza segno
F = "COMP-2"         # virgola mobile

EXT: list[dict] = []
A = EXT.append


# ╔══════════════════════════════════════════════════════════════════════════╗
# ║ ARRAY — conteggi condizionali (reduce, loop singolo)                      ║
# ╚══════════════════════════════════════════════════════════════════════════╝

A(reduce_arr("COUNT-ODD", "count_odd_values", "array",
    ["Return how many of the first count values are odd.",
     ">>> count_odd_values([1, 2, 3, 4, 5], 5)", "3"],
    I, "PIC 9(4)", "0",
    """\
               IF FUNCTION MOD(L-VALUES(WS-I), 2) = 1
                   ADD 1 TO RESULT
               END-IF""",
    {"inputs": {"L-VALUES": [1, 2, 3, 4, 5], "L-COUNT": 5}, "expect": "3"}))

A(reduce_arr("COUNT-ZERO", "count_zero_values", "array",
    ["Return how many of the first count values equal zero.",
     ">>> count_zero_values([0, 1, 0, 2, 0], 5)", "3"],
    I, "PIC 9(4)", "0",
    """\
               IF L-VALUES(WS-I) = 0
                   ADD 1 TO RESULT
               END-IF""",
    {"inputs": {"L-VALUES": [0, 1, 0, 2, 0], "L-COUNT": 5}, "expect": "3"}))

A(reduce_arr("COUNT-EXCEEDING", "count_exceeding_ten", "array",
    ["Return how many of the first count values are strictly above 10.",
     ">>> count_exceeding_ten([5, 12, 8, 20, 11], 5)", "3"],
    I, "PIC 9(4)", "0",
    """\
               IF L-VALUES(WS-I) > 10
                   ADD 1 TO RESULT
               END-IF""",
    {"inputs": {"L-VALUES": [5, 12, 8, 20, 11], "L-COUNT": 5}, "expect": "3"}))

A(reduce_arr("COUNT-EQUAL", "count_equal_to_first", "array",
    ["Return how many of the first count values equal the first value.",
     ">>> count_equal_to_first([7, 1, 7, 7, 2], 5)", "3"],
    I, "PIC 9(4)", "0",
    """\
               IF L-VALUES(WS-I) = L-VALUES(1)
                   ADD 1 TO RESULT
               END-IF""",
    {"inputs": {"L-VALUES": [7, 1, 7, 7, 2], "L-COUNT": 5}, "expect": "3"}))


# ╔══════════════════════════════════════════════════════════════════════════╗
# ║ ARRAY — somme condizionali / trasformazioni a scalare                     ║
# ╚══════════════════════════════════════════════════════════════════════════╝

A(reduce_arr("SUM-EVENS", "sum_of_evens", "array",
    ["Return the sum of the even values among the first count values.",
     ">>> sum_of_evens([1, 2, 3, 4, 6], 5)", "12"],
    I, "PIC S9(18)", "0",
    """\
               IF FUNCTION MOD(L-VALUES(WS-I), 2) = 0
                   ADD L-VALUES(WS-I) TO RESULT
               END-IF""",
    {"inputs": {"L-VALUES": [1, 2, 3, 4, 6], "L-COUNT": 5}, "expect": "12"}))

A(reduce_arr("SUM-POSITIVES", "sum_of_positives", "array",
    ["Return the sum of the strictly positive values among the first count values.",
     ">>> sum_of_positives([-2, 3, -1, 4, 5], 5)", "12"],
    I, "PIC S9(18)", "0",
    """\
               IF L-VALUES(WS-I) > 0
                   ADD L-VALUES(WS-I) TO RESULT
               END-IF""",
    {"inputs": {"L-VALUES": [-2, 3, -1, 4, 5], "L-COUNT": 5}, "expect": "12"}))

A(reduce_arr("TOTAL-SQUARES", "total_squares", "array",
    ["Return the sum of squares of the first count values.",
     ">>> total_squares([1, 2, 3], 3)", "14"],
    I, "PIC S9(18)", "0",
    "               COMPUTE RESULT = RESULT + L-VALUES(WS-I) * L-VALUES(WS-I)",
    {"inputs": {"L-VALUES": [1, 2, 3], "L-COUNT": 3}, "expect": "14"}))

A(reduce_arr("SUM-ABS", "sum_of_abs", "array",
    ["Return the sum of absolute values of the first count values.",
     ">>> sum_of_abs([-3, 4, -5], 3)", "12"],
    I, "PIC S9(18)", "0",
    "               ADD FUNCTION ABS(L-VALUES(WS-I)) TO RESULT",
    {"inputs": {"L-VALUES": [-3, 4, -5], "L-COUNT": 3}, "expect": "12"}))

A(reduce_arr("ALTERNATING-SUM", "alternating_sum", "array",
    ["Return v1 - v2 + v3 - v4 ... over the first count values.",
     ">>> alternating_sum([5, 2, 3, 1], 4)", "5"],
    I, "PIC S9(18)", "0",
    """\
               IF FUNCTION MOD(WS-I, 2) = 1
                   ADD L-VALUES(WS-I) TO RESULT
               ELSE
                   SUBTRACT L-VALUES(WS-I) FROM RESULT
               END-IF""",
    {"inputs": {"L-VALUES": [5, 2, 3, 1], "L-COUNT": 4}, "expect": "5"}))


# ╔══════════════════════════════════════════════════════════════════════════╗
# ║ ARRAY — estremi, range, ricerca di indice                                 ║
# ╚══════════════════════════════════════════════════════════════════════════╝

A(custom("RANGE-SPAN", "range_span", "array",
    [("L-VALUES", f"OCCURS 20 TIMES INDEXED BY VI {I}"), ("L-COUNT", "PIC 9(4)")],
    "PIC 9(18)",
    ["Return max minus min over the first count values.",
     ">>> range_span([3, 9, 1, 7], 4)", "8"],
    """\
           MOVE L-VALUES(1) TO WS-MAX
           MOVE L-VALUES(1) TO WS-MIN
           PERFORM VARYING WS-I FROM 2 BY 1 UNTIL WS-I > L-COUNT
               IF L-VALUES(WS-I) > WS-MAX
                   MOVE L-VALUES(WS-I) TO WS-MAX
               END-IF
               IF L-VALUES(WS-I) < WS-MIN
                   MOVE L-VALUES(WS-I) TO WS-MIN
               END-IF
           END-PERFORM
           COMPUTE RESULT = WS-MAX - WS-MIN""",
    {"inputs": {"L-VALUES": [3, 9, 1, 7], "L-COUNT": 4}, "expect": "8"},
    ws=["       01 WS-I   PIC 9(4).",
        "       01 WS-MAX PIC S9(9).",
        "       01 WS-MIN PIC S9(9)."]))

A(custom("LARGEST-INDEX", "largest_index", "array",
    [("L-VALUES", f"OCCURS 20 TIMES INDEXED BY VI {I}"), ("L-COUNT", "PIC 9(4)")],
    "PIC 9(4)",
    ["Return the 1-based index of the largest of the first count values.",
     ">>> largest_index([3, 9, 2, 9, 1], 5)", "2"],
    """\
           MOVE 1 TO RESULT
           MOVE L-VALUES(1) TO WS-MAX
           PERFORM VARYING WS-I FROM 2 BY 1 UNTIL WS-I > L-COUNT
               IF L-VALUES(WS-I) > WS-MAX
                   MOVE L-VALUES(WS-I) TO WS-MAX
                   MOVE WS-I TO RESULT
               END-IF
           END-PERFORM""",
    {"inputs": {"L-VALUES": [3, 9, 2, 9, 1], "L-COUNT": 5}, "expect": "2"},
    ws=["       01 WS-I   PIC 9(4).",
        "       01 WS-MAX PIC S9(9)."]))

A(custom("FIRST-ABOVE", "first_index_above", "array",
    [("L-VALUES", f"OCCURS 20 TIMES INDEXED BY VI {I}"), ("L-COUNT", "PIC 9(4)")],
    "PIC 9(4)",
    ["Return the 1-based index of the first value strictly above 100, or 0 if none.",
     ">>> first_index_above([10, 50, 120, 30], 4)", "3"],
    """\
           MOVE 0 TO RESULT
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               IF RESULT = 0 AND L-VALUES(WS-I) > 100
                   MOVE WS-I TO RESULT
               END-IF
           END-PERFORM""",
    {"inputs": {"L-VALUES": [10, 50, 120, 30], "L-COUNT": 4}, "expect": "3"},
    ws=["       01 WS-I   PIC 9(4)."]))

A(custom("CONTAINS-VALUE", "contains_value", "array",
    [("L-VALUES", f"OCCURS 20 TIMES INDEXED BY VI {I}"),
     ("L-COUNT", "PIC 9(4)"), ("L-TARGET", I)],
    "PIC 9",
    ["Return 1 if target appears among the first count values, else 0.",
     ">>> contains_value([4, 8, 15, 16], 4, 15)", "1"],
    """\
           MOVE 0 TO RESULT
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               IF L-VALUES(WS-I) = L-TARGET
                   MOVE 1 TO RESULT
               END-IF
           END-PERFORM""",
    {"inputs": {"L-VALUES": [4, 8, 15, 16], "L-COUNT": 4, "L-TARGET": 15}, "expect": "1"},
    ws=["       01 WS-I   PIC 9(4)."]))


# ╔══════════════════════════════════════════════════════════════════════════╗
# ║ ARRAY — predicati (RESULT 0/1)                                            ║
# ╚══════════════════════════════════════════════════════════════════════════╝

A(custom("ALL-POSITIVE-ARR", "all_positive_array", "array",
    [("L-VALUES", f"OCCURS 20 TIMES INDEXED BY VI {I}"), ("L-COUNT", "PIC 9(4)")],
    "PIC 9",
    ["Return 1 if every one of the first count values is strictly positive, else 0.",
     ">>> all_positive_array([3, 1, 4, 1], 4)", "1"],
    """\
           MOVE 1 TO RESULT
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               IF L-VALUES(WS-I) <= 0
                   MOVE 0 TO RESULT
               END-IF
           END-PERFORM""",
    {"inputs": {"L-VALUES": [3, 1, 4, 1], "L-COUNT": 4}, "expect": "1"},
    ws=["       01 WS-I   PIC 9(4)."]))

A(custom("HOLDS-NEGATIVE", "holds_negative", "array",
    [("L-VALUES", f"OCCURS 20 TIMES INDEXED BY VI {I}"), ("L-COUNT", "PIC 9(4)")],
    "PIC 9",
    ["Return 1 if any of the first count values is negative, else 0.",
     ">>> holds_negative([2, 5, -1, 3], 4)", "1"],
    """\
           MOVE 0 TO RESULT
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               IF L-VALUES(WS-I) < 0
                   MOVE 1 TO RESULT
               END-IF
           END-PERFORM""",
    {"inputs": {"L-VALUES": [2, 5, -1, 3], "L-COUNT": 4}, "expect": "1"},
    ws=["       01 WS-I   PIC 9(4)."]))

A(custom("ALL-EQUAL-ARR", "all_equal_array", "array",
    [("L-VALUES", f"OCCURS 20 TIMES INDEXED BY VI {I}"), ("L-COUNT", "PIC 9(4)")],
    "PIC 9",
    ["Return 1 if all of the first count values are equal, else 0.",
     ">>> all_equal_array([7, 7, 7], 3)", "1"],
    """\
           MOVE 1 TO RESULT
           PERFORM VARYING WS-I FROM 2 BY 1 UNTIL WS-I > L-COUNT
               IF L-VALUES(WS-I) NOT = L-VALUES(1)
                   MOVE 0 TO RESULT
               END-IF
           END-PERFORM""",
    {"inputs": {"L-VALUES": [7, 7, 7], "L-COUNT": 3}, "expect": "1"},
    ws=["       01 WS-I   PIC 9(4)."]))


# ╔══════════════════════════════════════════════════════════════════════════╗
# ║ ARRAY — doppio loop annidato (lo schema di has_close_elements)            ║
# ╚══════════════════════════════════════════════════════════════════════════╝

A(custom("REPEATS-ANY", "repeats_any", "array",
    [("L-VALUES", f"OCCURS 20 TIMES INDEXED BY VI {I}"), ("L-COUNT", "PIC 9(4)")],
    "PIC 9",
    ["Return 1 if any value repeats among the first count values, else 0.",
     ">>> repeats_any([1, 2, 3, 2], 4)", "1"],
    """\
           MOVE 0 TO RESULT
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               PERFORM VARYING WS-J FROM 1 BY 1 UNTIL WS-J > L-COUNT
                   IF WS-I NOT = WS-J
                       IF L-VALUES(WS-I) = L-VALUES(WS-J)
                           MOVE 1 TO RESULT
                       END-IF
                   END-IF
               END-PERFORM
           END-PERFORM""",
    {"inputs": {"L-VALUES": [1, 2, 3, 2], "L-COUNT": 4}, "expect": "1"},
    ws=["       01 WS-I   PIC 9(4).",
        "       01 WS-J   PIC 9(4)."]))

A(custom("COUNT-PAIRS-SUM", "count_pairs_with_sum", "array",
    [("L-VALUES", f"OCCURS 20 TIMES INDEXED BY VI {I}"),
     ("L-COUNT", "PIC 9(4)"), ("L-TARGET", I)],
    "PIC 9(4)",
    ["Count unordered index pairs (i<j) whose values sum to target.",
     ">>> count_pairs_with_sum([1, 3, 2, 4], 4, 5)", "2"],
    """\
           MOVE 0 TO RESULT
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               COMPUTE WS-J = WS-I + 1
               PERFORM VARYING WS-J FROM WS-J BY 1 UNTIL WS-J > L-COUNT
                   IF L-VALUES(WS-I) + L-VALUES(WS-J) = L-TARGET
                       ADD 1 TO RESULT
                   END-IF
               END-PERFORM
           END-PERFORM""",
    {"inputs": {"L-VALUES": [1, 3, 2, 4], "L-COUNT": 4, "L-TARGET": 5}, "expect": "2"},
    ws=["       01 WS-I   PIC 9(4).",
        "       01 WS-J   PIC 9(4)."]))

A(custom("MAX-PAIR-PRODUCT", "max_pair_product", "array",
    [("L-VALUES", f"OCCURS 20 TIMES INDEXED BY VI {I}"), ("L-COUNT", "PIC 9(4)")],
    "PIC S9(18)",
    ["Return the largest product of two distinct-index values.",
     ">>> max_pair_product([1, 5, 3, 2], 4)", "15"],
    """\
           COMPUTE RESULT = L-VALUES(1) * L-VALUES(2)
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               COMPUTE WS-J = WS-I + 1
               PERFORM VARYING WS-J FROM WS-J BY 1 UNTIL WS-J > L-COUNT
                   COMPUTE WS-P = L-VALUES(WS-I) * L-VALUES(WS-J)
                   IF WS-P > RESULT
                       MOVE WS-P TO RESULT
                   END-IF
               END-PERFORM
           END-PERFORM""",
    {"inputs": {"L-VALUES": [1, 5, 3, 2], "L-COUNT": 4}, "expect": "15"},
    ws=["       01 WS-I   PIC 9(4).",
        "       01 WS-J   PIC 9(4).",
        "       01 WS-P   PIC S9(18)."]))


# ╔══════════════════════════════════════════════════════════════════════════╗
# ║ STRINGA — conteggi per scansione carattere                                ║
# ╚══════════════════════════════════════════════════════════════════════════╝

A(scan_str("COUNT-CHAR-X", "count_char_x", "string",
    ["Count occurrences of the letter x (lowercase) in text.",
     ">>> count_char_x(\"xenon box xx\")", "4"],
    "PIC 9(4)", "0",
    """\
               IF L-TEXT(WS-I:1) = "x"
                   ADD 1 TO RESULT
               END-IF""",
    {"inputs": {"L-TEXT": "xenon box xx"}, "expect": "4"}))

A(scan_str("SUM-DIGIT-VALUES", "sum_digit_values", "digits",
    ["Sum the numeric values of the digit characters in text.",
     ">>> sum_digit_values(\"a3b5\")", "8"],
    "PIC 9(6)", "0",
    """\
               IF L-TEXT(WS-I:1) >= "0" AND L-TEXT(WS-I:1) <= "9"
                   COMPUTE WS-D = FUNCTION ORD(L-TEXT(WS-I:1)) - 49
                   ADD WS-D TO RESULT
               END-IF""",
    {"inputs": {"L-TEXT": "a3b5"}, "expect": "8"},
    extra_ws=["       01 WS-D   PIC 9(4)."]))

A(scan_str("COUNT-NON-SPACE", "count_non_space", "string",
    ["Count the non-space characters in text.",
     ">>> count_non_space(\"ab cd\")", "4"],
    "PIC 9(4)", "0",
    """\
               IF L-TEXT(WS-I:1) NOT = " "
                   ADD 1 TO RESULT
               END-IF""",
    {"inputs": {"L-TEXT": "ab cd"}, "expect": "4"}))


# ╔══════════════════════════════════════════════════════════════════════════╗
# ║ STRINGA — predicati e ricerche                                            ║
# ╚══════════════════════════════════════════════════════════════════════════╝

A(custom("CHECK-PALINDROME", "check_palindrome", "string",
    [("L-TEXT", "PIC X(20)"), ("L-LEN", "PIC 9(4)")],
    "PIC 9",
    ["Return 1 if the first len characters of text read the same backwards, else 0.",
     ">>> check_palindrome(\"racecar\", 7)", "1"],
    """\
           MOVE 1 TO RESULT
           COMPUTE WS-H = L-LEN / 2
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > WS-H
               COMPUTE WS-J = L-LEN - WS-I + 1
               IF L-TEXT(WS-I:1) NOT = L-TEXT(WS-J:1)
                   MOVE 0 TO RESULT
               END-IF
           END-PERFORM""",
    {"inputs": {"L-TEXT": "racecar", "L-LEN": 7}, "expect": "1"},
    ws=["       01 WS-I   PIC 9(4).",
        "       01 WS-J   PIC 9(4).",
        "       01 WS-H   PIC 9(4)."]))

A(custom("LOCATE-CHAR", "locate_char", "string",
    [("L-TEXT", "PIC X(30)"), ("L-LEN", "PIC 9(4)"), ("L-CH", "PIC X")],
    "PIC 9(4)",
    ["Return the 1-based index of the first occurrence of ch, or 0 if absent.",
     ">>> locate_char(\"banana\", 6, \"n\")", "3"],
    """\
           MOVE 0 TO RESULT
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-LEN
               IF RESULT = 0 AND L-TEXT(WS-I:1) = L-CH
                   MOVE WS-I TO RESULT
               END-IF
           END-PERFORM""",
    {"inputs": {"L-TEXT": "banana", "L-LEN": 6, "L-CH": "n"}, "expect": "3"},
    ws=["       01 WS-I   PIC 9(4)."]))

A(scan_str("IS-ALL-DIGITS", "is_all_digits", "validation",
    ["Return 1 if every non-space character in text is a digit, else 0. "
     "(Scan: set flag 0 on any non-digit, non-space char.)",
     ">>> is_all_digits(\"12345\")", "1"],
    "PIC 9", "1",
    """\
               IF L-TEXT(WS-I:1) NOT = " " AND
                  (L-TEXT(WS-I:1) < "0" OR L-TEXT(WS-I:1) > "9")
                   MOVE 0 TO RESULT
               END-IF""",
    {"inputs": {"L-TEXT": "12345"}, "expect": "1"}))
