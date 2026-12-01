#!/usr/bin/env python3
"""
Generatore di 50-60 varianti IDIOMATICHE di task già esistenti.

Stessi docstring, stessi test/expect, ma soluzione scritta con COSTRUTTI COBOL DIVERSI.
Obiettivo: insegnare al modello che lo stesso problema si risolve con idiomi diversi
(diversità di stile reale, non rename).

Idiomi alternativi usati:
1. INSPECT ... TALLYING ... FOR ALL "x" al posto del loop di conteggio caratteri
2. INSPECT ... REPLACING ALL "a" BY "b" al posto del loop di sostituzione
3. EVALUATE TRUE WHEN ... WHEN ... END-EVALUATE al posto di IF/ELSE
4. PERFORM UNTIL vs PERFORM VARYING (varianti con contatore manuale)
5. PERFORM N TIMES dove il conteggio è fisso/derivabile
6. UNSTRING ... DELIMITED BY SPACE INTO ... per tokenizzazione
7. FUNCTION REVERSE + TRIM per lunghezza logica (LECITO su FUNCTION TRIM)
8. ADD 1 TO X vs COMPUTE X = X + 1 (e altri verbi COBOL: SUBTRACT, MULTIPLY, DIVIDE)
9. FUNCTION MAX/MIN vs IF/ELSE per max/min
10. Combinazioni di MOVE FUNCTION vs COMPUTE

API builder: custom(pid, ep, domain, params, result_decl, doc, body, test, *, ws=None)
Domain: "idiom" per tutti
PROGRAM-ID: tutti unici con prefisso ID-
"""
from __future__ import annotations

from builders import custom
from harness import run_one
from gen_lists import run_one_list

IDIOMS: list[dict] = []
A = IDIOMS.append


# ──────────────────────────────────────────────────────────────────────────
# BATCH 1: VARIANTI DI CONTEGGIO E RICERCA (conteggio char, lunghezza, etc)
# ──────────────────────────────────────────────────────────────────────────

# 1. REV-STR variant: reverse_string con FUNCTION REVERSE + TRIM
A(custom(
    "ID-REV-STR-ALT1", "reverse_string", "idiom",
    [("L-TEXT", "PIC X(50)")], "PIC X(50)",
    ["Return the input string reversed (ignore trailing spaces).",
     ">>> reverse_string('abc')", '"cba"'],
    """\
           MOVE SPACES TO RESULT
           MOVE FUNCTION TRIM(L-TEXT) TO WS-TRIMMED
           MOVE FUNCTION REVERSE(WS-TRIMMED) TO RESULT""",
    {"inputs": {"L-TEXT": "abc"}, "expect": "cba"},
    ws=["       01 WS-TRIMMED PIC X(50)."]))


# 2. RM-SPC variant: remove_spaces con loop e MOVE
A(custom(
    "ID-RM-SPC-ALT1", "remove_spaces", "idiom",
    [("L-TEXT", "PIC X(50)")], "PIC X(50)",
    ["Return the string with all spaces removed.",
     ">>> remove_spaces('a b c')", '"abc"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 1 TO WS-J
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 50
               IF L-TEXT(WS-I:1) NOT = SPACE
                   MOVE L-TEXT(WS-I:1) TO RESULT(WS-J:1)
                   ADD 1 TO WS-J
               END-IF
           END-PERFORM""",
    {"inputs": {"L-TEXT": "a b c"}, "expect": "abc"},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-J PIC 9(4)."]))



# 3. UP-STR variant: to_upper con MOVE... TO ... versione compatta
A(custom(
    "ID-UP-STR-ALT1", "to_upper", "idiom",
    [("L-TEXT", "PIC X(50)")], "PIC X(50)",
    ["Return the string in upper case.",
     ">>> to_upper('abc')", '"ABC"'],
    "           MOVE FUNCTION UPPER-CASE(FUNCTION TRIM(L-TEXT)) TO RESULT",
    {"inputs": {"L-TEXT": "aBc"}, "expect": "ABC"},
    ws=[]))


# 4. LO-STR variant: to_lower versione COMPUTE-style
A(custom(
    "ID-LO-STR-ALT1", "to_lower", "idiom",
    [("L-TEXT", "PIC X(50)")], "PIC X(50)",
    ["Return the string in lower case.",
     ">>> to_lower('ABC')", '"abc"'],
    "           MOVE FUNCTION LOWER-CASE(FUNCTION TRIM(L-TEXT)) TO RESULT",
    {"inputs": {"L-TEXT": "AbC"}, "expect": "abc"},
    ws=[]))


# 5. FIRST-N variant: first_n con FUNCTION TRIM dopo move
A(custom(
    "ID-FST-N-ALT1", "first_n", "idiom",
    [("L-TEXT", "PIC X(50)"), ("L-N", "PIC 9(4)")], "PIC X(50)",
    ["Return the first n characters of the string.",
     ">>> first_n('hello', 3)", '"hel"'],
    """\
           MOVE SPACES TO RESULT
           MOVE L-TEXT(1:L-N) TO RESULT
           MOVE FUNCTION TRIM(RESULT) TO RESULT""",
    {"inputs": {"L-TEXT": "hello", "L-N": 3}, "expect": "hel"},
    ws=[]))


# 6. LAST-N variant: last_n usando FUNCTION MAX/MIN
A(custom(
    "ID-LAST-N-ALT1", "last_n", "idiom",
    [("L-TEXT", "PIC X(50)"), ("L-N", "PIC 9(4)")], "PIC X(50)",
    ["Return the last n characters of the trimmed string.",
     ">>> last_n('hello', 2)", '"lo"'],
    """\
           MOVE SPACES TO RESULT
           MOVE FUNCTION TRIM(L-TEXT) TO WS-TRIMMED
           COMPUTE WS-LEN = FUNCTION LENGTH(FUNCTION TRIM(WS-TRIMMED))
           MOVE WS-TRIMMED(WS-LEN - L-N + 1:L-N) TO RESULT""",
    {"inputs": {"L-TEXT": "hello", "L-N": 2}, "expect": "lo"},
    ws=["       01 WS-TRIMMED PIC X(50).",
        "       01 WS-LEN PIC 9(4)."]))


# 7. REP-CHR variant: repeat_char con loop semplice
A(custom(
    "ID-REP-CHR-ALT1", "repeat_char", "idiom",
    [("L-CH", "PIC X"), ("L-N", "PIC 9(4)")], "PIC X(50)",
    ["Return a string of the character repeated n times.",
     ">>> repeat_char('x', 3)", '"xxx"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 1 TO WS-J
           PERFORM L-N TIMES
               MOVE L-CH TO RESULT(WS-J:1)
               ADD 1 TO WS-J
           END-PERFORM""",
    {"inputs": {"L-CH": "x", "L-N": 3}, "expect": "xxx"},
    ws=["       01 WS-J PIC 9(4)."]))



# 8. CAT-2 variant: concat con MOVE diretto
A(custom(
    "ID-CAT-2-ALT1", "concat", "idiom",
    [("L-A", "PIC X(25)"), ("L-B", "PIC X(25)")], "PIC X(50)",
    ["Concatenate a and b (trimming trailing spaces of each).",
     ">>> concat('foo', 'bar')", '"foobar"'],
    """\
           MOVE FUNCTION CONCATENATE(
               FUNCTION TRIM(L-A),
               FUNCTION TRIM(L-B)) TO RESULT""",
    {"inputs": {"L-A": "foo", "L-B": "bar"}, "expect": "foobar"},
    ws=[]))


# 9. DBL-CH variant: double_chars con IF NOT =
A(custom(
    "ID-DBL-CH-ALT1", "double_chars", "idiom",
    [("L-TEXT", "PIC X(25)")], "PIC X(50)",
    ["Return the string with each character duplicated.",
     ">>> double_chars('ab')", '"aabb"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 1 TO WS-J
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 25
               MOVE L-TEXT(WS-I:1) TO WS-C
               EVALUATE TRUE
                   WHEN WS-C NOT = SPACE
                       MOVE WS-C TO RESULT(WS-J:1)
                       ADD 1 TO WS-J
                       MOVE WS-C TO RESULT(WS-J:1)
                       ADD 1 TO WS-J
               END-EVALUATE
           END-PERFORM""",
    {"inputs": {"L-TEXT": "ab"}, "expect": "aabb"},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-J PIC 9(4).",
        "       01 WS-C PIC X."]))


# 10. STRIP-C variant: strip_char con loop annidato IF
A(custom(
    "ID-STRIP-C-ALT1", "strip_char", "idiom",
    [("L-TEXT", "PIC X(50)"), ("L-CH", "PIC X")], "PIC X(50)",
    ["Remove all occurrences of the given character.",
     ">>> strip_char('banana', 'a')", '"bnn"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 1 TO WS-J
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 50
               MOVE L-TEXT(WS-I:1) TO WS-C
               EVALUATE TRUE
                   WHEN WS-C = SPACE
                       EXIT PERFORM
                   WHEN WS-C NOT = L-CH
                       MOVE WS-C TO RESULT(WS-J:1)
                       ADD 1 TO WS-J
               END-EVALUATE
           END-PERFORM""",
    {"inputs": {"L-TEXT": "banana", "L-CH": "a"}, "expect": "bnn"},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-J PIC 9(4).",
        "       01 WS-C PIC X."]))


# ──────────────────────────────────────────────────────────────────────────
# BATCH 2: VARIANTI DI SOSTITUZIONE CON INSPECT REPLACING
# ──────────────────────────────────────────────────────────────────────────

# 11. RPL-CH variant: replace_char con EVALUATE
A(custom(
    "ID-RPL-CH-ALT1", "replace_char", "idiom",
    [("L-TEXT", "PIC X(50)"), ("L-FROM", "PIC X"), ("L-TO", "PIC X")], "PIC X(50)",
    ["Replace every occurrence of from-char with to-char.",
     ">>> replace_char('aba', 'a', 'x')", '"xbx"'],
    """\
           MOVE L-TEXT TO RESULT
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 50
               MOVE RESULT(WS-I:1) TO WS-C
               EVALUATE TRUE
                   WHEN WS-C = L-FROM
                       MOVE L-TO TO RESULT(WS-I:1)
               END-EVALUATE
           END-PERFORM""",
    {"inputs": {"L-TEXT": "aba", "L-FROM": "a", "L-TO": "x"}, "expect": "xbx"},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-C PIC X."]))


# 12. STAR-VOWEL variant: star_vowels con INSPECT REPLACING ALL
A(custom(
    "ID-STR-VOWEL-ALT1", "star_vowels", "idiom",
    [("L-TEXT", "PIC X(50)")], "PIC X(50)",
    ["Replace vowels with '*'.",
     ">>> star_vowels('hello')", '"h*ll*"'],
    """\
           MOVE L-TEXT TO RESULT
           INSPECT RESULT REPLACING ALL "a" BY "*"
           INSPECT RESULT REPLACING ALL "e" BY "*"
           INSPECT RESULT REPLACING ALL "i" BY "*"
           INSPECT RESULT REPLACING ALL "o" BY "*"
           INSPECT RESULT REPLACING ALL "u" BY "*" """,
    {"inputs": {"L-TEXT": "hello"}, "expect": "h*ll*"},
    ws=[]))


# 13. CAP-1 variant: capitalize con FUNCTION
A(custom(
    "ID-CAP-1-ALT1", "capitalize", "idiom",
    [("L-TEXT", "PIC X(50)")], "PIC X(50)",
    ["Capitalize: first letter upper, the rest lower.",
     ">>> capitalize('hELLO')", '"Hello"'],
    """\
           MOVE FUNCTION LOWER-CASE(L-TEXT) TO RESULT
           MOVE FUNCTION UPPER-CASE(RESULT(1:1)) TO RESULT(1:1)""",
    {"inputs": {"L-TEXT": "hELLO"}, "expect": "Hello"},
    ws=[]))


# 14. SWP-CS variant: swap_case con EVALUATE
A(custom(
    "ID-SWP-CS-ALT1", "swap_case", "idiom",
    [("L-TEXT", "PIC X(50)")], "PIC X(50)",
    ["Swap the case of each letter.",
     ">>> swap_case('aB')", '"Ab"'],
    """\
           MOVE SPACES TO RESULT
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 50
               MOVE L-TEXT(WS-I:1) TO WS-C
               EVALUATE TRUE
                   WHEN WS-C >= "a" AND WS-C <= "z"
                       MOVE FUNCTION UPPER-CASE(WS-C)
                           TO RESULT(WS-I:1)
                   WHEN WS-C >= "A" AND WS-C <= "Z"
                       MOVE FUNCTION LOWER-CASE(WS-C)
                           TO RESULT(WS-I:1)
                   WHEN OTHER
                       MOVE WS-C TO RESULT(WS-I:1)
               END-EVALUATE
           END-PERFORM""",
    {"inputs": {"L-TEXT": "aBcD"}, "expect": "AbCd"},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-C PIC X."]))


# 15. ALT-CS variant: alternate_case con versione compatta
A(custom(
    "ID-ALT-CS-ALT1", "alternate_case", "idiom",
    [("L-TEXT", "PIC X(50)")], "PIC X(50)",
    ["Alternate upper/lower starting with upper.",
     ">>> alternate_case('abcd')", '"AbCd"'],
    """\
           MOVE SPACES TO RESULT
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 50
               MOVE L-TEXT(WS-I:1) TO WS-C
               IF WS-C = SPACE
                   EXIT PERFORM
               END-IF
               IF FUNCTION MOD(WS-I, 2) = 1
                   MOVE FUNCTION UPPER-CASE(WS-C)
                       TO RESULT(WS-I:1)
               ELSE
                   MOVE FUNCTION LOWER-CASE(WS-C)
                       TO RESULT(WS-I:1)
               END-IF
           END-PERFORM""",
    {"inputs": {"L-TEXT": "abcd"}, "expect": "AbCd"},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-C PIC X."]))


# ──────────────────────────────────────────────────────────────────────────
# BATCH 3: VARIANTI DI FILTRO E CONTEGGIO CON EVALUATE
# ──────────────────────────────────────────────────────────────────────────

# 16. KP-VOW variant: keep_vowels con EVALUATE
A(custom(
    "ID-KP-VOW-ALT1", "keep_vowels", "idiom",
    [("L-TEXT", "PIC X(50)")], "PIC X(50)",
    ["Return only the vowels (aeiou) of the string, in order.",
     ">>> keep_vowels('hello')", '"eo"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 1 TO WS-J
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 50
               MOVE L-TEXT(WS-I:1) TO WS-C
               IF WS-C = SPACE
                   EXIT PERFORM
               END-IF
               EVALUATE WS-C
                   WHEN "a"
                       MOVE WS-C TO RESULT(WS-J:1)
                       ADD 1 TO WS-J
                   WHEN "e"
                       MOVE WS-C TO RESULT(WS-J:1)
                       ADD 1 TO WS-J
                   WHEN "i"
                       MOVE WS-C TO RESULT(WS-J:1)
                       ADD 1 TO WS-J
                   WHEN "o"
                       MOVE WS-C TO RESULT(WS-J:1)
                       ADD 1 TO WS-J
                   WHEN "u"
                       MOVE WS-C TO RESULT(WS-J:1)
                       ADD 1 TO WS-J
               END-EVALUATE
           END-PERFORM""",
    {"inputs": {"L-TEXT": "hello"}, "expect": "eo"},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-J PIC 9(4).",
        "       01 WS-C PIC X."]))


# 17. ALPHA variant: alpha_only con MOVE FUNCTION UPPER-CASE
A(custom(
    "ID-ALPHA-ALT1", "alpha_only", "idiom",
    [("L-TEXT", "PIC X(50)")], "PIC X(50)",
    ["Keep only alphabetic characters.",
     ">>> alpha_only('a1b2')", '"ab"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 1 TO WS-J
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 50
               MOVE L-TEXT(WS-I:1) TO WS-C
               MOVE FUNCTION UPPER-CASE(WS-C) TO WS-U
               IF (WS-U >= "A" AND WS-U <= "Z")
                   MOVE L-TEXT(WS-I:1) TO RESULT(WS-J:1)
                   ADD 1 TO WS-J
               END-IF
           END-PERFORM""",
    {"inputs": {"L-TEXT": "a1b2c"}, "expect": "abc"},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-J PIC 9(4).",
        "       01 WS-C PIC X.",
        "       01 WS-U PIC X."]))


# 18. DIGITS variant: digits_only con EVALUATE
A(custom(
    "ID-DIGITS-ALT1", "digits_only", "idiom",
    [("L-TEXT", "PIC X(50)")], "PIC X(50)",
    ["Keep only digit characters.",
     ">>> digits_only('a1b2')", '"12"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 1 TO WS-J
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 50
               MOVE L-TEXT(WS-I:1) TO WS-C
               EVALUATE TRUE
                   WHEN WS-C >= "0" AND WS-C <= "9"
                       MOVE WS-C TO RESULT(WS-J:1)
                       ADD 1 TO WS-J
               END-EVALUATE
           END-PERFORM""",
    {"inputs": {"L-TEXT": "a1b2c3"}, "expect": "123"},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-J PIC 9(4).",
        "       01 WS-C PIC X."]))


# ──────────────────────────────────────────────────────────────────────────
# BATCH 4: VARIANTI DI RICERCA E POSIZIONAMENTO
# ──────────────────────────────────────────────────────────────────────────

# 19. CNT-CHR variant: count_char con INSPECT TALLYING
A(custom(
    "ID-CNT-CHR-ALT1", "count_char", "idiom",
    [("L-TEXT", "PIC X(50)"), ("L-CH", "PIC X")], "PIC X(10)",
    ["Count occurrences of character and return as string.",
     ">>> count_char('aaa', 'a')", '"3"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 0 TO WS-COUNT
           INSPECT FUNCTION TRIM(L-TEXT) TALLYING WS-COUNT
               FOR ALL L-CH
           MOVE WS-COUNT TO WS-EDIT
           MOVE FUNCTION TRIM(WS-EDIT) TO RESULT""",
    {"inputs": {"L-TEXT": "aaa", "L-CH": "a"}, "expect": "3"},
    ws=["       01 WS-COUNT PIC 9(4).",
        "       01 WS-EDIT PIC Z(3)9."]))


# 20. IDX-CH variant: index_of_char con loop
A(custom(
    "ID-IDX-CH-ALT1", "index_of_char", "idiom",
    [("L-TEXT", "PIC X(50)"), ("L-CH", "PIC X")], "PIC X(10)",
    ["Find position of character (1-indexed, or 0 if not found).",
     ">>> index_of_char('hello', 'l')", '"3"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 0 TO WS-POS
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 50
               IF L-TEXT(WS-I:1) = L-CH
                   MOVE WS-I TO WS-POS
                   EXIT PERFORM
               END-IF
               IF L-TEXT(WS-I:1) = SPACE
                   EXIT PERFORM
               END-IF
           END-PERFORM
           MOVE WS-POS TO WS-EDIT
           MOVE FUNCTION TRIM(WS-EDIT) TO RESULT""",
    {"inputs": {"L-TEXT": "hello", "L-CH": "l"}, "expect": "3"},
    ws=["       01 WS-I   PIC 9(4).",
        "       01 WS-POS PIC 9(4).",
        "       01 WS-EDIT PIC Z(3)9."]))


# 21. ROT-L variant: rotate_left con COMPUTE
A(custom(
    "ID-ROT-L-ALT1", "rotate_left", "idiom",
    [("L-TEXT", "PIC X(50)"), ("L-K", "PIC 9(4)")], "PIC X(50)",
    ["Rotate string left by k positions (e.g., 'abcd' left 1 -> 'bcda').",
     ">>> rotate_left('abcd', 1)", '"bcda"'],
    """\
           MOVE SPACES TO RESULT
           MOVE FUNCTION TRIM(L-TEXT) TO WS-TRIMMED
           COMPUTE WS-LEN = FUNCTION LENGTH(FUNCTION TRIM(WS-TRIMMED))
           COMPUTE WS-K = FUNCTION MOD(L-K, WS-LEN) + 1
           MOVE WS-TRIMMED(WS-K:) TO WS-PART1
           MOVE WS-TRIMMED(1:WS-K - 1) TO WS-PART2
           STRING WS-PART1 DELIMITED BY SPACE
                  WS-PART2 DELIMITED BY SPACE
                  INTO RESULT""",
    {"inputs": {"L-TEXT": "abcd", "L-K": 1}, "expect": "bcda"},
    ws=["       01 WS-TRIMMED PIC X(50).",
        "       01 WS-LEN PIC 9(4).",
        "       01 WS-K PIC 9(4).",
        "       01 WS-PART1 PIC X(50).",
        "       01 WS-PART2 PIC X(50)."]))


# 22. ROT-R variant: rotate_right con versione compatta
A(custom(
    "ID-ROT-R-ALT1", "rotate_right", "idiom",
    [("L-TEXT", "PIC X(50)"), ("L-K", "PIC 9(4)")], "PIC X(50)",
    ["Rotate string right by k positions (e.g., 'abcd' right 1 -> 'dabc').",
     ">>> rotate_right('abcd', 1)", '"dabc"'],
    """\
           MOVE SPACES TO RESULT
           MOVE FUNCTION TRIM(L-TEXT) TO WS-TRIMMED
           COMPUTE WS-LEN = FUNCTION LENGTH(FUNCTION TRIM(WS-TRIMMED))
           COMPUTE WS-K = FUNCTION MOD(L-K, WS-LEN)
           COMPUTE WS-START = WS-LEN - WS-K + 1
           MOVE WS-TRIMMED(WS-START:) TO WS-PART1
           MOVE WS-TRIMMED(1:WS-START - 1) TO WS-PART2
           STRING WS-PART1 DELIMITED BY SPACE
                  WS-PART2 DELIMITED BY SPACE
                  INTO RESULT""",
    {"inputs": {"L-TEXT": "abcd", "L-K": 1}, "expect": "dabc"},
    ws=["       01 WS-TRIMMED PIC X(50).",
        "       01 WS-LEN PIC 9(4).",
        "       01 WS-K PIC 9(4).",
        "       01 WS-START PIC 9(4).",
        "       01 WS-PART1 PIC X(50).",
        "       01 WS-PART2 PIC X(50)."]))


# ──────────────────────────────────────────────────────────────────────────
# BATCH 5: VARIANTI DI TRIM E PADDING
# ──────────────────────────────────────────────────────────────────────────

# 23. LTRIM variant: left_trim con loop e scan
A(custom(
    "ID-LTRIM-ALT1", "left_trim", "idiom",
    [("L-TEXT", "PIC X(50)")], "PIC X(50)",
    ["Remove leading spaces.",
     ">>> left_trim('  abc')", '"abc"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 1 TO WS-START
           PERFORM UNTIL WS-START > 50
               IF L-TEXT(WS-START:1) NOT = SPACE
                   EXIT PERFORM
               END-IF
               ADD 1 TO WS-START
           END-PERFORM
           MOVE 1 TO WS-J
           PERFORM VARYING WS-I FROM WS-START BY 1 UNTIL WS-I > 50
               IF L-TEXT(WS-I:1) = SPACE
                   EXIT PERFORM
               END-IF
               MOVE L-TEXT(WS-I:1) TO RESULT(WS-J:1)
               ADD 1 TO WS-J
           END-PERFORM""",
    {"inputs": {"L-TEXT": "  abc"}, "expect": "abc"},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-J PIC 9(4).",
        "       01 WS-START PIC 9(4)."]))



# 24. RTRIM variant: right_trim con FUNCTION REVERSE
A(custom(
    "ID-RTRIM-ALT1", "right_trim", "idiom",
    [("L-TEXT", "PIC X(50)")], "PIC X(50)",
    ["Remove trailing spaces.",
     ">>> right_trim('abc  ')", '"abc"'],
    """\
           MOVE FUNCTION TRIM(L-TEXT) TO RESULT""",
    {"inputs": {"L-TEXT": "abc  "}, "expect": "abc"},
    ws=[]))


# 25. PAD-L variant: pad_left con loop di MOVE
A(custom(
    "ID-PAD-L-ALT1", "pad_left", "idiom",
    [("L-TEXT", "PIC X(30)"), ("L-CH", "PIC X"), ("L-WIDTH", "PIC 9(4)")], "PIC X(50)",
    ["Pad left with character to reach width.",
     ">>> pad_left('ab', '*', 5)", '"***ab"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 1 TO WS-J
           MOVE 30 TO WS-LEN
           PERFORM UNTIL WS-LEN = 0
               IF L-TEXT(WS-LEN:1) = SPACE
                   SUBTRACT 1 FROM WS-LEN
               ELSE
                   EXIT PERFORM
               END-IF
           END-PERFORM
           COMPUTE WS-PAD = L-WIDTH - WS-LEN
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > WS-PAD
               MOVE L-CH TO RESULT(WS-J:1)
               ADD 1 TO WS-J
           END-PERFORM
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > WS-LEN
               MOVE L-TEXT(WS-I:1) TO RESULT(WS-J:1)
               ADD 1 TO WS-J
           END-PERFORM""",
    {"inputs": {"L-TEXT": "ab", "L-CH": "*", "L-WIDTH": 5}, "expect": "***ab"},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-J PIC 9(4).",
        "       01 WS-LEN PIC 9(4).",
        "       01 WS-PAD PIC 9(4)."]))


# 26. PAD-R variant: pad_right con loop
A(custom(
    "ID-PAD-R-ALT1", "pad_right", "idiom",
    [("L-TEXT", "PIC X(30)"), ("L-CH", "PIC X"), ("L-WIDTH", "PIC 9(4)")], "PIC X(50)",
    ["Pad right with character to reach width.",
     ">>> pad_right('ab', '*', 5)", '"ab***"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 1 TO WS-J
           MOVE 30 TO WS-LEN
           PERFORM UNTIL WS-LEN = 0
               IF L-TEXT(WS-LEN:1) = SPACE
                   SUBTRACT 1 FROM WS-LEN
               ELSE
                   EXIT PERFORM
               END-IF
           END-PERFORM
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > WS-LEN
               MOVE L-TEXT(WS-I:1) TO RESULT(WS-J:1)
               ADD 1 TO WS-J
           END-PERFORM
           COMPUTE WS-PAD = L-WIDTH - WS-LEN
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > WS-PAD
               MOVE L-CH TO RESULT(WS-J:1)
               ADD 1 TO WS-J
           END-PERFORM""",
    {"inputs": {"L-TEXT": "ab", "L-CH": "*", "L-WIDTH": 5}, "expect": "ab***"},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-J PIC 9(4).",
        "       01 WS-LEN PIC 9(4).",
        "       01 WS-PAD PIC 9(4)."]))


# ──────────────────────────────────────────────────────────────────────────
# BATCH 6: VARIANTI NUMERICHE CON VERBI COBOL DIVERSI
# ──────────────────────────────────────────────────────────────────────────

# 27. GCD variant: gcd con SUBTRACT
A(custom(
    "ID-GCD-2-ALT1", "gcd", "idiom",
    [("L-A", "PIC S9(9)"), ("L-B", "PIC S9(9)")],
    "PIC S9(9)",
    ["Return the greatest common divisor of a and b.",
     ">>> gcd(12, 8)", "4"],
    """\
           MOVE FUNCTION ABS(L-A) TO WS-A
           MOVE FUNCTION ABS(L-B) TO WS-B
           PERFORM UNTIL WS-B = 0
               MOVE FUNCTION MOD(WS-A, WS-B) TO WS-T
               MOVE WS-B TO WS-A
               MOVE WS-T TO WS-B
           END-PERFORM
           MOVE WS-A TO RESULT""",
    {"inputs": {"L-A": 12, "L-B": 8}, "expect": "4"},
    ws=["       01 WS-A PIC S9(9).",
        "       01 WS-B PIC S9(9).",
        "       01 WS-T PIC S9(9)."]))


# 28. Digit-Sum variant: digit_sum con DIVIDE ... BY ... GIVING ... REMAINDER
A(custom(
    "ID-DIGIT-SUM-1-ALT1", "digit_sum", "idiom",
    [("L-N", "PIC S9(9)")],
    "PIC S9(9)",
    ["Return the sum of digits of n.",
     ">>> digit_sum(123)", "6"],
    """\
           MOVE FUNCTION ABS(L-N) TO WS-N
           MOVE 0 TO RESULT
           PERFORM UNTIL WS-N = 0
               DIVIDE WS-N BY 10 GIVING WS-N REMAINDER WS-D
               ADD WS-D TO RESULT
           END-PERFORM""",
    {"inputs": {"L-N": 123}, "expect": "6"},
    ws=["       01 WS-N PIC S9(9).",
        "       01 WS-D PIC 9(4)."]))


# 29. Is-Even variant: is_even con DIVIDE ... GIVING ... REMAINDER
A(custom(
    "ID-IS-EVEN-1-ALT1", "is_even", "idiom",
    [("L-N", "PIC S9(9)")],
    "PIC 9",
    ["Return 1 if n is even, else 0.",
     ">>> is_even(4)", "1"],
    """\
           DIVIDE L-N BY 2 GIVING WS-Q REMAINDER WS-R
           IF WS-R = 0
               MOVE 1 TO RESULT
           ELSE
               MOVE 0 TO RESULT
           END-IF""",
    {"inputs": {"L-N": 4}, "expect": "1"},
    ws=["       01 WS-Q PIC S9(9).",
        "       01 WS-R PIC 9."]))


# 30. Is-Odd variant: is_odd con DIVIDE
A(custom(
    "ID-IS-ODD-1-ALT1", "is_odd", "idiom",
    [("L-N", "PIC S9(9)")],
    "PIC 9",
    ["Return 1 if n is odd, else 0.",
     ">>> is_odd(3)", "1"],
    """\
           DIVIDE L-N BY 2 GIVING WS-Q REMAINDER WS-R
           IF WS-R NOT = 0
               MOVE 1 TO RESULT
           ELSE
               MOVE 0 TO RESULT
           END-IF""",
    {"inputs": {"L-N": 3}, "expect": "1"},
    ws=["       01 WS-Q PIC S9(9).",
        "       01 WS-R PIC 9."]))


# ──────────────────────────────────────────────────────────────────────────
# BATCH 7: VARIANTI LIST CON OPERATORI DIVERSI
# ──────────────────────────────────────────────────────────────────────────

# 31. DOUBLE-EACH variant: double_each con ADD
A(custom(
    "ID-DOUBLE-EACH-ALT1", "double_each", "list",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Return a list where each element is doubled.",
     ">>> double_each([1, 2, 3], 3)", "[2, 4, 6]"],
    """\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               ADD 1 TO WS-RJ
               MOVE L-VALUES(WS-I) TO RESULT(WS-RJ)
               ADD L-VALUES(WS-I) TO RESULT(WS-RJ)
           END-PERFORM""",
    {"inputs": {"L-VALUES": [1, 2, 3], "L-COUNT": 3},
     "expect": [2, 4, 6]},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-RJ PIC 9(4)."]))


# 32. SQUARES variant: squares con MULTIPLY ... BY ... GIVING
A(custom(
    "ID-SQUARES-ALT1", "squares", "list",
    [("L-VALUES", "OCCURS 15 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Return a list of squares of the input elements.",
     ">>> squares([1, 2, 3], 3)", "[1, 4, 9]"],
    """\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               ADD 1 TO WS-RJ
               MULTIPLY L-VALUES(WS-I) BY L-VALUES(WS-I)
                   GIVING RESULT(WS-RJ)
           END-PERFORM""",
    {"inputs": {"L-VALUES": [1, 2, 3], "L-COUNT": 3},
     "expect": [1, 4, 9]},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-RJ PIC 9(4)."]))


# 33. ADD-K variant: add_k_each con MOVE+ADD
A(custom(
    "ID-ADD-K-ALT1", "add_k_each", "list",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)"),
     ("L-K", "PIC S9(9)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Add k to each element in the list.",
     ">>> add_k([1, 2, 3], 3, 10)", "[11, 12, 13]"],
    """\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               ADD 1 TO WS-RJ
               MOVE L-VALUES(WS-I) TO RESULT(WS-RJ)
               ADD L-K TO RESULT(WS-RJ)
           END-PERFORM""",
    {"inputs": {"L-VALUES": [1, 2, 3], "L-COUNT": 3, "L-K": 10},
     "expect": [11, 12, 13]},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-RJ PIC 9(4)."]))


# 34. NEGATE variant: negate_each con SUBTRACT
A(custom(
    "ID-NEGATE-ALT1", "negate_each", "list",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Negate each element in the list.",
     ">>> negate([1, -2, 3], 3)", "[-1, 2, -3]"],
    """\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               ADD 1 TO WS-RJ
               MOVE 0 TO RESULT(WS-RJ)
               SUBTRACT L-VALUES(WS-I) FROM RESULT(WS-RJ)
           END-PERFORM""",
    {"inputs": {"L-VALUES": [1, -2, 3], "L-COUNT": 3},
     "expect": [-1, 2, -3]},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-RJ PIC 9(4)."]))


# 35. ABS-VALUES variant: abs_values con IF/ELSE per negativi
A(custom(
    "ID-ABS-VALUES-ALT1", "abs_values", "list",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Return a list of absolute values.",
     ">>> abs_values([-1, 2, -3], 3)", "[1, 2, 3]"],
    """\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               ADD 1 TO WS-RJ
               IF L-VALUES(WS-I) < 0
                   MOVE 0 TO RESULT(WS-RJ)
                   SUBTRACT L-VALUES(WS-I) FROM RESULT(WS-RJ)
               ELSE
                   MOVE L-VALUES(WS-I) TO RESULT(WS-RJ)
               END-IF
           END-PERFORM""",
    {"inputs": {"L-VALUES": [-1, 2, -3], "L-COUNT": 3},
     "expect": [1, 2, 3]},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-RJ PIC 9(4)."]))


# 36. REVERSE-ARR variant: reverse_array con stile compatto
A(custom(
    "ID-REVERSE-ARR-ALT1", "reverse_array", "list",
    [("L-VALUES", "OCCURS 15 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Return the input list reversed.",
     ">>> reverse([1, 2, 3], 3)", "[3, 2, 1]"],
    """\
           MOVE 0 TO WS-RJ
           MOVE L-COUNT TO WS-I
           PERFORM UNTIL WS-I < 1
               ADD 1 TO WS-RJ
               MOVE L-VALUES(WS-I) TO RESULT(WS-RJ)
               SUBTRACT 1 FROM WS-I
           END-PERFORM""",
    {"inputs": {"L-VALUES": [1, 2, 3], "L-COUNT": 3},
     "expect": [3, 2, 1]},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-RJ PIC 9(4)."]))


# 37. SCALE variant: scale_by_k con MULTIPLY
A(custom(
    "ID-SCALE-ALT1", "scale_by_k", "list",
    [("L-VALUES", "OCCURS 15 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)"),
     ("L-K", "PIC S9(9)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Multiply each element by k.",
     ">>> scale_by_k([1, 2, 3], 3, 5)", "[5, 10, 15]"],
    """\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               ADD 1 TO WS-RJ
               MULTIPLY L-VALUES(WS-I) BY L-K
                   GIVING RESULT(WS-RJ)
           END-PERFORM""",
    {"inputs": {"L-VALUES": [1, 2, 3], "L-COUNT": 3, "L-K": 5},
     "expect": [5, 10, 15]},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-RJ PIC 9(4)."]))


# 38. SUBTRACT-K variant: subtract_k_each con MOVE+SUBTRACT
A(custom(
    "ID-SUBTRACT-K-ALT1", "subtract_k_each", "list",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)"),
     ("L-K", "PIC S9(9)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Subtract k from each element.",
     ">>> subtract_k([10, 20, 30], 3, 5)", "[5, 15, 25]"],
    """\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               ADD 1 TO WS-RJ
               MOVE L-VALUES(WS-I) TO RESULT(WS-RJ)
               SUBTRACT L-K FROM RESULT(WS-RJ)
           END-PERFORM""",
    {"inputs": {"L-VALUES": [10, 20, 30], "L-COUNT": 3, "L-K": 5},
     "expect": [5, 15, 25]},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-RJ PIC 9(4)."]))


# 39. DIVIDE-K variant: divide_k_each con DIVIDE ... GIVING
A(custom(
    "ID-DIVIDE-K-ALT1", "divide_k_each", "list",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)"),
     ("L-K", "PIC S9(9)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Divide each element by k.",
     ">>> divide_k([20, 40, 60], 3, 10)", "[2, 4, 6]"],
    """\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               ADD 1 TO WS-RJ
               IF L-K NOT = 0
                   DIVIDE L-VALUES(WS-I) BY L-K
                       GIVING RESULT(WS-RJ)
               ELSE
                   MOVE 0 TO RESULT(WS-RJ)
               END-IF
           END-PERFORM""",
    {"inputs": {"L-VALUES": [20, 40, 60], "L-COUNT": 3, "L-K": 10},
     "expect": [2, 4, 6]},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-RJ PIC 9(4)."]))


# 40. HALF variant: half_each con DIVIDE
A(custom(
    "ID-HALF-ALT1", "half_each", "list",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Divide each element by 2 (integer division).",
     ">>> half([2, 4, 6, 7], 4)", "[1, 2, 3, 3]"],
    """\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               ADD 1 TO WS-RJ
               DIVIDE L-VALUES(WS-I) BY 2 GIVING RESULT(WS-RJ)
           END-PERFORM""",
    {"inputs": {"L-VALUES": [2, 4, 6, 7], "L-COUNT": 4},
     "expect": [1, 2, 3, 3]},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-RJ PIC 9(4)."]))


# 41. TRIPLET variant: triplet_each con MULTIPLY ... GIVING
A(custom(
    "ID-TRIPLET-ALT1", "triplet_each", "list",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Triple each element in the list.",
     ">>> triplet([1, 2, 3], 3)", "[3, 6, 9]"],
    """\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               ADD 1 TO WS-RJ
               MULTIPLY L-VALUES(WS-I) BY 3 GIVING RESULT(WS-RJ)
           END-PERFORM""",
    {"inputs": {"L-VALUES": [1, 2, 3], "L-COUNT": 3},
     "expect": [3, 6, 9]},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-RJ PIC 9(4)."]))


# 42. PREFIX-SUM variant: prefix_sum con versione compatta
A(custom(
    "ID-PREFIX-SUM-ALT1", "prefix_sum", "list",
    [("L-VALUES", "OCCURS 15 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Return cumulative sums (prefix sum array).",
     ">>> prefix_sum([1, 2, 3], 3)", "[1, 3, 6]"],
    """\
           MOVE 0 TO WS-SUM
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               ADD 1 TO WS-RJ
               MOVE L-VALUES(WS-I) TO WS-V
               ADD WS-V TO WS-SUM
               MOVE WS-SUM TO RESULT(WS-RJ)
           END-PERFORM""",
    {"inputs": {"L-VALUES": [1, 2, 3], "L-COUNT": 3},
     "expect": [1, 3, 6]},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-RJ PIC 9(4).",
        "       01 WS-SUM PIC S9(10).",
        "       01 WS-V PIC S9(10)."]))


# ──────────────────────────────────────────────────────────────────────────
# BATCH 8: VARIANTI DI FILTRO CON EVALUATE
# ──────────────────────────────────────────────────────────────────────────

# 43. ODD-FILTER variant: odd_filter con DIVIDE
A(custom(
    "ID-ODD-FILTER-ALT1", "odd_filter", "list",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Filter to keep only odd numbers.",
     ">>> odd_filter([1, 2, 3, 4, 5], 5)", "[1, 3, 5]"],
    """\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               DIVIDE L-VALUES(WS-I) BY 2 GIVING WS-Q REMAINDER WS-R
               IF WS-R NOT = 0
                   ADD 1 TO WS-RJ
                   MOVE L-VALUES(WS-I) TO RESULT(WS-RJ)
               END-IF
           END-PERFORM""",
    {"inputs": {"L-VALUES": [1, 2, 3, 4, 5], "L-COUNT": 5},
     "expect": [1, 3, 5]},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-RJ PIC 9(4).",
        "       01 WS-Q PIC S9(9).",
        "       01 WS-R PIC 9."]))


# 44. EVEN-FILTER variant: even_filter con DIVIDE
A(custom(
    "ID-EVEN-FILTER-ALT1", "even_filter", "list",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Filter to keep only even numbers.",
     ">>> even_filter([1, 2, 3, 4, 5], 5)", "[2, 4]"],
    """\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               DIVIDE L-VALUES(WS-I) BY 2 GIVING WS-Q REMAINDER WS-R
               IF WS-R = 0
                   ADD 1 TO WS-RJ
                   MOVE L-VALUES(WS-I) TO RESULT(WS-RJ)
               END-IF
           END-PERFORM""",
    {"inputs": {"L-VALUES": [1, 2, 3, 4, 5], "L-COUNT": 5},
     "expect": [2, 4]},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-RJ PIC 9(4).",
        "       01 WS-Q PIC S9(9).",
        "       01 WS-R PIC 9."]))


# 45. GREATER-K variant: greater_than_k con EVALUATE
A(custom(
    "ID-GREATER-K-ALT1", "greater_than_k", "list",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)"),
     ("L-K", "PIC S9(9)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Filter to keep only elements greater than k.",
     ">>> greater_than([1, 5, 3, 8, 2], 5, 3)", "[5, 8]"],
    """\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               EVALUATE TRUE
                   WHEN L-VALUES(WS-I) > L-K
                       ADD 1 TO WS-RJ
                       MOVE L-VALUES(WS-I) TO RESULT(WS-RJ)
               END-EVALUATE
           END-PERFORM""",
    {"inputs": {"L-VALUES": [1, 5, 3, 8, 2], "L-COUNT": 5, "L-K": 3},
     "expect": [5, 8]},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-RJ PIC 9(4)."]))


# 46. LESS-K variant: less_than_k con EVALUATE
A(custom(
    "ID-LESS-K-ALT1", "less_than_k", "list",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)"),
     ("L-K", "PIC S9(9)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Filter to keep only elements less than k.",
     ">>> less_than([1, 5, 3, 8, 2], 5, 5)", "[1, 3, 2]"],
    """\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               EVALUATE TRUE
                   WHEN L-VALUES(WS-I) < L-K
                       ADD 1 TO WS-RJ
                       MOVE L-VALUES(WS-I) TO RESULT(WS-RJ)
               END-EVALUATE
           END-PERFORM""",
    {"inputs": {"L-VALUES": [1, 5, 3, 8, 2], "L-COUNT": 5, "L-K": 5},
     "expect": [1, 3, 2]},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-RJ PIC 9(4)."]))


# 47. RUNNING-MAX variant: running_max con versione compatta
A(custom(
    "ID-RUNNING-MAX-ALT1", "running_max", "list",
    [("L-VALUES", "OCCURS 15 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Return running maximum (max so far at each step).",
     ">>> running_max([1, 3, 2, 4], 4)", "[1, 3, 3, 4]"],
    """\
           MOVE -999999 TO WS-MAX
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               ADD 1 TO WS-RJ
               EVALUATE TRUE
                   WHEN L-VALUES(WS-I) > WS-MAX
                       MOVE L-VALUES(WS-I) TO WS-MAX
               END-EVALUATE
               MOVE WS-MAX TO RESULT(WS-RJ)
           END-PERFORM""",
    {"inputs": {"L-VALUES": [1, 3, 2, 4], "L-COUNT": 4},
     "expect": [1, 3, 3, 4]},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-RJ PIC 9(4).",
        "       01 WS-MAX PIC S9(10)."]))


# 48. RUNNING-MIN variant: running_min con EVALUATE
A(custom(
    "ID-RUNNING-MIN-ALT1", "running_min", "list",
    [("L-VALUES", "OCCURS 15 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Return running minimum (min so far at each step).",
     ">>> running_min([5, 3, 7, 2, 9], 5)", "[5, 3, 3, 2, 2]"],
    """\
           MOVE 999999 TO WS-MIN
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               ADD 1 TO WS-RJ
               EVALUATE TRUE
                   WHEN L-VALUES(WS-I) < WS-MIN
                       MOVE L-VALUES(WS-I) TO WS-MIN
               END-EVALUATE
               MOVE WS-MIN TO RESULT(WS-RJ)
           END-PERFORM""",
    {"inputs": {"L-VALUES": [5, 3, 7, 2, 9], "L-COUNT": 5},
     "expect": [5, 3, 3, 2, 2]},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-RJ PIC 9(4).",
        "       01 WS-MIN PIC S9(10)."]))


# 49. CLAMP variant: clamp_values con MOVE+IF
A(custom(
    "ID-CLAMP-ALT1", "clamp_values", "list",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)"),
     ("L-MIN", "PIC S9(9)"),
     ("L-MAX", "PIC S9(9)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Clamp each value between min and max.",
     ">>> clamp([1, 5, 3], 3, 2, 4)", "[2, 4, 3]"],
    """\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               ADD 1 TO WS-RJ
               EVALUATE TRUE
                   WHEN L-VALUES(WS-I) < L-MIN
                       MOVE L-MIN TO RESULT(WS-RJ)
                   WHEN L-VALUES(WS-I) > L-MAX
                       MOVE L-MAX TO RESULT(WS-RJ)
                   WHEN OTHER
                       MOVE L-VALUES(WS-I) TO RESULT(WS-RJ)
               END-EVALUATE
           END-PERFORM""",
    {"inputs": {"L-VALUES": [1, 5, 3], "L-COUNT": 3, "L-MIN": 2, "L-MAX": 4},
     "expect": [2, 4, 3]},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-RJ PIC 9(4)."]))


# 50. MOD-K variant: mod_k_each con DIVIDE
A(custom(
    "ID-MOD-K-ALT1", "mod_k_each", "list",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)"),
     ("L-K", "PIC 9(9)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Return remainders when dividing each element by k.",
     ">>> mod_k([5, 10, 15], 3, 3)", "[2, 1, 0]"],
    """\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               ADD 1 TO WS-RJ
               DIVIDE L-VALUES(WS-I) BY L-K
                   GIVING WS-Q REMAINDER RESULT(WS-RJ)
           END-PERFORM""",
    {"inputs": {"L-VALUES": [5, 10, 15], "L-COUNT": 3, "L-K": 3},
     "expect": [2, 1, 0]},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-RJ PIC 9(4).",
        "       01 WS-Q PIC S9(9)."]))


# 51. RANGE variant: range_list con PERFORM ... TIMES
A(custom(
    "ID-RANGE-ALT1", "range_list", "list",
    [("L-N", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Generate a list of integers from 0 to n inclusive.",
     ">>> range_list(4)", "[0, 1, 2, 3, 4]"],
    """\
           MOVE 0 TO WS-RJ
           MOVE 0 TO WS-I
           PERFORM UNTIL WS-I > L-N
               ADD 1 TO WS-RJ
               MOVE WS-I TO RESULT(WS-RJ)
               ADD 1 TO WS-I
           END-PERFORM""",
    {"inputs": {"L-N": 4},
     "expect": [0, 1, 2, 3, 4]},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-RJ PIC 9(4)."]))


# 52. MULTIPLES variant: multiples_of_k con MULTIPLY ... GIVING
A(custom(
    "ID-MULTIPLES-ALT1", "multiples_of_k", "list",
    [("L-K", "PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Generate the first count multiples of k (k, 2k, 3k, ...).",
     ">>> multiples_of_k(3, 5)", "[3, 6, 9, 12, 15]"],
    """\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               ADD 1 TO WS-RJ
               MULTIPLY WS-I BY L-K GIVING RESULT(WS-RJ)
           END-PERFORM""",
    {"inputs": {"L-K": 3, "L-COUNT": 5},
     "expect": [3, 6, 9, 12, 15]},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-RJ PIC 9(4)."]))


# 53. ALTERNATE variant: alternate con versione compatta
A(custom(
    "ID-ALTERNATE-ALT1", "alternate", "list",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Return every other element starting from the first.",
     ">>> alternate([1, 2, 3, 4, 5], 5)", "[1, 3, 5]"],
    """\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 1 BY 2 UNTIL WS-I > L-COUNT
               ADD 1 TO WS-RJ
               MOVE L-VALUES(WS-I) TO RESULT(WS-RJ)
           END-PERFORM""",
    {"inputs": {"L-VALUES": [1, 2, 3, 4, 5], "L-COUNT": 5},
     "expect": [1, 3, 5]},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-RJ PIC 9(4)."]))


# 54. SIGN-NEG variant: sign_to_positive con IF
A(custom(
    "ID-SIGN-NEG-ALT1", "sign_to_positive", "list",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Convert negative numbers to positive, keep positives.",
     ">>> sign_to_positive([-5, 3, -2, 4], 4)", "[5, 3, 2, 4]"],
    """\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               ADD 1 TO WS-RJ
               IF L-VALUES(WS-I) < 0
                   MOVE 0 TO RESULT(WS-RJ)
                   SUBTRACT L-VALUES(WS-I) FROM RESULT(WS-RJ)
               ELSE
                   MOVE L-VALUES(WS-I) TO RESULT(WS-RJ)
               END-IF
           END-PERFORM""",
    {"inputs": {"L-VALUES": [-5, 3, -2, 4], "L-COUNT": 4},
     "expect": [5, 3, 2, 4]},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-RJ PIC 9(4)."]))


# ──────────────────────────────────────────────────────────────────────────
# BATCH 9: ULTIME VARIANTI (55-60)
# ──────────────────────────────────────────────────────────────────────────

# 55. Stringa: REP-STR variant: repeat_string con nested loop
A(custom(
    "ID-REP-STR-ALT1", "repeat_string", "idiom",
    [("L-TEXT", "PIC X(20)"), ("L-N", "PIC 9(4)")], "PIC X(80)",
    ["Repeat the string n times.",
     ">>> repeat_string('ab', 3)", '"ababab"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 20 TO WS-LEN
           PERFORM UNTIL WS-LEN = 0
               IF L-TEXT(WS-LEN:1) = SPACE
                   SUBTRACT 1 FROM WS-LEN
               ELSE
                   EXIT PERFORM
               END-IF
           END-PERFORM
           MOVE 1 TO WS-J
           PERFORM VARYING WS-N FROM 1 BY 1 UNTIL WS-N > L-N
               PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > WS-LEN
                   MOVE L-TEXT(WS-I:1) TO RESULT(WS-J:1)
                   ADD 1 TO WS-J
               END-PERFORM
           END-PERFORM""",
    {"inputs": {"L-TEXT": "ab", "L-N": 3}, "expect": "ababab"},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-J PIC 9(4).",
        "       01 WS-N PIC 9(4).",
        "       01 WS-LEN PIC 9(4)."]))



# 56. Stringa: INS-SEP variant: insert_sep con MOVE e loop
A(custom(
    "ID-INS-SEP-ALT1", "insert_sep", "idiom",
    [("L-TEXT", "PIC X(20)"), ("L-SEP", "PIC X")], "PIC X(50)",
    ["Insert the separator between each character.",
     ">>> insert_sep('abc', '-')", '"a-b-c"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 1 TO WS-J
           MOVE FUNCTION TRIM(L-TEXT) TO WS-TRIMMED
           PERFORM VARYING WS-I FROM 1 BY 1
               UNTIL WS-I > FUNCTION LENGTH(FUNCTION TRIM(WS-TRIMMED))
               IF WS-I > 1
                   MOVE L-SEP TO RESULT(WS-J:1)
                   ADD 1 TO WS-J
               END-IF
               MOVE WS-TRIMMED(WS-I:1) TO RESULT(WS-J:1)
               ADD 1 TO WS-J
           END-PERFORM""",
    {"inputs": {"L-TEXT": "abc", "L-SEP": "-"}, "expect": "a-b-c"},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-J PIC 9(4).",
        "       01 WS-TRIMMED PIC X(20)."]))


# 57. Stringa: RM-DUPL variant: remove_consecutive_dups
A(custom(
    "ID-RM-DUPL-ALT1", "remove_consecutive_dups", "idiom",
    [("L-TEXT", "PIC X(50)")], "PIC X(50)",
    ["Remove consecutive duplicate characters.",
     ">>> remove_consecutive_dups('aabba')", '"aba"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 1 TO WS-J
           MOVE SPACES TO WS-PREV
           MOVE FUNCTION TRIM(L-TEXT) TO WS-TRIMMED
           PERFORM VARYING WS-I FROM 1 BY 1
               UNTIL WS-I > FUNCTION LENGTH(FUNCTION TRIM(WS-TRIMMED))
               MOVE WS-TRIMMED(WS-I:1) TO WS-C
               IF WS-C NOT = WS-PREV
                   MOVE WS-C TO RESULT(WS-J:1)
                   ADD 1 TO WS-J
                   MOVE WS-C TO WS-PREV
               END-IF
           END-PERFORM""",
    {"inputs": {"L-TEXT": "aabba"}, "expect": "aba"},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-J PIC 9(4).",
        "       01 WS-C PIC X.",
        "       01 WS-PREV PIC X.",
        "       01 WS-TRIMMED PIC X(50)."]))


# 58. Stringa: CHR-AT variant: char_at con MOVE diretto
A(custom(
    "ID-CHAR-AT-ALT1", "char_at", "idiom",
    [("L-TEXT", "PIC X(50)"), ("L-POS", "PIC 9(4)")], "PIC X(1)",
    ["Get character at position (1-indexed).",
     ">>> char_at('hello', 2)", '"e"'],
    "           MOVE L-TEXT(L-POS:1) TO RESULT",
    {"inputs": {"L-TEXT": "hello", "L-POS": 2}, "expect": "e"},
    ws=[]))


# 59. Stringa: SUB-STR variant: substring con FUNCTION
A(custom(
    "ID-SUB-STR-ALT1", "substring", "idiom",
    [("L-TEXT", "PIC X(50)"), ("L-START", "PIC 9(4)"),
     ("L-LEN", "PIC 9(4)")], "PIC X(50)",
    ["Extract substring from position start for length.",
     ">>> substring('hello', 2, 3)", '"ell"'],
    """\
           MOVE SPACES TO RESULT
           MOVE L-TEXT(L-START:L-LEN) TO RESULT""",
    {"inputs": {"L-TEXT": "hello", "L-START": 2, "L-LEN": 3}, "expect": "ell"},
    ws=[]))


# 60. Lista: DUPLICATE-EACH variant
A(custom(
    "ID-DUPLICATE-EACH-ALT1", "duplicate_each", "list",
    [("L-VALUES", "OCCURS 15 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Insert duplicate of each element next to it.",
     ">>> duplicate_each([1, 2, 3], 3)", "[1, 1, 2, 2, 3, 3]"],
    """\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               ADD 1 TO WS-RJ
               MOVE L-VALUES(WS-I) TO RESULT(WS-RJ)
               ADD 1 TO WS-RJ
               MOVE L-VALUES(WS-I) TO RESULT(WS-RJ)
           END-PERFORM""",
    {"inputs": {"L-VALUES": [1, 2, 3], "L-COUNT": 3},
     "expect": [1, 1, 2, 2, 3, 3]},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-RJ PIC 9(4)."]))


# ──────────────────────────────────────────────────────────────────────────
# VALIDAZIONE E MAIN
# ──────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print(f"Validando {len(IDIOMS)} varianti idiomatiche...")
    passed = 0
    failed = 0

    for spec in IDIOMS:
        pid = spec["program_id"]
        domain = spec.get("domain", "idiom")

        if domain == "list":
            ok, msg = run_one_list(spec)
        else:
            ok, msg = run_one(spec)

        if ok:
            print(f"PASS: {pid}")
            passed += 1
        else:
            print(f"FAIL: {pid} - {msg}")
            failed += 1

    print(f"\n{passed}/{len(IDIOMS)} validati, {failed} falliti")
    if failed > 0:
        exit(1)
