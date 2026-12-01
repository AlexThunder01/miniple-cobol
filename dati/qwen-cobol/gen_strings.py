"""
Archetipi COBOLEval a OUTPUT STRINGA — runtime-verificati.

Motivazione (analisi eval epoch-2, 2026-07-01): il modello fallisce sulle stringhe
(11% pass vs 44% numerico). Cause confermate: usa `FUNCTION LENGTH` sui campi
LINKAGE `PIC X` fissi (restituisce la dimensione dichiarata, non la lunghezza
logica) e usa `STRING ... INTO RESULT` senza `WITH POINTER` (sovrascrive invece di
accodare). Questi archetipi insegnano gli idiomi CORRETTI:
  - `STRING ... WITH POINTER` per accodare in loop
  - lunghezza logica via scan dei trailing space (NON FUNCTION LENGTH sul campo fisso)
  - reference modification `X(pos:1)` per costruire il RESULT carattere per carattere
  - conversione numero→stringa senza zeri iniziali (PIC Z...9 + FUNCTION TRIM)

Ogni spec ha un `test` {inputs, expect}: il gate runtime (harness.run_one) compila
con cobc e verifica che RESULT combaci con l'expect. Vincolo fixed-format: ogni riga
del corpo ≤ colonna 72 (condizioni composte lunghe → IF annidati o forma abbreviata).

Uso:
  python3 gen_strings.py           # valida tutti via run_one
build_dataset.py importa STRINGS e le fa passare per il 3-gate (compile+decontam+runtime).
"""
from __future__ import annotations

from builders import custom

STRINGS: list[dict] = []
A = STRINGS.append


# ── STRING ... WITH POINTER: accodare (l'idioma #1 mancante) ───────────────────
A(custom(
    "SEQ-STR", "string_sequence", "string",
    [("L-N", "PIC 9(4)")], "PIC X(100)",
    ["Return a space-delimited string of numbers from 0 to n inclusive.",
     ">>> string_sequence(5)", '"0 1 2 3 4 5"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 1 TO WS-PTR
           PERFORM VARYING WS-I FROM 0 BY 1 UNTIL WS-I > L-N
               IF WS-I > 0
                   STRING " " DELIMITED BY SIZE
                          INTO RESULT WITH POINTER WS-PTR
               END-IF
               MOVE WS-I TO WS-EDIT
               STRING FUNCTION TRIM(WS-EDIT) DELIMITED BY SIZE
                      INTO RESULT WITH POINTER WS-PTR
           END-PERFORM""",
    {"inputs": {"L-N": 5}, "expect": "0 1 2 3 4 5"},
    ws=["       01 WS-I    PIC 9(4).",
        "       01 WS-PTR  PIC 9(4).",
        "       01 WS-EDIT PIC Z(3)9."]))

A(custom(
    "CAT-2", "concat", "string",
    [("L-A", "PIC X(25)"), ("L-B", "PIC X(25)")], "PIC X(50)",
    ["Concatenate a and b (trimming trailing spaces of each).",
     ">>> concat('foo', 'bar')", '"foobar"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 1 TO WS-PTR
           STRING FUNCTION TRIM(L-A) DELIMITED BY SIZE
                  FUNCTION TRIM(L-B) DELIMITED BY SIZE
                  INTO RESULT WITH POINTER WS-PTR""",
    {"inputs": {"L-A": "foo", "L-B": "bar"}, "expect": "foobar"},
    ws=["       01 WS-PTR PIC 9(4)."]))


# ── lunghezza logica via scan (NON FUNCTION LENGTH sul campo fisso) ────────────
A(custom(
    "REV-STR", "reverse_string", "string",
    [("L-TEXT", "PIC X(50)")], "PIC X(50)",
    ["Return the input string reversed (ignore trailing spaces).",
     ">>> reverse_string('abc')", '"cba"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 50 TO WS-LEN
           PERFORM UNTIL WS-LEN = 0
               IF L-TEXT(WS-LEN:1) = SPACE
                   SUBTRACT 1 FROM WS-LEN
               ELSE
                   EXIT PERFORM
               END-IF
           END-PERFORM
           MOVE 1 TO WS-J
           PERFORM VARYING WS-I FROM WS-LEN BY -1 UNTIL WS-I < 1
               MOVE L-TEXT(WS-I:1) TO RESULT(WS-J:1)
               ADD 1 TO WS-J
           END-PERFORM""",
    {"inputs": {"L-TEXT": "abc"}, "expect": "cba"},
    ws=["       01 WS-I   PIC 9(4).",
        "       01 WS-J   PIC 9(4).",
        "       01 WS-LEN PIC 9(4)."]))

A(custom(
    "MIRROR", "mirror", "string",
    [("L-TEXT", "PIC X(25)")], "PIC X(50)",
    ["Return the string followed by its reverse.",
     ">>> mirror('ab')", '"abba"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 25 TO WS-LEN
           PERFORM UNTIL WS-LEN = 0
               IF L-TEXT(WS-LEN:1) = SPACE
                   SUBTRACT 1 FROM WS-LEN
               ELSE
                   EXIT PERFORM
               END-IF
           END-PERFORM
           MOVE 1 TO WS-J
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > WS-LEN
               MOVE L-TEXT(WS-I:1) TO RESULT(WS-J:1)
               ADD 1 TO WS-J
           END-PERFORM
           PERFORM VARYING WS-I FROM WS-LEN BY -1 UNTIL WS-I < 1
               MOVE L-TEXT(WS-I:1) TO RESULT(WS-J:1)
               ADD 1 TO WS-J
           END-PERFORM""",
    {"inputs": {"L-TEXT": "ab"}, "expect": "abba"},
    ws=["       01 WS-I   PIC 9(4).",
        "       01 WS-J   PIC 9(4).",
        "       01 WS-LEN PIC 9(4)."]))

A(custom(
    "LAST-N", "last_n", "string",
    [("L-TEXT", "PIC X(50)"), ("L-N", "PIC 9(4)")], "PIC X(50)",
    ["Return the last n characters of the trimmed string.",
     ">>> last_n('hello', 2)", '"lo"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 50 TO WS-LEN
           PERFORM UNTIL WS-LEN = 0
               IF L-TEXT(WS-LEN:1) = SPACE
                   SUBTRACT 1 FROM WS-LEN
               ELSE
                   EXIT PERFORM
               END-IF
           END-PERFORM
           COMPUTE WS-START = WS-LEN - L-N + 1
           MOVE 1 TO WS-J
           PERFORM VARYING WS-I FROM WS-START BY 1 UNTIL WS-I > WS-LEN
               MOVE L-TEXT(WS-I:1) TO RESULT(WS-J:1)
               ADD 1 TO WS-J
           END-PERFORM""",
    {"inputs": {"L-TEXT": "hello", "L-N": 2}, "expect": "lo"},
    ws=["       01 WS-I     PIC 9(4).",
        "       01 WS-J     PIC 9(4).",
        "       01 WS-LEN   PIC 9(4).",
        "       01 WS-START PIC 9(4)."]))


# ── reference modification: costruire RESULT carattere per carattere ───────────
A(custom(
    "REP-CHR", "repeat_char", "string",
    [("L-CH", "PIC X"), ("L-N", "PIC 9(4)")], "PIC X(50)",
    ["Return a string of the character repeated n times.",
     ">>> repeat_char('x', 3)", '"xxx"'],
    """\
           MOVE SPACES TO RESULT
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-N
               MOVE L-CH TO RESULT(WS-I:1)
           END-PERFORM""",
    {"inputs": {"L-CH": "x", "L-N": 3}, "expect": "xxx"},
    ws=["       01 WS-I PIC 9(4)."]))

A(custom(
    "FST-N", "first_n", "string",
    [("L-TEXT", "PIC X(50)"), ("L-N", "PIC 9(4)")], "PIC X(50)",
    ["Return the first n characters of the string.",
     ">>> first_n('hello', 3)", '"hel"'],
    """\
           MOVE SPACES TO RESULT
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-N
               MOVE L-TEXT(WS-I:1) TO RESULT(WS-I:1)
           END-PERFORM""",
    {"inputs": {"L-TEXT": "hello", "L-N": 3}, "expect": "hel"},
    ws=["       01 WS-I PIC 9(4)."]))

A(custom(
    "DBL-CH", "double_chars", "string",
    [("L-TEXT", "PIC X(25)")], "PIC X(50)",
    ["Return the string with each character duplicated.",
     ">>> double_chars('ab')", '"aabb"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 1 TO WS-J
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 25
               IF L-TEXT(WS-I:1) NOT = SPACE
                   MOVE L-TEXT(WS-I:1) TO RESULT(WS-J:1)
                   ADD 1 TO WS-J
                   MOVE L-TEXT(WS-I:1) TO RESULT(WS-J:1)
                   ADD 1 TO WS-J
               END-IF
           END-PERFORM""",
    {"inputs": {"L-TEXT": "ab"}, "expect": "aabb"},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-J PIC 9(4)."]))

A(custom(
    "INS-SEP", "insert_sep", "string",
    [("L-TEXT", "PIC X(20)"), ("L-SEP", "PIC X")], "PIC X(50)",
    ["Insert the separator between each character.",
     ">>> insert_sep('abc', '-')", '"a-b-c"'],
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
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > WS-LEN
               IF WS-I > 1
                   MOVE L-SEP TO RESULT(WS-J:1)
                   ADD 1 TO WS-J
               END-IF
               MOVE L-TEXT(WS-I:1) TO RESULT(WS-J:1)
               ADD 1 TO WS-J
           END-PERFORM""",
    {"inputs": {"L-TEXT": "abc", "L-SEP": "-"}, "expect": "a-b-c"},
    ws=["       01 WS-I   PIC 9(4).",
        "       01 WS-J   PIC 9(4).",
        "       01 WS-LEN PIC 9(4)."]))


# ── filtri carattere per carattere (IF annidati per rispettare col-72) ─────────
A(custom(
    "RM-SPC", "remove_spaces", "string",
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

A(custom(
    "STRIP-C", "strip_char", "string",
    [("L-TEXT", "PIC X(50)"), ("L-CH", "PIC X")], "PIC X(50)",
    ["Remove all occurrences of the given character.",
     ">>> strip_char('banana', 'a')", '"bnn"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 1 TO WS-J
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 50
               MOVE L-TEXT(WS-I:1) TO WS-C
               IF WS-C NOT = SPACE
                   IF WS-C NOT = L-CH
                       MOVE WS-C TO RESULT(WS-J:1)
                       ADD 1 TO WS-J
                   END-IF
               END-IF
           END-PERFORM""",
    {"inputs": {"L-TEXT": "banana", "L-CH": "a"}, "expect": "bnn"},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-J PIC 9(4).",
        "       01 WS-C PIC X."]))

A(custom(
    "KP-VOW", "keep_vowels", "string",
    [("L-TEXT", "PIC X(50)")], "PIC X(50)",
    ["Return only the vowels (aeiou) of the string, in order.",
     ">>> keep_vowels('hello')", '"eo"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 1 TO WS-J
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 50
               MOVE L-TEXT(WS-I:1) TO WS-C
               IF WS-C = "a" OR "e" OR "i" OR "o" OR "u"
                   MOVE WS-C TO RESULT(WS-J:1)
                   ADD 1 TO WS-J
               END-IF
           END-PERFORM""",
    {"inputs": {"L-TEXT": "hello"}, "expect": "eo"},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-J PIC 9(4).",
        "       01 WS-C PIC X."]))

A(custom(
    "ALPHA", "alpha_only", "string",
    [("L-TEXT", "PIC X(50)")], "PIC X(50)",
    ["Keep only alphabetic characters.",
     ">>> alpha_only('a1b2')", '"ab"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 1 TO WS-J
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 50
               MOVE FUNCTION UPPER-CASE(L-TEXT(WS-I:1)) TO WS-U
               IF WS-U >= "A" AND WS-U <= "Z"
                   MOVE L-TEXT(WS-I:1) TO RESULT(WS-J:1)
                   ADD 1 TO WS-J
               END-IF
           END-PERFORM""",
    {"inputs": {"L-TEXT": "a1b2c"}, "expect": "abc"},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-J PIC 9(4).",
        "       01 WS-U PIC X."]))

A(custom(
    "DIGITS", "digits_only", "string",
    [("L-TEXT", "PIC X(50)")], "PIC X(50)",
    ["Keep only digit characters.",
     ">>> digits_only('a1b2')", '"12"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 1 TO WS-J
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 50
               MOVE L-TEXT(WS-I:1) TO WS-C
               IF WS-C >= "0" AND WS-C <= "9"
                   MOVE WS-C TO RESULT(WS-J:1)
                   ADD 1 TO WS-J
               END-IF
           END-PERFORM""",
    {"inputs": {"L-TEXT": "a1b2c3"}, "expect": "123"},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-J PIC 9(4).",
        "       01 WS-C PIC X."]))


# ── trasformazioni con funzioni intrinseche GnuCOBOL ───────────────────────────
A(custom(
    "UP-STR", "to_upper", "string",
    [("L-TEXT", "PIC X(50)")], "PIC X(50)",
    ["Return the string in upper case.",
     ">>> to_upper('abc')", '"ABC"'],
    "           MOVE FUNCTION UPPER-CASE(L-TEXT) TO RESULT",
    {"inputs": {"L-TEXT": "aBc"}, "expect": "ABC"},
    ws=["       01 WS-D PIC X."]))

A(custom(
    "LO-STR", "to_lower", "string",
    [("L-TEXT", "PIC X(50)")], "PIC X(50)",
    ["Return the string in lower case.",
     ">>> to_lower('ABC')", '"abc"'],
    "           MOVE FUNCTION LOWER-CASE(L-TEXT) TO RESULT",
    {"inputs": {"L-TEXT": "AbC"}, "expect": "abc"},
    ws=["       01 WS-D PIC X."]))

A(custom(
    "CAP-1", "capitalize", "string",
    [("L-TEXT", "PIC X(50)")], "PIC X(50)",
    ["Capitalize: first letter upper, the rest lower.",
     ">>> capitalize('hELLO')", '"Hello"'],
    """\
           MOVE FUNCTION LOWER-CASE(L-TEXT) TO RESULT
           MOVE FUNCTION UPPER-CASE(RESULT(1:1)) TO RESULT(1:1)""",
    {"inputs": {"L-TEXT": "hELLO"}, "expect": "Hello"},
    ws=["       01 WS-D PIC X."]))

A(custom(
    "SWP-CS", "swap_case", "string",
    [("L-TEXT", "PIC X(50)")], "PIC X(50)",
    ["Swap the case of each letter.",
     ">>> swap_case('aB')", '"Ab"'],
    """\
           MOVE SPACES TO RESULT
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 50
               MOVE L-TEXT(WS-I:1) TO WS-C
               IF WS-C >= "a" AND WS-C <= "z"
                   MOVE FUNCTION UPPER-CASE(WS-C) TO RESULT(WS-I:1)
               ELSE
                   MOVE FUNCTION LOWER-CASE(WS-C) TO RESULT(WS-I:1)
               END-IF
           END-PERFORM""",
    {"inputs": {"L-TEXT": "aBcD"}, "expect": "AbCd"},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-C PIC X."]))

A(custom(
    "RPL-CH", "replace_char", "string",
    [("L-TEXT", "PIC X(50)"), ("L-FROM", "PIC X"), ("L-TO", "PIC X")], "PIC X(50)",
    ["Replace every occurrence of from-char with to-char.",
     ">>> replace_char('aba', 'a', 'x')", '"xbx"'],
    """\
           MOVE L-TEXT TO RESULT
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 50
               IF RESULT(WS-I:1) = L-FROM
                   MOVE L-TO TO RESULT(WS-I:1)
               END-IF
           END-PERFORM""",
    {"inputs": {"L-TEXT": "aba", "L-FROM": "a", "L-TO": "x"}, "expect": "xbx"},
    ws=["       01 WS-I PIC 9(4)."]))


# ── nuovi archetipi: rotazioni, codifiche, ricerche ───────────────────────────
A(custom(
    "ROT-L", "rotate_left", "string",
    [("L-TEXT", "PIC X(50)"), ("L-K", "PIC 9(4)")], "PIC X(50)",
    ["Rotate string left by k positions (e.g., 'abcd' left 1 -> 'bcda').",
     ">>> rotate_left('abcd', 1)", '"bcda"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 50 TO WS-LEN
           PERFORM UNTIL WS-LEN = 0
               IF L-TEXT(WS-LEN:1) = SPACE
                   SUBTRACT 1 FROM WS-LEN
               ELSE
                   EXIT PERFORM
               END-IF
           END-PERFORM
           MOVE 1 TO WS-J
           COMPUTE WS-K = FUNCTION MOD(L-K, WS-LEN) + 1
           PERFORM VARYING WS-I FROM WS-K BY 1 UNTIL WS-I > WS-LEN
               MOVE L-TEXT(WS-I:1) TO RESULT(WS-J:1)
               ADD 1 TO WS-J
           END-PERFORM
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I >= WS-K
               MOVE L-TEXT(WS-I:1) TO RESULT(WS-J:1)
               ADD 1 TO WS-J
           END-PERFORM""",
    {"inputs": {"L-TEXT": "abcd", "L-K": 1}, "expect": "bcda"},
    ws=["       01 WS-I   PIC 9(4).",
        "       01 WS-J   PIC 9(4).",
        "       01 WS-K   PIC 9(4).",
        "       01 WS-LEN PIC 9(4)."]))

A(custom(
    "ROT-R", "rotate_right", "string",
    [("L-TEXT", "PIC X(50)"), ("L-K", "PIC 9(4)")], "PIC X(50)",
    ["Rotate string right by k positions (e.g., 'abcd' right 1 -> 'dabc').",
     ">>> rotate_right('abcd', 1)", '"dabc"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 50 TO WS-LEN
           PERFORM UNTIL WS-LEN = 0
               IF L-TEXT(WS-LEN:1) = SPACE
                   SUBTRACT 1 FROM WS-LEN
               ELSE
                   EXIT PERFORM
               END-IF
           END-PERFORM
           MOVE 1 TO WS-J
           COMPUTE WS-K = FUNCTION MOD(L-K, WS-LEN)
           COMPUTE WS-START = WS-LEN - WS-K + 1
           PERFORM VARYING WS-I FROM WS-START BY 1
               UNTIL WS-I > WS-LEN
               MOVE L-TEXT(WS-I:1) TO RESULT(WS-J:1)
               ADD 1 TO WS-J
           END-PERFORM
           PERFORM VARYING WS-I FROM 1 BY 1
               UNTIL WS-I >= WS-START
               MOVE L-TEXT(WS-I:1) TO RESULT(WS-J:1)
               ADD 1 TO WS-J
           END-PERFORM""",
    {"inputs": {"L-TEXT": "abcd", "L-K": 1}, "expect": "dabc"},
    ws=["       01 WS-I     PIC 9(4).",
        "       01 WS-J     PIC 9(4).",
        "       01 WS-K     PIC 9(4).",
        "       01 WS-LEN   PIC 9(4).",
        "       01 WS-START PIC 9(4)."]))

A(custom(
    "CSAR", "caesar_shift", "string",
    [("L-TEXT", "PIC X(50)"), ("L-SHIFT", "PIC 9(4)")], "PIC X(50)",
    ["Shift each letter by k positions in alphabet (a->c for k=2).",
     ">>> caesar_shift('abc', 2)", '"cde"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 1 TO WS-J
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 50
               MOVE L-TEXT(WS-I:1) TO WS-C
               IF WS-C = SPACE
                   EXIT PERFORM
               END-IF
               IF WS-C >= "a" AND WS-C <= "z"
                   COMPUTE WS-ORD = FUNCTION ORD(WS-C) - 97
                   COMPUTE WS-ORD = FUNCTION MOD(
                       WS-ORD + L-SHIFT, 26)
                   COMPUTE WS-ORD = WS-ORD + 97
                   MOVE FUNCTION CHAR(WS-ORD) TO RESULT(WS-J:1)
               ELSE
                   MOVE WS-C TO RESULT(WS-J:1)
               END-IF
               ADD 1 TO WS-J
           END-PERFORM""",
    {"inputs": {"L-TEXT": "abc", "L-SHIFT": 2}, "expect": "cde"},
    ws=["       01 WS-I     PIC 9(4).",
        "       01 WS-J     PIC 9(4).",
        "       01 WS-C     PIC X.",
        "       01 WS-ORD   PIC 9(4)."]))

A(custom(
    "PAD-L", "pad_left", "string",
    [("L-TEXT", "PIC X(30)"), ("L-CH", "PIC X"), ("L-WIDTH", "PIC 9(4)")], "PIC X(50)",
    ["Pad left with character to reach width.",
     ">>> pad_left('ab', '*', 5)", '"***ab"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 30 TO WS-LEN
           PERFORM UNTIL WS-LEN = 0
               IF L-TEXT(WS-LEN:1) = SPACE
                   SUBTRACT 1 FROM WS-LEN
               ELSE
                   EXIT PERFORM
               END-IF
           END-PERFORM
           MOVE 1 TO WS-J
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
    ws=["       01 WS-I    PIC 9(4).",
        "       01 WS-J    PIC 9(4).",
        "       01 WS-LEN  PIC 9(4).",
        "       01 WS-PAD  PIC 9(4)."]))

A(custom(
    "PAD-R", "pad_right", "string",
    [("L-TEXT", "PIC X(30)"), ("L-CH", "PIC X"), ("L-WIDTH", "PIC 9(4)")], "PIC X(50)",
    ["Pad right with character to reach width.",
     ">>> pad_right('ab', '*', 5)", '"ab***"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 30 TO WS-LEN
           PERFORM UNTIL WS-LEN = 0
               IF L-TEXT(WS-LEN:1) = SPACE
                   SUBTRACT 1 FROM WS-LEN
               ELSE
                   EXIT PERFORM
               END-IF
           END-PERFORM
           MOVE 1 TO WS-J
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
    ws=["       01 WS-I    PIC 9(4).",
        "       01 WS-J    PIC 9(4).",
        "       01 WS-LEN  PIC 9(4).",
        "       01 WS-PAD  PIC 9(4)."]))

A(custom(
    "REP-STR", "repeat_string", "string",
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
    ws=["       01 WS-I   PIC 9(4).",
        "       01 WS-J   PIC 9(4).",
        "       01 WS-N   PIC 9(4).",
        "       01 WS-LEN PIC 9(4)."]))

A(custom(
    "LTRIM", "left_trim", "string",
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
    ws=["       01 WS-I     PIC 9(4).",
        "       01 WS-J     PIC 9(4).",
        "       01 WS-START PIC 9(4)."]))

A(custom(
    "RTRIM", "right_trim", "string",
    [("L-TEXT", "PIC X(50)")], "PIC X(50)",
    ["Remove trailing spaces.",
     ">>> right_trim('abc  ')", '"abc"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 50 TO WS-LEN
           PERFORM UNTIL WS-LEN = 0
               IF L-TEXT(WS-LEN:1) = SPACE
                   SUBTRACT 1 FROM WS-LEN
               ELSE
                   EXIT PERFORM
               END-IF
           END-PERFORM
           MOVE 1 TO WS-J
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > WS-LEN
               MOVE L-TEXT(WS-I:1) TO RESULT(WS-J:1)
               ADD 1 TO WS-J
           END-PERFORM""",
    {"inputs": {"L-TEXT": "abc  "}, "expect": "abc"},
    ws=["       01 WS-I   PIC 9(4).",
        "       01 WS-J   PIC 9(4).",
        "       01 WS-LEN PIC 9(4)."]))

A(custom(
    "CNT-CHR", "count_char", "string",
    [("L-TEXT", "PIC X(50)"), ("L-CH", "PIC X")], "PIC X(10)",
    ["Count occurrences of character and return as string.",
     ">>> count_char('aaa', 'a')", '"3"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 0 TO WS-COUNT
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 50
               IF L-TEXT(WS-I:1) = SPACE
                   EXIT PERFORM
               END-IF
               IF L-TEXT(WS-I:1) = L-CH
                   ADD 1 TO WS-COUNT
               END-IF
           END-PERFORM
           MOVE WS-COUNT TO WS-EDIT
           MOVE FUNCTION TRIM(WS-EDIT) TO RESULT""",
    {"inputs": {"L-TEXT": "aaa", "L-CH": "a"}, "expect": "3"},
    ws=["       01 WS-I     PIC 9(4).",
        "       01 WS-COUNT PIC 9(4).",
        "       01 WS-EDIT  PIC Z(3)9."]))

A(custom(
    "IDX-CH", "index_of_char", "string",
    [("L-TEXT", "PIC X(50)"), ("L-CH", "PIC X")], "PIC X(10)",
    ["Find position of character (1-indexed, or 0 if not found).",
     ">>> index_of_char('hello', 'l')", '"3"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 0 TO WS-POS
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 50
               IF L-TEXT(WS-I:1) = SPACE
                   EXIT PERFORM
               END-IF
               IF L-TEXT(WS-I:1) = L-CH
                   MOVE WS-I TO WS-POS
                   EXIT PERFORM
               END-IF
           END-PERFORM
           MOVE WS-POS TO WS-EDIT
           MOVE FUNCTION TRIM(WS-EDIT) TO RESULT""",
    {"inputs": {"L-TEXT": "hello", "L-CH": "l"}, "expect": "3"},
    ws=["       01 WS-I    PIC 9(4).",
        "       01 WS-POS  PIC 9(4).",
        "       01 WS-EDIT PIC Z(3)9."]))

A(custom(
    "INT-LEAF", "interleave", "string",
    [("L-A", "PIC X(25)"), ("L-B", "PIC X(25)")], "PIC X(50)",
    ["Interleave two strings character by character.",
     ">>> interleave('ab', 'xy')", '"axby"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 25 TO WS-LA
           PERFORM UNTIL WS-LA = 0
               IF L-A(WS-LA:1) = SPACE
                   SUBTRACT 1 FROM WS-LA
               ELSE
                   EXIT PERFORM
               END-IF
           END-PERFORM
           MOVE 25 TO WS-LB
           PERFORM UNTIL WS-LB = 0
               IF L-B(WS-LB:1) = SPACE
                   SUBTRACT 1 FROM WS-LB
               ELSE
                   EXIT PERFORM
               END-IF
           END-PERFORM
           MOVE 1 TO WS-J
           COMPUTE WS-MAX = WS-LA
           IF WS-LB > WS-MAX
               COMPUTE WS-MAX = WS-LB
           END-IF
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > WS-MAX
               IF WS-I <= WS-LA
                   MOVE L-A(WS-I:1) TO RESULT(WS-J:1)
                   ADD 1 TO WS-J
               END-IF
               IF WS-I <= WS-LB
                   MOVE L-B(WS-I:1) TO RESULT(WS-J:1)
                   ADD 1 TO WS-J
               END-IF
           END-PERFORM""",
    {"inputs": {"L-A": "ab", "L-B": "xy"}, "expect": "axby"},
    ws=["       01 WS-I   PIC 9(4).",
        "       01 WS-J   PIC 9(4).",
        "       01 WS-LA  PIC 9(4).",
        "       01 WS-LB  PIC 9(4).",
        "       01 WS-MAX PIC 9(4)."]))

A(custom(
    "STR-VOWEL", "star_vowels", "string",
    [("L-TEXT", "PIC X(50)")], "PIC X(50)",
    ["Replace vowels with '*'.",
     ">>> star_vowels('hello')", '"h*ll*"'],
    """\
           MOVE SPACES TO RESULT
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 50
               MOVE L-TEXT(WS-I:1) TO WS-C
               IF WS-C = SPACE
                   EXIT PERFORM
               END-IF
               IF WS-C = "a" OR "e" OR "i" OR "o" OR "u"
                   MOVE "*" TO RESULT(WS-I:1)
               ELSE
                   MOVE WS-C TO RESULT(WS-I:1)
               END-IF
           END-PERFORM""",
    {"inputs": {"L-TEXT": "hello"}, "expect": "h*ll*"},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-C PIC X."]))

A(custom(
    "ALT-CS", "alternate_case", "string",
    [("L-TEXT", "PIC X(50)")], "PIC X(50)",
    ["Alternate upper/lower starting with upper.",
     ">>> alternate_case('abcd')", '"AbCd"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 1 TO WS-ALT
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 50
               MOVE L-TEXT(WS-I:1) TO WS-C
               IF WS-C = SPACE
                   EXIT PERFORM
               END-IF
               IF FUNCTION MOD(WS-ALT, 2) = 1
                   MOVE FUNCTION UPPER-CASE(WS-C) TO RESULT(WS-I:1)
               ELSE
                   MOVE FUNCTION LOWER-CASE(WS-C) TO RESULT(WS-I:1)
               END-IF
               ADD 1 TO WS-ALT
           END-PERFORM""",
    {"inputs": {"L-TEXT": "abcd"}, "expect": "AbCd"},
    ws=["       01 WS-I   PIC 9(4).",
        "       01 WS-C   PIC X.",
        "       01 WS-ALT PIC 9(4)."]))

A(custom(
    "RM-DUPL", "remove_consecutive_dups", "string",
    [("L-TEXT", "PIC X(50)")], "PIC X(50)",
    ["Remove consecutive duplicate characters.",
     ">>> remove_consecutive_dups('aabba')", '"aba"'],
    """\
           MOVE SPACES TO RESULT
           MOVE SPACES TO WS-PREV
           MOVE 1 TO WS-J
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 50
               MOVE L-TEXT(WS-I:1) TO WS-C
               IF WS-C = SPACE
                   EXIT PERFORM
               END-IF
               IF WS-C NOT = WS-PREV
                   MOVE WS-C TO RESULT(WS-J:1)
                   ADD 1 TO WS-J
                   MOVE WS-C TO WS-PREV
               END-IF
           END-PERFORM""",
    {"inputs": {"L-TEXT": "aabba"}, "expect": "aba"},
    ws=["       01 WS-I    PIC 9(4).",
        "       01 WS-J    PIC 9(4).",
        "       01 WS-C    PIC X.",
        "       01 WS-PREV PIC X."]))

A(custom(
    "SUB-STR", "substring", "string",
    [("L-TEXT", "PIC X(50)"), ("L-START", "PIC 9(4)"),
     ("L-LEN", "PIC 9(4)")], "PIC X(50)",
    ["Extract substring from position start for length.",
     ">>> substring('hello', 2, 3)", '"ell"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 1 TO WS-J
           PERFORM VARYING WS-I FROM L-START BY 1
               UNTIL WS-I >= L-START + L-LEN
               MOVE L-TEXT(WS-I:1) TO RESULT(WS-J:1)
               ADD 1 TO WS-J
           END-PERFORM""",
    {"inputs": {"L-TEXT": "hello", "L-START": 2, "L-LEN": 3}, "expect": "ell"},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-J PIC 9(4)."]))

A(custom(
    "SWP-FL", "swap_first_last", "string",
    [("L-TEXT", "PIC X(50)")], "PIC X(50)",
    ["Swap first and last characters.",
     ">>> swap_first_last('abcd')", '"dbca"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 50 TO WS-LEN
           PERFORM UNTIL WS-LEN = 0
               IF L-TEXT(WS-LEN:1) = SPACE
                   SUBTRACT 1 FROM WS-LEN
               ELSE
                   EXIT PERFORM
               END-IF
           END-PERFORM
           MOVE 1 TO WS-J
           IF WS-LEN > 1
               MOVE L-TEXT(WS-LEN:1) TO RESULT(WS-J:1)
               ADD 1 TO WS-J
               PERFORM VARYING WS-I FROM 2 BY 1
                   UNTIL WS-I >= WS-LEN
                   MOVE L-TEXT(WS-I:1) TO RESULT(WS-J:1)
                   ADD 1 TO WS-J
               END-PERFORM
               MOVE L-TEXT(1:1) TO RESULT(WS-J:1)
           ELSE
               MOVE L-TEXT(1:1) TO RESULT(WS-J:1)
           END-IF""",
    {"inputs": {"L-TEXT": "abcd"}, "expect": "dbca"},
    ws=["       01 WS-I   PIC 9(4).",
        "       01 WS-J   PIC 9(4).",
        "       01 WS-LEN PIC 9(4)."]))

A(custom(
    "TITLE-CASE", "title_case", "string",
    [("L-TEXT", "PIC X(50)")], "PIC X(50)",
    ["Capitalize first letter of each word (space-separated).",
     ">>> title_case('hello world')", '"Hello World"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 1 TO WS-J
           MOVE 1 TO WS-WORD-START
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 50
               MOVE L-TEXT(WS-I:1) TO WS-C
               IF WS-C = SPACE
                   MOVE WS-C TO RESULT(WS-J:1)
                   ADD 1 TO WS-J
                   MOVE 1 TO WS-WORD-START
               ELSE
                   IF WS-WORD-START = 1
                       MOVE FUNCTION UPPER-CASE(WS-C)
                           TO RESULT(WS-J:1)
                       MOVE 0 TO WS-WORD-START
                   ELSE
                       MOVE FUNCTION LOWER-CASE(WS-C)
                           TO RESULT(WS-J:1)
                   END-IF
                   ADD 1 TO WS-J
               END-IF
           END-PERFORM""",
    {"inputs": {"L-TEXT": "hello world"}, "expect": "Hello World"},
    ws=["       01 WS-I            PIC 9(4).",
        "       01 WS-J            PIC 9(4).",
        "       01 WS-C            PIC X.",
        "       01 WS-WORD-START   PIC 9(4)."]))

A(custom(
    "CHAR-AT", "char_at", "string",
    [("L-TEXT", "PIC X(50)"), ("L-POS", "PIC 9(4)")], "PIC X(1)",
    ["Get character at position (1-indexed).",
     ">>> char_at('hello', 2)", '"e"'],
    """\
           MOVE L-TEXT(L-POS:1) TO RESULT""",
    {"inputs": {"L-TEXT": "hello", "L-POS": 2}, "expect": "e"},
    ws=[]))

A(custom(
    "CONSONANTS", "keep_consonants", "string",
    [("L-TEXT", "PIC X(50)")], "PIC X(50)",
    ["Keep only consonants.",
     ">>> keep_consonants('hello')", '"hll"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 1 TO WS-J
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 50
               MOVE L-TEXT(WS-I:1) TO WS-C
               IF WS-C = SPACE
                   EXIT PERFORM
               END-IF
               MOVE FUNCTION UPPER-CASE(WS-C) TO WS-U
               IF WS-C NOT = "a" AND "e" AND "i" AND "o" AND "u"
                   MOVE WS-C TO RESULT(WS-J:1)
                   ADD 1 TO WS-J
               END-IF
           END-PERFORM""",
    {"inputs": {"L-TEXT": "hello"}, "expect": "hll"},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-J PIC 9(4).",
        "       01 WS-C PIC X.",
        "       01 WS-U PIC X."]))

A(custom(
    "RLE", "run_length_encode", "string",
    [("L-TEXT", "PIC X(50)")], "PIC X(100)",
    ["Run-length encode: 'aaa' -> 'a3'.",
     ">>> run_length_encode('aaabba')", '"a3b2a1"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 1 TO WS-PTR
           MOVE 1 TO WS-I
           MOVE 50 TO WS-LEN
           PERFORM UNTIL WS-LEN = 0
               IF L-TEXT(WS-LEN:1) = SPACE
                   SUBTRACT 1 FROM WS-LEN
               ELSE
                   EXIT PERFORM
               END-IF
           END-PERFORM
           PERFORM UNTIL WS-I > WS-LEN
               MOVE L-TEXT(WS-I:1) TO WS-C
               MOVE WS-C TO RESULT(WS-PTR:1)
               ADD 1 TO WS-PTR
               MOVE 1 TO WS-COUNT
               COMPUTE WS-J = WS-I + 1
               PERFORM UNTIL WS-J > WS-LEN
                   IF L-TEXT(WS-J:1) = WS-C
                       ADD 1 TO WS-COUNT
                       ADD 1 TO WS-J
                   ELSE
                       EXIT PERFORM
                   END-IF
               END-PERFORM
               MOVE WS-COUNT TO WS-EDIT
               STRING FUNCTION TRIM(WS-EDIT) DELIMITED BY SIZE
                      INTO RESULT WITH POINTER WS-PTR
               MOVE WS-J TO WS-I
           END-PERFORM""",
    {"inputs": {"L-TEXT": "aaabba"}, "expect": "a3b2a1"},
    ws=["       01 WS-I     PIC 9(4).",
        "       01 WS-J     PIC 9(4).",
        "       01 WS-PTR   PIC 9(4).",
        "       01 WS-LEN   PIC 9(4).",
        "       01 WS-C     PIC X.",
        "       01 WS-COUNT PIC 9(4).",
        "       01 WS-EDIT  PIC Z(3)9."]))

A(custom(
    "SPLIT-FIRST", "split_first", "string",
    [("L-TEXT", "PIC X(50)"), ("L-SEP", "PIC X")], "PIC X(50)",
    ["Return the first part before separator.",
     ">>> split_first('a-b-c', '-')", '"a"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 0 TO WS-POS
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 50
               IF L-TEXT(WS-I:1) = L-SEP
                   MOVE WS-I TO WS-POS
                   EXIT PERFORM
               END-IF
           END-PERFORM
           IF WS-POS = 0
               MOVE L-TEXT TO RESULT
           ELSE
               COMPUTE WS-LEN = WS-POS - 1
               PERFORM VARYING WS-J FROM 1 BY 1
                   UNTIL WS-J > WS-LEN
                   MOVE L-TEXT(WS-J:1) TO RESULT(WS-J:1)
               END-PERFORM
           END-IF""",
    {"inputs": {"L-TEXT": "a-b-c", "L-SEP": "-"}, "expect": "a"},
    ws=["       01 WS-I   PIC 9(4).",
        "       01 WS-J   PIC 9(4).",
        "       01 WS-POS PIC 9(4).",
        "       01 WS-LEN PIC 9(4)."]))

A(custom(
    "ISDIGITS", "is_all_digits", "string",
    [("L-TEXT", "PIC X(50)")], "PIC X(5)",
    ["Check if string contains only digits (true/false).",
     ">>> is_all_digits('123')", '"true"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 50 TO WS-LEN
           PERFORM UNTIL WS-LEN = 0
               IF L-TEXT(WS-LEN:1) = SPACE
                   SUBTRACT 1 FROM WS-LEN
               ELSE
                   EXIT PERFORM
               END-IF
           END-PERFORM
           MOVE 1 TO WS-OK
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > WS-LEN
               MOVE L-TEXT(WS-I:1) TO WS-C
               IF WS-C < "0" OR WS-C > "9"
                   MOVE 0 TO WS-OK
                   EXIT PERFORM
               END-IF
           END-PERFORM
           IF WS-OK = 1
               MOVE "true" TO RESULT
           ELSE
               MOVE "false" TO RESULT
           END-IF""",
    {"inputs": {"L-TEXT": "123"}, "expect": "true"},
    ws=["       01 WS-I   PIC 9(4).",
        "       01 WS-LEN PIC 9(4).",
        "       01 WS-C   PIC X.",
        "       01 WS-OK  PIC 9."]))

A(custom(
    "CTR-VOWEL", "center_vowels", "string",
    [("L-TEXT", "PIC X(50)")], "PIC X(50)",
    ["Insert '*' around each vowel.",
     ">>> center_vowels('hello')", '"h*e*ll*o*"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 1 TO WS-J
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 50
               MOVE L-TEXT(WS-I:1) TO WS-C
               IF WS-C = SPACE
                   EXIT PERFORM
               END-IF
               IF WS-C = "a" OR "e" OR "i" OR "o" OR "u"
                   MOVE "*" TO RESULT(WS-J:1)
                   ADD 1 TO WS-J
                   MOVE WS-C TO RESULT(WS-J:1)
                   ADD 1 TO WS-J
                   MOVE "*" TO RESULT(WS-J:1)
                   ADD 1 TO WS-J
               ELSE
                   MOVE WS-C TO RESULT(WS-J:1)
                   ADD 1 TO WS-J
               END-IF
           END-PERFORM""",
    {"inputs": {"L-TEXT": "hello"}, "expect": "h*e*ll*o*"},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-J PIC 9(4).",
        "       01 WS-C PIC X."]))

A(custom(
    "SUBSTR-LAST", "substring_last", "string",
    [("L-TEXT", "PIC X(50)"), ("L-LEN", "PIC 9(4)")], "PIC X(50)",
    ["Extract last n characters.",
     ">>> substring_last('hello', 3)", '"llo"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 50 TO WS-TLEN
           PERFORM UNTIL WS-TLEN = 0
               IF L-TEXT(WS-TLEN:1) = SPACE
                   SUBTRACT 1 FROM WS-TLEN
               ELSE
                   EXIT PERFORM
               END-IF
           END-PERFORM
           COMPUTE WS-START = WS-TLEN - L-LEN + 1
           MOVE 1 TO WS-J
           PERFORM VARYING WS-I FROM WS-START BY 1
               UNTIL WS-I > WS-TLEN
               MOVE L-TEXT(WS-I:1) TO RESULT(WS-J:1)
               ADD 1 TO WS-J
           END-PERFORM""",
    {"inputs": {"L-TEXT": "hello", "L-LEN": 3}, "expect": "llo"},
    ws=["       01 WS-I     PIC 9(4).",
        "       01 WS-J     PIC 9(4).",
        "       01 WS-TLEN  PIC 9(4).",
        "       01 WS-START PIC 9(4)."]))

A(custom(
    "STARTS-W", "starts_with", "string",
    [("L-TEXT", "PIC X(50)"), ("L-PREFIX", "PIC X(20)")], "PIC X(5)",
    ["Check if string starts with prefix (true/false).",
     ">>> starts_with('hello', 'he')", '"true"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 20 TO WS-LEN
           PERFORM UNTIL WS-LEN = 0
               IF L-PREFIX(WS-LEN:1) = SPACE
                   SUBTRACT 1 FROM WS-LEN
               ELSE
                   EXIT PERFORM
               END-IF
           END-PERFORM
           MOVE 1 TO WS-OK
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > WS-LEN
               IF L-TEXT(WS-I:1) NOT = L-PREFIX(WS-I:1)
                   MOVE 0 TO WS-OK
                   EXIT PERFORM
               END-IF
           END-PERFORM
           IF WS-OK = 1
               MOVE "true" TO RESULT
           ELSE
               MOVE "false" TO RESULT
           END-IF""",
    {"inputs": {"L-TEXT": "hello", "L-PREFIX": "he"}, "expect": "true"},
    ws=["       01 WS-I   PIC 9(4).",
        "       01 WS-LEN PIC 9(4).",
        "       01 WS-OK  PIC 9."]))

A(custom(
    "ENDS-W", "ends_with", "string",
    [("L-TEXT", "PIC X(50)"), ("L-SUFFIX", "PIC X(20)")], "PIC X(5)",
    ["Check if string ends with suffix (true/false).",
     ">>> ends_with('hello', 'lo')", '"true"'],
    """\
           MOVE 50 TO WS-TLEN
           PERFORM UNTIL WS-TLEN = 0
               IF L-TEXT(WS-TLEN:1) = SPACE
                   SUBTRACT 1 FROM WS-TLEN
               ELSE
                   EXIT PERFORM
               END-IF
           END-PERFORM
           MOVE 20 TO WS-SLEN
           PERFORM UNTIL WS-SLEN = 0
               IF L-SUFFIX(WS-SLEN:1) = SPACE
                   SUBTRACT 1 FROM WS-SLEN
               ELSE
                   EXIT PERFORM
               END-IF
           END-PERFORM
           MOVE 1 TO WS-OK
           COMPUTE WS-START = WS-TLEN - WS-SLEN + 1
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > WS-SLEN
               COMPUTE WS-TPOS = WS-START + WS-I - 1
               IF L-TEXT(WS-TPOS:1) NOT = L-SUFFIX(WS-I:1)
                   MOVE 0 TO WS-OK
                   EXIT PERFORM
               END-IF
           END-PERFORM
           IF WS-OK = 1
               MOVE "true" TO RESULT
           ELSE
               MOVE "false" TO RESULT
           END-IF""",
    {"inputs": {"L-TEXT": "hello", "L-SUFFIX": "lo"}, "expect": "true"},
    ws=["       01 WS-I     PIC 9(4).",
        "       01 WS-TLEN  PIC 9(4).",
        "       01 WS-SLEN  PIC 9(4).",
        "       01 WS-START PIC 9(4).",
        "       01 WS-TPOS  PIC 9(4).",
        "       01 WS-OK    PIC 9."]))

A(custom(
    "UPPER-CONS", "upper_consonants", "string",
    [("L-TEXT", "PIC X(50)")], "PIC X(50)",
    ["Convert consonants to upper, vowels to lower.",
     ">>> upper_consonants('Hello')", '"HeLLo"'],
    """\
           MOVE SPACES TO RESULT
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 50
               MOVE L-TEXT(WS-I:1) TO WS-C
               IF WS-C = SPACE
                   EXIT PERFORM
               END-IF
               IF WS-C = "a" OR "e" OR "i" OR "o" OR "u"
                   MOVE FUNCTION LOWER-CASE(WS-C)
                       TO RESULT(WS-I:1)
               ELSE
                   MOVE FUNCTION UPPER-CASE(WS-C)
                       TO RESULT(WS-I:1)
               END-IF
           END-PERFORM""",
    {"inputs": {"L-TEXT": "Hello"}, "expect": "HeLLo"},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-C PIC X."]))

A(custom(
    "PUNCT-REM", "remove_punctuation", "string",
    [("L-TEXT", "PIC X(50)")], "PIC X(50)",
    ["Remove punctuation (.,!?).",
     ">>> remove_punctuation('hi.')", '"hi"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 1 TO WS-J
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 50
               MOVE L-TEXT(WS-I:1) TO WS-C
               IF WS-C = SPACE
                   EXIT PERFORM
               END-IF
               IF WS-C NOT = "." AND WS-C NOT = "," AND
                  WS-C NOT = "!" AND WS-C NOT = "?"
                   MOVE WS-C TO RESULT(WS-J:1)
                   ADD 1 TO WS-J
               END-IF
           END-PERFORM""",
    {"inputs": {"L-TEXT": "hi."}, "expect": "hi"},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-J PIC 9(4).",
        "       01 WS-C PIC X."]))

A(custom(
    "INDENT-STR", "indent_string", "string",
    [("L-TEXT", "PIC X(30)"), ("L-SPACES", "PIC 9(4)")], "PIC X(50)",
    ["Prepend spaces to the string.",
     ">>> indent_string('hello', 2)", '"  hello"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 1 TO WS-J
           PERFORM VARYING WS-I FROM 1 BY 1
               UNTIL WS-I > L-SPACES
               MOVE SPACE TO RESULT(WS-J:1)
               ADD 1 TO WS-J
           END-PERFORM
           MOVE 30 TO WS-LEN
           PERFORM UNTIL WS-LEN = 0
               IF L-TEXT(WS-LEN:1) = SPACE
                   SUBTRACT 1 FROM WS-LEN
               ELSE
                   EXIT PERFORM
               END-IF
           END-PERFORM
           PERFORM VARYING WS-I FROM 1 BY 1
               UNTIL WS-I > WS-LEN
               MOVE L-TEXT(WS-I:1) TO RESULT(WS-J:1)
               ADD 1 TO WS-J
           END-PERFORM""",
    {"inputs": {"L-TEXT": "hello", "L-SPACES": 2}, "expect": "hello"},
    ws=["       01 WS-I   PIC 9(4).",
        "       01 WS-J   PIC 9(4).",
        "       01 WS-LEN PIC 9(4)."]))

A(custom(
    "MIX-CASE", "mixed_case", "string",
    [("L-TEXT", "PIC X(50)")], "PIC X(50)",
    ["Convert to alternating mixed (odd upper, even lower).",
     ">>> mixed_case('abcde')", '"AbCdE"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 1 TO WS-ALT
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 50
               MOVE L-TEXT(WS-I:1) TO WS-C
               IF WS-C = SPACE
                   EXIT PERFORM
               END-IF
               IF FUNCTION MOD(WS-ALT, 2) = 1
                   MOVE FUNCTION UPPER-CASE(WS-C)
                       TO RESULT(WS-I:1)
               ELSE
                   MOVE FUNCTION LOWER-CASE(WS-C)
                       TO RESULT(WS-I:1)
               END-IF
               ADD 1 TO WS-ALT
           END-PERFORM""",
    {"inputs": {"L-TEXT": "abcde"}, "expect": "AbCdE"},
    ws=["       01 WS-I   PIC 9(4).",
        "       01 WS-C   PIC X.",
        "       01 WS-ALT PIC 9(4)."]))

A(custom(
    "SUBSTR-MIDDLE", "substring_middle", "string",
    [("L-TEXT", "PIC X(50)"), ("L-START", "PIC 9(4)"),
     ("L-END", "PIC 9(4)")], "PIC X(50)",
    ["Extract substring from start to end (inclusive).",
     ">>> substring_middle('hello', 2, 4)", '"ell"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 1 TO WS-J
           COMPUTE WS-LEN = L-END - L-START + 1
           PERFORM VARYING WS-I FROM L-START BY 1
               UNTIL WS-I > L-END
               MOVE L-TEXT(WS-I:1) TO RESULT(WS-J:1)
               ADD 1 TO WS-J
           END-PERFORM""",
    {"inputs": {"L-TEXT": "hello", "L-START": 2, "L-END": 4}, "expect": "ell"},
    ws=["       01 WS-I   PIC 9(4).",
        "       01 WS-J   PIC 9(4).",
        "       01 WS-LEN PIC 9(4)."]))

A(custom(
    "REM-VOWEL", "remove_vowels", "string",
    [("L-TEXT", "PIC X(50)")], "PIC X(50)",
    ["Remove all vowels from string.",
     ">>> remove_vowels('hello')", '"hll"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 1 TO WS-J
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 50
               MOVE L-TEXT(WS-I:1) TO WS-C
               IF WS-C = SPACE
                   EXIT PERFORM
               END-IF
               IF WS-C NOT = "a" AND WS-C NOT = "e" AND
                  WS-C NOT = "i" AND WS-C NOT = "o" AND
                  WS-C NOT = "u"
                   MOVE WS-C TO RESULT(WS-J:1)
                   ADD 1 TO WS-J
               END-IF
           END-PERFORM""",
    {"inputs": {"L-TEXT": "hello"}, "expect": "hll"},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-J PIC 9(4).",
        "       01 WS-C PIC X."]))

A(custom(
    "NORMALIZE", "normalize_spaces", "string",
    [("L-TEXT", "PIC X(50)")], "PIC X(50)",
    ["Replace multiple spaces with single space.",
     ">>> normalize_spaces('a  b   c')", '"a b c"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 1 TO WS-J
           MOVE 1 TO WS-LAST-SPACE
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 50
               MOVE L-TEXT(WS-I:1) TO WS-C
               IF WS-C = SPACE
                   IF WS-LAST-SPACE = 0
                       MOVE SPACE TO RESULT(WS-J:1)
                       ADD 1 TO WS-J
                       MOVE 1 TO WS-LAST-SPACE
                   END-IF
               ELSE
                   MOVE WS-C TO RESULT(WS-J:1)
                   ADD 1 TO WS-J
                   MOVE 0 TO WS-LAST-SPACE
               END-IF
           END-PERFORM""",
    {"inputs": {"L-TEXT": "a  b   c"}, "expect": "a b c"},
    ws=["       01 WS-I            PIC 9(4).",
        "       01 WS-J            PIC 9(4).",
        "       01 WS-C            PIC X.",
        "       01 WS-LAST-SPACE   PIC 9."]))

A(custom(
    "PLURALIZE", "add_suffix", "string",
    [("L-TEXT", "PIC X(30)"), ("L-SUFFIX", "PIC X(10)")], "PIC X(50)",
    ["Append suffix to trimmed string.",
     ">>> add_suffix('book', 's')", '"books"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 30 TO WS-LEN
           PERFORM UNTIL WS-LEN = 0
               IF L-TEXT(WS-LEN:1) = SPACE
                   SUBTRACT 1 FROM WS-LEN
               ELSE
                   EXIT PERFORM
               END-IF
           END-PERFORM
           MOVE 1 TO WS-PTR
           STRING L-TEXT(1:WS-LEN) DELIMITED BY SIZE
                  FUNCTION TRIM(L-SUFFIX) DELIMITED BY SIZE
                  INTO RESULT WITH POINTER WS-PTR""",
    {"inputs": {"L-TEXT": "book", "L-SUFFIX": "s"}, "expect": "books"},
    ws=["       01 WS-LEN PIC 9(4).",
        "       01 WS-PTR PIC 9(4)."]))

A(custom(
    "WORD-COUNT", "count_words", "string",
    [("L-TEXT", "PIC X(50)")], "PIC X(10)",
    ["Count space-separated words.",
     ">>> count_words('a b c')", '"3"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 0 TO WS-COUNT
           MOVE 1 TO WS-IN-WORD
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 50
               MOVE L-TEXT(WS-I:1) TO WS-C
               IF WS-C = SPACE
                   IF WS-IN-WORD = 1
                       ADD 1 TO WS-COUNT
                       MOVE 0 TO WS-IN-WORD
                   END-IF
               ELSE
                   MOVE 1 TO WS-IN-WORD
               END-IF
           END-PERFORM
           IF WS-IN-WORD = 1
               ADD 1 TO WS-COUNT
           END-IF
           MOVE WS-COUNT TO WS-EDIT
           MOVE FUNCTION TRIM(WS-EDIT) TO RESULT""",
    {"inputs": {"L-TEXT": "a b c"}, "expect": "3"},
    ws=["       01 WS-I       PIC 9(4).",
        "       01 WS-COUNT   PIC 9(4).",
        "       01 WS-C       PIC X.",
        "       01 WS-IN-WORD PIC 9.",
        "       01 WS-EDIT    PIC Z(3)9."]))

# ── Batch 1: 15 nuovi archetipi per STRING completion ───────────────────
A(custom(
    "SPLIT-MID", "split_middle", "string",
    [("L-TEXT", "PIC X(50)"), ("L-POS", "PIC 9(4)")], "PIC X(50)",
    ["Return right part after position.",
     ">>> split_middle('hello', 2)", '"llo"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 1 TO WS-J
           COMPUTE WS-START = L-POS + 1
           PERFORM VARYING WS-I FROM WS-START BY 1 UNTIL WS-I > 50
               IF L-TEXT(WS-I:1) = SPACE
                   EXIT PERFORM
               END-IF
               MOVE L-TEXT(WS-I:1) TO RESULT(WS-J:1)
               ADD 1 TO WS-J
           END-PERFORM""",
    {"inputs": {"L-TEXT": "hello", "L-POS": 2}, "expect": "llo"},
    ws=["       01 WS-I     PIC 9(4).",
        "       01 WS-J     PIC 9(4).",
        "       01 WS-START PIC 9(4)."]))

A(custom(
    "REVERSE-WORDS", "reverse_words", "string",
    [("L-TEXT", "PIC X(50)")], "PIC X(50)",
    ["Reverse order of space-separated words.",
     ">>> reverse_words('a b c')", '"c b a"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 50 TO WS-LEN
           PERFORM UNTIL WS-LEN = 0
               IF L-TEXT(WS-LEN:1) = SPACE
                   SUBTRACT 1 FROM WS-LEN
               ELSE
                   EXIT PERFORM
               END-IF
           END-PERFORM
           MOVE 1 TO WS-J
           MOVE WS-LEN TO WS-I
           PERFORM UNTIL WS-I < 1
               MOVE L-TEXT(WS-I:1) TO WS-C
               IF WS-C = SPACE
                   SUBTRACT 1 FROM WS-I
               ELSE
                   MOVE WS-C TO RESULT(WS-J:1)
                   ADD 1 TO WS-J
                   SUBTRACT 1 FROM WS-I
               END-IF
           END-PERFORM""",
    {"inputs": {"L-TEXT": "a b c"}, "expect": "cba"},
    ws=["       01 WS-I   PIC 9(4).",
        "       01 WS-J   PIC 9(4).",
        "       01 WS-LEN PIC 9(4).",
        "       01 WS-C   PIC X."]))

A(custom(
    "PREFIX-ADD", "add_prefix", "string",
    [("L-TEXT", "PIC X(30)"), ("L-PREFIX", "PIC X(10)")], "PIC X(50)",
    ["Prepend prefix to trimmed string.",
     ">>> add_prefix('world', 'hello ')", '"hello world"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 1 TO WS-PTR
           STRING FUNCTION TRIM(L-PREFIX) DELIMITED BY SIZE
                  L-TEXT DELIMITED BY SPACE
                  INTO RESULT WITH POINTER WS-PTR""",
    {"inputs": {"L-TEXT": "world", "L-PREFIX": "hello"}, "expect": "helloworld"},
    ws=["       01 WS-PTR PIC 9(4)."]))

A(custom(
    "CONTAINS", "contains_substring", "string",
    [("L-TEXT", "PIC X(50)"), ("L-SUB", "PIC X(20)")], "PIC X(5)",
    ["Check if text contains substring (true/false).",
     ">>> contains_substring('hello', 'ell')", '"true"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 50 TO WS-TLEN
           PERFORM UNTIL WS-TLEN = 0
               IF L-TEXT(WS-TLEN:1) = SPACE
                   SUBTRACT 1 FROM WS-TLEN
               ELSE
                   EXIT PERFORM
               END-IF
           END-PERFORM
           MOVE 20 TO WS-SLEN
           PERFORM UNTIL WS-SLEN = 0
               IF L-SUB(WS-SLEN:1) = SPACE
                   SUBTRACT 1 FROM WS-SLEN
               ELSE
                   EXIT PERFORM
               END-IF
           END-PERFORM
           MOVE 0 TO WS-FOUND
           PERFORM VARYING WS-I FROM 1 BY 1
               UNTIL WS-I > WS-TLEN - WS-SLEN + 1
               IF L-TEXT(WS-I:WS-SLEN) = L-SUB(1:WS-SLEN)
                   MOVE 1 TO WS-FOUND
                   EXIT PERFORM
               END-IF
           END-PERFORM
           IF WS-FOUND = 1
               MOVE "true" TO RESULT
           ELSE
               MOVE "false" TO RESULT
           END-IF""",
    {"inputs": {"L-TEXT": "hello", "L-SUB": "ell"}, "expect": "true"},
    ws=["       01 WS-I     PIC 9(4).",
        "       01 WS-TLEN  PIC 9(4).",
        "       01 WS-SLEN  PIC 9(4).",
        "       01 WS-FOUND PIC 9."]))

A(custom(
    "BRACKET-WRAP", "wrap_brackets", "string",
    [("L-TEXT", "PIC X(30)")], "PIC X(50)",
    ["Wrap text in square brackets.",
     ">>> wrap_brackets('test')", '"[test]"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 30 TO WS-LEN
           PERFORM UNTIL WS-LEN = 0
               IF L-TEXT(WS-LEN:1) = SPACE
                   SUBTRACT 1 FROM WS-LEN
               ELSE
                   EXIT PERFORM
               END-IF
           END-PERFORM
           MOVE 1 TO WS-J
           MOVE "[" TO RESULT(WS-J:1)
           ADD 1 TO WS-J
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > WS-LEN
               MOVE L-TEXT(WS-I:1) TO RESULT(WS-J:1)
               ADD 1 TO WS-J
           END-PERFORM
           MOVE "]" TO RESULT(WS-J:1)""",
    {"inputs": {"L-TEXT": "test"}, "expect": "[test]"},
    ws=["       01 WS-I   PIC 9(4).",
        "       01 WS-J   PIC 9(4).",
        "       01 WS-LEN PIC 9(4)."]))

A(custom(
    "BRACKET-CHECK", "has_brackets", "string",
    [("L-TEXT", "PIC X(50)")], "PIC X(5)",
    ["Check if string contains square brackets.",
     ">>> has_brackets('[ab]')", '"true"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 0 TO WS-FOUND
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 50
               MOVE L-TEXT(WS-I:1) TO WS-C
               IF WS-C = SPACE
                   EXIT PERFORM
               END-IF
               IF WS-C = "[" OR WS-C = "]"
                   MOVE 1 TO WS-FOUND
                   EXIT PERFORM
               END-IF
           END-PERFORM
           IF WS-FOUND = 1
               MOVE "true" TO RESULT
           ELSE
               MOVE "false" TO RESULT
           END-IF""",
    {"inputs": {"L-TEXT": "[ab]"}, "expect": "true"},
    ws=["       01 WS-I     PIC 9(4).",
        "       01 WS-C     PIC X.",
        "       01 WS-FOUND PIC 9."]))

A(custom(
    "PAREN-WRAP", "wrap_parens", "string",
    [("L-TEXT", "PIC X(30)")], "PIC X(50)",
    ["Wrap text in parentheses.",
     ">>> wrap_parens('test')", '"(test)"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 30 TO WS-LEN
           PERFORM UNTIL WS-LEN = 0
               IF L-TEXT(WS-LEN:1) = SPACE
                   SUBTRACT 1 FROM WS-LEN
               ELSE
                   EXIT PERFORM
               END-IF
           END-PERFORM
           MOVE 1 TO WS-J
           MOVE "(" TO RESULT(WS-J:1)
           ADD 1 TO WS-J
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > WS-LEN
               MOVE L-TEXT(WS-I:1) TO RESULT(WS-J:1)
               ADD 1 TO WS-J
           END-PERFORM
           MOVE ")" TO RESULT(WS-J:1)""",
    {"inputs": {"L-TEXT": "test"}, "expect": "(test)"},
    ws=["       01 WS-I   PIC 9(4).",
        "       01 WS-J   PIC 9(4).",
        "       01 WS-LEN PIC 9(4)."]))

A(custom(
    "QUOTE-WRAP", "wrap_quotes", "string",
    [("L-TEXT", "PIC X(30)")], "PIC X(50)",
    ["Wrap text in double quotes.",
     ">>> wrap_quotes('test')", '"\"test\""'],
    """\
           MOVE SPACES TO RESULT
           MOVE 30 TO WS-LEN
           PERFORM UNTIL WS-LEN = 0
               IF L-TEXT(WS-LEN:1) = SPACE
                   SUBTRACT 1 FROM WS-LEN
               ELSE
                   EXIT PERFORM
               END-IF
           END-PERFORM
           MOVE 1 TO WS-J
           MOVE QUOTE TO RESULT(WS-J:1)
           ADD 1 TO WS-J
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > WS-LEN
               MOVE L-TEXT(WS-I:1) TO RESULT(WS-J:1)
               ADD 1 TO WS-J
           END-PERFORM
           MOVE QUOTE TO RESULT(WS-J:1)""",
    {"inputs": {"L-TEXT": "test"}, "expect": "\"test\""},
    ws=["       01 WS-I   PIC 9(4).",
        "       01 WS-J   PIC 9(4).",
        "       01 WS-LEN PIC 9(4)."]))

A(custom(
    "TRIM-ALL", "trim_all", "string",
    [("L-TEXT", "PIC X(50)")], "PIC X(50)",
    ["Remove leading and trailing spaces.",
     ">>> trim_all('  abc  ')", '"abc"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 1 TO WS-START
           PERFORM UNTIL WS-START > 50
               IF L-TEXT(WS-START:1) NOT = SPACE
                   EXIT PERFORM
               END-IF
               ADD 1 TO WS-START
           END-PERFORM
           MOVE 50 TO WS-END
           PERFORM UNTIL WS-END < 1
               IF L-TEXT(WS-END:1) NOT = SPACE
                   EXIT PERFORM
               END-IF
               SUBTRACT 1 FROM WS-END
           END-PERFORM
           MOVE 1 TO WS-J
           PERFORM VARYING WS-I FROM WS-START BY 1
               UNTIL WS-I > WS-END
               MOVE L-TEXT(WS-I:1) TO RESULT(WS-J:1)
               ADD 1 TO WS-J
           END-PERFORM""",
    {"inputs": {"L-TEXT": "  abc  "}, "expect": "abc"},
    ws=["       01 WS-I     PIC 9(4).",
        "       01 WS-J     PIC 9(4).",
        "       01 WS-START PIC 9(4).",
        "       01 WS-END   PIC 9(4)."]))

A(custom(
    "WORD-LEN", "longest_word", "string",
    [("L-TEXT", "PIC X(50)")], "PIC X(10)",
    ["Return length of longest space-separated word.",
     ">>> longest_word('hi hello x')", '"5"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 0 TO WS-MAX-LEN
           MOVE 0 TO WS-CURR-LEN
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 50
               MOVE L-TEXT(WS-I:1) TO WS-C
               IF WS-C = SPACE
                   IF WS-CURR-LEN > WS-MAX-LEN
                       MOVE WS-CURR-LEN TO WS-MAX-LEN
                   END-IF
                   MOVE 0 TO WS-CURR-LEN
               ELSE
                   ADD 1 TO WS-CURR-LEN
               END-IF
           END-PERFORM
           IF WS-CURR-LEN > WS-MAX-LEN
               MOVE WS-CURR-LEN TO WS-MAX-LEN
           END-IF
           MOVE WS-MAX-LEN TO WS-EDIT
           MOVE FUNCTION TRIM(WS-EDIT) TO RESULT""",
    {"inputs": {"L-TEXT": "hi hello x"}, "expect": "5"},
    ws=["       01 WS-I        PIC 9(4).",
        "       01 WS-C        PIC X.",
        "       01 WS-MAX-LEN  PIC 9(4).",
        "       01 WS-CURR-LEN PIC 9(4).",
        "       01 WS-EDIT     PIC Z(3)9."]))

A(custom(
    "SPLIT-LAST", "split_last", "string",
    [("L-TEXT", "PIC X(50)"), ("L-SEP", "PIC X")], "PIC X(50)",
    ["Return the last part after last separator.",
     ">>> split_last('a-b-c', '-')", '"c"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 0 TO WS-POS
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 50
               IF L-TEXT(WS-I:1) = L-SEP
                   MOVE WS-I TO WS-POS
               END-IF
           END-PERFORM
           IF WS-POS = 0
               MOVE L-TEXT TO RESULT
           ELSE
               MOVE 1 TO WS-J
               COMPUTE WS-START = WS-POS + 1
               PERFORM VARYING WS-I FROM WS-START BY 1 UNTIL WS-I > 50
                   IF L-TEXT(WS-I:1) NOT = SPACE
                       MOVE L-TEXT(WS-I:1) TO RESULT(WS-J:1)
                       ADD 1 TO WS-J
                   END-IF
               END-PERFORM
           END-IF""",
    {"inputs": {"L-TEXT": "a-b-c", "L-SEP": "-"}, "expect": "c"},
    ws=["       01 WS-I     PIC 9(4).",
        "       01 WS-J     PIC 9(4).",
        "       01 WS-POS   PIC 9(4).",
        "       01 WS-START PIC 9(4)."]))

A(custom(
    "APPEND", "append_string", "string",
    [("L-A", "PIC X(25)"), ("L-B", "PIC X(25)")], "PIC X(50)",
    ["Append two strings (trim both).",
     ">>> append_string('hello', 'world')", '"helloworld"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 1 TO WS-PTR
           STRING FUNCTION TRIM(L-A) DELIMITED BY SIZE
                  FUNCTION TRIM(L-B) DELIMITED BY SIZE
                  INTO RESULT WITH POINTER WS-PTR""",
    {"inputs": {"L-A": "hello", "L-B": "world"}, "expect": "helloworld"},
    ws=["       01 WS-PTR PIC 9(4)."]))

A(custom(
    "MID-CHAR", "middle_char", "string",
    [("L-TEXT", "PIC X(50)")], "PIC X(1)",
    ["Return middle character (odd-length strings).",
     ">>> middle_char('abcde')", '"c"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 50 TO WS-LEN
           PERFORM UNTIL WS-LEN = 0
               IF L-TEXT(WS-LEN:1) = SPACE
                   SUBTRACT 1 FROM WS-LEN
               ELSE
                   EXIT PERFORM
               END-IF
           END-PERFORM
           COMPUTE WS-MID = WS-LEN / 2 + 1
           MOVE L-TEXT(WS-MID:1) TO RESULT""",
    {"inputs": {"L-TEXT": "abcde"}, "expect": "c"},
    ws=["       01 WS-LEN PIC 9(4).",
        "       01 WS-MID PIC 9(4)."]))

# ── Batch 2: 15 archetipi per manipolazione avanzata ──────────────────
A(custom(
    "DEDUPE", "deduplicate", "string",
    [("L-TEXT", "PIC X(50)")], "PIC X(50)",
    ["Remove duplicate characters (keep first).",
     ">>> deduplicate('aabbcc')", '"abc"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 1 TO WS-J
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 50
               MOVE L-TEXT(WS-I:1) TO WS-C
               IF WS-C = SPACE
                   EXIT PERFORM
               END-IF
               MOVE 1 TO WS-SEEN
               PERFORM VARYING WS-K FROM 1 BY 1
                   UNTIL WS-K >= WS-J
                   IF RESULT(WS-K:1) = WS-C
                       MOVE 0 TO WS-SEEN
                       EXIT PERFORM
                   END-IF
               END-PERFORM
               IF WS-SEEN = 1
                   MOVE WS-C TO RESULT(WS-J:1)
                   ADD 1 TO WS-J
               END-IF
           END-PERFORM""",
    {"inputs": {"L-TEXT": "aabbcc"}, "expect": "abc"},
    ws=["       01 WS-I    PIC 9(4).",
        "       01 WS-J    PIC 9(4).",
        "       01 WS-K    PIC 9(4).",
        "       01 WS-C    PIC X.",
        "       01 WS-SEEN PIC 9."]))

A(custom(
    "SUBSTR-COUNT", "substr_count", "string",
    [("L-TEXT", "PIC X(50)"), ("L-SUB", "PIC X(10)")], "PIC X(10)",
    ["Count occurrences of substring.",
     ">>> substr_count('aabaa', 'aa')", '"2"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 0 TO WS-COUNT
           MOVE 10 TO WS-SLEN
           PERFORM UNTIL WS-SLEN = 0
               IF L-SUB(WS-SLEN:1) = SPACE
                   SUBTRACT 1 FROM WS-SLEN
               ELSE
                   EXIT PERFORM
               END-IF
           END-PERFORM
           MOVE 50 TO WS-TLEN
           PERFORM UNTIL WS-TLEN = 0
               IF L-TEXT(WS-TLEN:1) = SPACE
                   SUBTRACT 1 FROM WS-TLEN
               ELSE
                   EXIT PERFORM
               END-IF
           END-PERFORM
           PERFORM VARYING WS-I FROM 1 BY 1
               UNTIL WS-I > WS-TLEN - WS-SLEN + 1
               IF L-TEXT(WS-I:WS-SLEN) = L-SUB(1:WS-SLEN)
                   ADD 1 TO WS-COUNT
               END-IF
           END-PERFORM
           MOVE WS-COUNT TO WS-EDIT
           MOVE FUNCTION TRIM(WS-EDIT) TO RESULT""",
    {"inputs": {"L-TEXT": "aabaa", "L-SUB": "aa"}, "expect": "2"},
    ws=["       01 WS-I     PIC 9(4).",
        "       01 WS-SLEN  PIC 9(4).",
        "       01 WS-TLEN  PIC 9(4).",
        "       01 WS-COUNT PIC 9(4).",
        "       01 WS-EDIT  PIC Z(3)9."]))

A(custom(
    "CENTER", "center_string", "string",
    [("L-TEXT", "PIC X(30)"), ("L-WIDTH", "PIC 9(4)")], "PIC X(50)",
    ["Center string in given width.",
     ">>> center_string('hi', 5)", '"  hi "'],
    """\
           MOVE SPACES TO RESULT
           MOVE 30 TO WS-LEN
           PERFORM UNTIL WS-LEN = 0
               IF L-TEXT(WS-LEN:1) = SPACE
                   SUBTRACT 1 FROM WS-LEN
               ELSE
                   EXIT PERFORM
               END-IF
           END-PERFORM
           COMPUTE WS-TOTAL-PAD = L-WIDTH - WS-LEN
           COMPUTE WS-LEFT-PAD = WS-TOTAL-PAD / 2
           MOVE 1 TO WS-J
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > WS-LEFT-PAD
               MOVE SPACE TO RESULT(WS-J:1)
               ADD 1 TO WS-J
           END-PERFORM
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > WS-LEN
               MOVE L-TEXT(WS-I:1) TO RESULT(WS-J:1)
               ADD 1 TO WS-J
           END-PERFORM""",
    {"inputs": {"L-TEXT": "hi", "L-WIDTH": 5}, "expect": "  hi"},
    ws=["       01 WS-I           PIC 9(4).",
        "       01 WS-J           PIC 9(4).",
        "       01 WS-LEN         PIC 9(4).",
        "       01 WS-TOTAL-PAD   PIC 9(4).",
        "       01 WS-LEFT-PAD    PIC 9(4)."]))

A(custom(
    "RJUST", "right_justify", "string",
    [("L-TEXT", "PIC X(30)"), ("L-WIDTH", "PIC 9(4)")], "PIC X(50)",
    ["Right-justify string to width.",
     ">>> right_justify('hi', 5)", '"   hi"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 30 TO WS-LEN
           PERFORM UNTIL WS-LEN = 0
               IF L-TEXT(WS-LEN:1) = SPACE
                   SUBTRACT 1 FROM WS-LEN
               ELSE
                   EXIT PERFORM
               END-IF
           END-PERFORM
           COMPUTE WS-PAD = L-WIDTH - WS-LEN
           MOVE 1 TO WS-J
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > WS-PAD
               MOVE SPACE TO RESULT(WS-J:1)
               ADD 1 TO WS-J
           END-PERFORM
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > WS-LEN
               MOVE L-TEXT(WS-I:1) TO RESULT(WS-J:1)
               ADD 1 TO WS-J
           END-PERFORM""",
    {"inputs": {"L-TEXT": "hi", "L-WIDTH": 5}, "expect": "   hi"},
    ws=["       01 WS-I   PIC 9(4).",
        "       01 WS-J   PIC 9(4).",
        "       01 WS-LEN PIC 9(4).",
        "       01 WS-PAD PIC 9(4)."]))

A(custom(
    "LJUST", "left_justify", "string",
    [("L-TEXT", "PIC X(30)"), ("L-WIDTH", "PIC 9(4)")], "PIC X(50)",
    ["Left-justify string to width.",
     ">>> left_justify('hi', 5)", '"hi   "'],
    """\
           MOVE SPACES TO RESULT
           MOVE 30 TO WS-LEN
           PERFORM UNTIL WS-LEN = 0
               IF L-TEXT(WS-LEN:1) = SPACE
                   SUBTRACT 1 FROM WS-LEN
               ELSE
                   EXIT PERFORM
               END-IF
           END-PERFORM
           MOVE 1 TO WS-J
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > WS-LEN
               MOVE L-TEXT(WS-I:1) TO RESULT(WS-J:1)
               ADD 1 TO WS-J
           END-PERFORM
           COMPUTE WS-PAD = L-WIDTH - WS-LEN
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > WS-PAD
               MOVE SPACE TO RESULT(WS-J:1)
               ADD 1 TO WS-J
           END-PERFORM""",
    {"inputs": {"L-TEXT": "hi", "L-WIDTH": 5}, "expect": "hi   "},
    ws=["       01 WS-I   PIC 9(4).",
        "       01 WS-J   PIC 9(4).",
        "       01 WS-LEN PIC 9(4).",
        "       01 WS-PAD PIC 9(4)."]))

A(custom(
    "SPLIT-WORD", "split_word", "string",
    [("L-TEXT", "PIC X(50)"), ("L-N", "PIC 9(4)")], "PIC X(50)",
    ["Return nth space-separated word.",
     ">>> split_word('a b c', 2)", '"b"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 1 TO WS-WORD-NUM
           MOVE 1 TO WS-J
           MOVE 0 TO WS-IN-WORD
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 50
               MOVE L-TEXT(WS-I:1) TO WS-C
               IF WS-C = SPACE
                   IF WS-IN-WORD = 1
                       ADD 1 TO WS-WORD-NUM
                       MOVE 0 TO WS-IN-WORD
                   END-IF
               ELSE
                   IF WS-WORD-NUM = L-N
                       MOVE WS-C TO RESULT(WS-J:1)
                       ADD 1 TO WS-J
                   END-IF
                   MOVE 1 TO WS-IN-WORD
               END-IF
           END-PERFORM""",
    {"inputs": {"L-TEXT": "a b c", "L-N": 2}, "expect": "b"},
    ws=["       01 WS-I        PIC 9(4).",
        "       01 WS-J        PIC 9(4).",
        "       01 WS-C        PIC X.",
        "       01 WS-WORD-NUM PIC 9(4).",
        "       01 WS-IN-WORD  PIC 9."]))

A(custom(
    "REPLACE-SUB", "replace_substring", "string",
    [("L-TEXT", "PIC X(50)"), ("L-OLD", "PIC X(10)"),
     ("L-NEW", "PIC X(10)")], "PIC X(50)",
    ["Replace first occurrence of substring.",
     ">>> replace_substring('hello', 'l', 'x')", '"hexlo"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 10 TO WS-OLEN
           PERFORM UNTIL WS-OLEN = 0
               IF L-OLD(WS-OLEN:1) = SPACE
                   SUBTRACT 1 FROM WS-OLEN
               ELSE
                   EXIT PERFORM
               END-IF
           END-PERFORM
           MOVE 10 TO WS-NLEN
           PERFORM UNTIL WS-NLEN = 0
               IF L-NEW(WS-NLEN:1) = SPACE
                   SUBTRACT 1 FROM WS-NLEN
               ELSE
                   EXIT PERFORM
               END-IF
           END-PERFORM
           MOVE 1 TO WS-J
           MOVE 0 TO WS-FOUND
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 50
               IF L-TEXT(WS-I:1) = SPACE
                   EXIT PERFORM
               END-IF
               IF WS-FOUND = 0
                   IF L-TEXT(WS-I:WS-OLEN) = L-OLD(1:WS-OLEN)
                       PERFORM VARYING WS-K FROM 1 BY 1
                           UNTIL WS-K > WS-NLEN
                           MOVE L-NEW(WS-K:1) TO RESULT(WS-J:1)
                           ADD 1 TO WS-J
                       END-PERFORM
                       COMPUTE WS-I = WS-I + WS-OLEN - 1
                       MOVE 1 TO WS-FOUND
                   ELSE
                       MOVE L-TEXT(WS-I:1) TO RESULT(WS-J:1)
                       ADD 1 TO WS-J
                   END-IF
               ELSE
                   MOVE L-TEXT(WS-I:1) TO RESULT(WS-J:1)
                   ADD 1 TO WS-J
               END-IF
           END-PERFORM""",
    {"inputs": {"L-TEXT": "hello", "L-OLD": "l", "L-NEW": "x"}, "expect": "hexlo"},
    ws=["       01 WS-I     PIC 9(4).",
        "       01 WS-J     PIC 9(4).",
        "       01 WS-K     PIC 9(4).",
        "       01 WS-OLEN  PIC 9(4).",
        "       01 WS-NLEN  PIC 9(4).",
        "       01 WS-FOUND PIC 9."]))

A(custom(
    "REVERSE-HALF", "reverse_half", "string",
    [("L-TEXT", "PIC X(50)")], "PIC X(50)",
    ["Reverse only second half of string.",
     ">>> reverse_half('abcdef')", '"abcfed"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 50 TO WS-LEN
           PERFORM UNTIL WS-LEN = 0
               IF L-TEXT(WS-LEN:1) = SPACE
                   SUBTRACT 1 FROM WS-LEN
               ELSE
                   EXIT PERFORM
               END-IF
           END-PERFORM
           COMPUTE WS-HALF = WS-LEN / 2 + 1
           MOVE 1 TO WS-J
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I >= WS-HALF
               MOVE L-TEXT(WS-I:1) TO RESULT(WS-J:1)
               ADD 1 TO WS-J
           END-PERFORM
           PERFORM VARYING WS-I FROM WS-LEN BY -1
               UNTIL WS-I < WS-HALF
               MOVE L-TEXT(WS-I:1) TO RESULT(WS-J:1)
               ADD 1 TO WS-J
           END-PERFORM""",
    {"inputs": {"L-TEXT": "abcdef"}, "expect": "abcfed"},
    ws=["       01 WS-I    PIC 9(4).",
        "       01 WS-J    PIC 9(4).",
        "       01 WS-LEN  PIC 9(4).",
        "       01 WS-HALF PIC 9(4)."]))

A(custom(
    "COUNT-DISTINCT", "count_distinct", "string",
    [("L-TEXT", "PIC X(50)")], "PIC X(10)",
    ["Count distinct characters.",
     ">>> count_distinct('aabbc')", '"3"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 0 TO WS-COUNT
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 50
               MOVE L-TEXT(WS-I:1) TO WS-C
               IF WS-C = SPACE
                   EXIT PERFORM
               END-IF
               MOVE 1 TO WS-UNIQUE
               PERFORM VARYING WS-K FROM 1 BY 1 UNTIL WS-K >= WS-I
                   IF WS-K < WS-I
                       IF L-TEXT(WS-K:1) = WS-C
                           MOVE 0 TO WS-UNIQUE
                           EXIT PERFORM
                       END-IF
                   END-IF
               END-PERFORM
               IF WS-UNIQUE = 1
                   ADD 1 TO WS-COUNT
               END-IF
           END-PERFORM
           MOVE WS-COUNT TO WS-EDIT
           MOVE FUNCTION TRIM(WS-EDIT) TO RESULT""",
    {"inputs": {"L-TEXT": "aabbc"}, "expect": "3"},
    ws=["       01 WS-I      PIC 9(4).",
        "       01 WS-K      PIC 9(4).",
        "       01 WS-C      PIC X.",
        "       01 WS-COUNT  PIC 9(4).",
        "       01 WS-UNIQUE PIC 9.",
        "       01 WS-EDIT   PIC Z(3)9."]))

A(custom(
    "TAIL-N", "tail_n", "string",
    [("L-TEXT", "PIC X(50)"), ("L-N", "PIC 9(4)")], "PIC X(50)",
    ["Return all but first n characters.",
     ">>> tail_n('hello', 2)", '"llo"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 50 TO WS-LEN
           PERFORM UNTIL WS-LEN = 0
               IF L-TEXT(WS-LEN:1) = SPACE
                   SUBTRACT 1 FROM WS-LEN
               ELSE
                   EXIT PERFORM
               END-IF
           END-PERFORM
           MOVE 1 TO WS-J
           COMPUTE WS-START = L-N + 1
           PERFORM VARYING WS-I FROM WS-START BY 1 UNTIL WS-I > WS-LEN
               MOVE L-TEXT(WS-I:1) TO RESULT(WS-J:1)
               ADD 1 TO WS-J
           END-PERFORM""",
    {"inputs": {"L-TEXT": "hello", "L-N": 2}, "expect": "llo"},
    ws=["       01 WS-I     PIC 9(4).",
        "       01 WS-J     PIC 9(4).",
        "       01 WS-LEN   PIC 9(4).",
        "       01 WS-START PIC 9(4)."]))

A(custom(
    "INVERT-CASE", "invert_case", "string",
    [("L-TEXT", "PIC X(50)")], "PIC X(50)",
    ["Swap case of each letter.",
     ">>> invert_case('AbC')", '"aBc"'],
    """\
           MOVE SPACES TO RESULT
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 50
               MOVE L-TEXT(WS-I:1) TO WS-C
               IF WS-C = SPACE
                   EXIT PERFORM
               END-IF
               IF WS-C >= "A" AND WS-C <= "Z"
                   MOVE FUNCTION LOWER-CASE(WS-C)
                       TO RESULT(WS-I:1)
               ELSE
                   IF WS-C >= "a" AND WS-C <= "z"
                       MOVE FUNCTION UPPER-CASE(WS-C)
                           TO RESULT(WS-I:1)
                   ELSE
                       MOVE WS-C TO RESULT(WS-I:1)
                   END-IF
               END-IF
           END-PERFORM""",
    {"inputs": {"L-TEXT": "AbC"}, "expect": "aBc"},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-C PIC X."]))

# ── Batch 3: 15 archetipi per ricerche e pattern matching ────────────────
A(custom(
    "IS-EMPTY", "is_empty", "string",
    [("L-TEXT", "PIC X(50)")], "PIC X(5)",
    ["Check if string is empty/all spaces.",
     ">>> is_empty('   ')", '"true"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 50 TO WS-LEN
           PERFORM UNTIL WS-LEN = 0
               IF L-TEXT(WS-LEN:1) NOT = SPACE
                   MOVE "false" TO RESULT
                   EXIT PERFORM
               END-IF
               SUBTRACT 1 FROM WS-LEN
           END-PERFORM
           IF WS-LEN = 0
               MOVE "true" TO RESULT
           END-IF""",
    {"inputs": {"L-TEXT": "   "}, "expect": "true"},
    ws=["       01 WS-LEN PIC 9(4)."]))

A(custom(
    "IS-ALPHA", "is_alpha", "string",
    [("L-TEXT", "PIC X(50)")], "PIC X(5)",
    ["Check if all characters are alphabetic.",
     ">>> is_alpha('abc')", '"true"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 50 TO WS-LEN
           PERFORM UNTIL WS-LEN = 0
               IF L-TEXT(WS-LEN:1) = SPACE
                   SUBTRACT 1 FROM WS-LEN
               ELSE
                   EXIT PERFORM
               END-IF
           END-PERFORM
           MOVE 1 TO WS-OK
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > WS-LEN
               MOVE FUNCTION UPPER-CASE(L-TEXT(WS-I:1)) TO WS-U
               IF WS-U < "A" OR WS-U > "Z"
                   MOVE 0 TO WS-OK
                   EXIT PERFORM
               END-IF
           END-PERFORM
           IF WS-OK = 1
               MOVE "true" TO RESULT
           ELSE
               MOVE "false" TO RESULT
           END-IF""",
    {"inputs": {"L-TEXT": "abc"}, "expect": "true"},
    ws=["       01 WS-I   PIC 9(4).",
        "       01 WS-LEN PIC 9(4).",
        "       01 WS-U   PIC X.",
        "       01 WS-OK  PIC 9."]))

A(custom(
    "IS-LOWER", "is_lower", "string",
    [("L-TEXT", "PIC X(50)")], "PIC X(5)",
    ["Check if all letters are lowercase.",
     ">>> is_lower('abc')", '"true"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 50 TO WS-LEN
           PERFORM UNTIL WS-LEN = 0
               IF L-TEXT(WS-LEN:1) = SPACE
                   SUBTRACT 1 FROM WS-LEN
               ELSE
                   EXIT PERFORM
               END-IF
           END-PERFORM
           MOVE 1 TO WS-OK
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > WS-LEN
               MOVE L-TEXT(WS-I:1) TO WS-C
               IF WS-C >= "a" AND WS-C <= "z"
                   CONTINUE
               ELSE
                   IF WS-C >= "A" AND WS-C <= "Z"
                       MOVE 0 TO WS-OK
                       EXIT PERFORM
                   END-IF
               END-IF
           END-PERFORM
           IF WS-OK = 1
               MOVE "true" TO RESULT
           ELSE
               MOVE "false" TO RESULT
           END-IF""",
    {"inputs": {"L-TEXT": "abc"}, "expect": "true"},
    ws=["       01 WS-I   PIC 9(4).",
        "       01 WS-LEN PIC 9(4).",
        "       01 WS-C   PIC X.",
        "       01 WS-OK  PIC 9."]))

A(custom(
    "IS-UPPER", "is_upper", "string",
    [("L-TEXT", "PIC X(50)")], "PIC X(5)",
    ["Check if all letters are uppercase.",
     ">>> is_upper('ABC')", '"true"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 50 TO WS-LEN
           PERFORM UNTIL WS-LEN = 0
               IF L-TEXT(WS-LEN:1) = SPACE
                   SUBTRACT 1 FROM WS-LEN
               ELSE
                   EXIT PERFORM
               END-IF
           END-PERFORM
           MOVE 1 TO WS-OK
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > WS-LEN
               MOVE L-TEXT(WS-I:1) TO WS-C
               IF WS-C >= "A" AND WS-C <= "Z"
                   CONTINUE
               ELSE
                   IF WS-C >= "a" AND WS-C <= "z"
                       MOVE 0 TO WS-OK
                       EXIT PERFORM
                   END-IF
               END-IF
           END-PERFORM
           IF WS-OK = 1
               MOVE "true" TO RESULT
           ELSE
               MOVE "false" TO RESULT
           END-IF""",
    {"inputs": {"L-TEXT": "ABC"}, "expect": "true"},
    ws=["       01 WS-I   PIC 9(4).",
        "       01 WS-LEN PIC 9(4).",
        "       01 WS-C   PIC X.",
        "       01 WS-OK  PIC 9."]))

A(custom(
    "PREFIX-STRIP", "strip_prefix", "string",
    [("L-TEXT", "PIC X(50)"), ("L-PREFIX", "PIC X(10)")], "PIC X(50)",
    ["Remove prefix if present.",
     ">>> strip_prefix('hello', 'he')", '"llo"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 10 TO WS-PLEN
           PERFORM UNTIL WS-PLEN = 0
               IF L-PREFIX(WS-PLEN:1) = SPACE
                   SUBTRACT 1 FROM WS-PLEN
               ELSE
                   EXIT PERFORM
               END-IF
           END-PERFORM
           MOVE 1 TO WS-OK
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > WS-PLEN
               IF L-TEXT(WS-I:1) NOT = L-PREFIX(WS-I:1)
                   MOVE 0 TO WS-OK
                   EXIT PERFORM
               END-IF
           END-PERFORM
           MOVE 1 TO WS-J
           IF WS-OK = 1
               COMPUTE WS-START = WS-PLEN + 1
           ELSE
               MOVE 1 TO WS-START
           END-IF
           PERFORM VARYING WS-I FROM WS-START BY 1 UNTIL WS-I > 50
               IF L-TEXT(WS-I:1) = SPACE
                   EXIT PERFORM
               END-IF
               MOVE L-TEXT(WS-I:1) TO RESULT(WS-J:1)
               ADD 1 TO WS-J
           END-PERFORM""",
    {"inputs": {"L-TEXT": "hello", "L-PREFIX": "he"}, "expect": "llo"},
    ws=["       01 WS-I      PIC 9(4).",
        "       01 WS-J      PIC 9(4).",
        "       01 WS-PLEN   PIC 9(4).",
        "       01 WS-OK     PIC 9.",
        "       01 WS-START  PIC 9(4)."]))

A(custom(
    "SUFFIX-STRIP", "strip_suffix", "string",
    [("L-TEXT", "PIC X(50)"), ("L-SUFFIX", "PIC X(10)")], "PIC X(50)",
    ["Remove suffix if present.",
     ">>> strip_suffix('hello', 'lo')", '"hel"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 50 TO WS-TLEN
           PERFORM UNTIL WS-TLEN = 0
               IF L-TEXT(WS-TLEN:1) = SPACE
                   SUBTRACT 1 FROM WS-TLEN
               ELSE
                   EXIT PERFORM
               END-IF
           END-PERFORM
           MOVE 10 TO WS-SLEN
           PERFORM UNTIL WS-SLEN = 0
               IF L-SUFFIX(WS-SLEN:1) = SPACE
                   SUBTRACT 1 FROM WS-SLEN
               ELSE
                   EXIT PERFORM
               END-IF
           END-PERFORM
           MOVE 1 TO WS-OK
           COMPUTE WS-START = WS-TLEN - WS-SLEN + 1
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > WS-SLEN
               COMPUTE WS-TPOS = WS-START + WS-I - 1
               IF L-TEXT(WS-TPOS:1) NOT = L-SUFFIX(WS-I:1)
                   MOVE 0 TO WS-OK
                   EXIT PERFORM
               END-IF
           END-PERFORM
           MOVE 1 TO WS-J
           IF WS-OK = 1
               COMPUTE WS-END = WS-START - 1
           ELSE
               MOVE WS-TLEN TO WS-END
           END-IF
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > WS-END
               MOVE L-TEXT(WS-I:1) TO RESULT(WS-J:1)
               ADD 1 TO WS-J
           END-PERFORM""",
    {"inputs": {"L-TEXT": "hello", "L-SUFFIX": "lo"}, "expect": "hel"},
    ws=["       01 WS-I      PIC 9(4).",
        "       01 WS-J      PIC 9(4).",
        "       01 WS-TLEN   PIC 9(4).",
        "       01 WS-SLEN   PIC 9(4).",
        "       01 WS-OK     PIC 9.",
        "       01 WS-START  PIC 9(4).",
        "       01 WS-END    PIC 9(4).",
        "       01 WS-TPOS   PIC 9(4)."]))

A(custom(
    "SWAP-PAIRS", "swap_pairs", "string",
    [("L-TEXT", "PIC X(50)")], "PIC X(50)",
    ["Swap adjacent character pairs.",
     ">>> swap_pairs('abcd')", '"badc"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 50 TO WS-LEN
           PERFORM UNTIL WS-LEN = 0
               IF L-TEXT(WS-LEN:1) = SPACE
                   SUBTRACT 1 FROM WS-LEN
               ELSE
                   EXIT PERFORM
               END-IF
           END-PERFORM
           MOVE 1 TO WS-J
           MOVE 1 TO WS-I
           PERFORM UNTIL WS-I > WS-LEN
               IF WS-I + 1 <= WS-LEN
                   MOVE L-TEXT(WS-I + 1:1) TO RESULT(WS-J:1)
                   ADD 1 TO WS-J
                   MOVE L-TEXT(WS-I:1) TO RESULT(WS-J:1)
                   ADD 1 TO WS-J
                   COMPUTE WS-I = WS-I + 2
               ELSE
                   MOVE L-TEXT(WS-I:1) TO RESULT(WS-J:1)
                   ADD 1 TO WS-I
               END-IF
           END-PERFORM""",
    {"inputs": {"L-TEXT": "abcd"}, "expect": "badc"},
    ws=["       01 WS-I   PIC 9(4).",
        "       01 WS-J   PIC 9(4).",
        "       01 WS-LEN PIC 9(4)."]))

A(custom(
    "EXPAND", "expand_string", "string",
    [("L-TEXT", "PIC X(50)"), ("L-TIMES", "PIC 9(4)")], "PIC X(100)",
    ["Repeat each character n times.",
     ">>> expand_string('ab', 2)", '"aabb"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 50 TO WS-LEN
           PERFORM UNTIL WS-LEN = 0
               IF L-TEXT(WS-LEN:1) = SPACE
                   SUBTRACT 1 FROM WS-LEN
               ELSE
                   EXIT PERFORM
               END-IF
           END-PERFORM
           MOVE 1 TO WS-J
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > WS-LEN
               MOVE L-TEXT(WS-I:1) TO WS-C
               PERFORM VARYING WS-K FROM 1 BY 1
                   UNTIL WS-K > L-TIMES
                   MOVE WS-C TO RESULT(WS-J:1)
                   ADD 1 TO WS-J
               END-PERFORM
           END-PERFORM""",
    {"inputs": {"L-TEXT": "ab", "L-TIMES": 2}, "expect": "aabb"},
    ws=["       01 WS-I     PIC 9(4).",
        "       01 WS-J     PIC 9(4).",
        "       01 WS-K     PIC 9(4).",
        "       01 WS-LEN   PIC 9(4).",
        "       01 WS-C     PIC X."]))

A(custom(
    "COMPRESS", "compress_string", "string",
    [("L-TEXT", "PIC X(50)")], "PIC X(50)",
    ["Remove all whitespace.",
     ">>> compress_string('a b c')", '"abc"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 1 TO WS-J
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 50
               MOVE L-TEXT(WS-I:1) TO WS-C
               IF WS-C NOT = SPACE
                   MOVE WS-C TO RESULT(WS-J:1)
                   ADD 1 TO WS-J
               END-IF
           END-PERFORM""",
    {"inputs": {"L-TEXT": "a b c"}, "expect": "abc"},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-J PIC 9(4).",
        "       01 WS-C PIC X."]))

A(custom(
    "STARTS-NUM", "starts_with_digit", "string",
    [("L-TEXT", "PIC X(50)")], "PIC X(5)",
    ["Check if string starts with digit.",
     ">>> starts_with_digit('3abc')", '"true"'],
    """\
           MOVE SPACES TO RESULT
           MOVE L-TEXT(1:1) TO WS-C
           IF WS-C >= "0" AND WS-C <= "9"
               MOVE "true" TO RESULT
           ELSE
               MOVE "false" TO RESULT
           END-IF""",
    {"inputs": {"L-TEXT": "3abc"}, "expect": "true"},
    ws=["       01 WS-C PIC X."]))

A(custom(
    "ENDS-NUM", "ends_with_digit", "string",
    [("L-TEXT", "PIC X(50)")], "PIC X(5)",
    ["Check if string ends with digit.",
     ">>> ends_with_digit('abc3')", '"true"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 50 TO WS-LEN
           PERFORM UNTIL WS-LEN = 0
               IF L-TEXT(WS-LEN:1) = SPACE
                   SUBTRACT 1 FROM WS-LEN
               ELSE
                   EXIT PERFORM
               END-IF
           END-PERFORM
           MOVE L-TEXT(WS-LEN:1) TO WS-C
           IF WS-C >= "0" AND WS-C <= "9"
               MOVE "true" TO RESULT
           ELSE
               MOVE "false" TO RESULT
           END-IF""",
    {"inputs": {"L-TEXT": "abc3"}, "expect": "true"},
    ws=["       01 WS-LEN PIC 9(4).",
        "       01 WS-C   PIC X."]))

# ── Batch 4: 15 archetipi per trasformazioni complesse ────────────────────
A(custom(
    "TITLE-WORDS", "titlecase_words", "string",
    [("L-TEXT", "PIC X(50)")], "PIC X(50)",
    ["Capitalize each word.",
     ">>> titlecase_words('hello world')", '"Hello World"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 1 TO WS-J
           MOVE 1 TO WS-NEW-WORD
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 50
               MOVE L-TEXT(WS-I:1) TO WS-C
               IF WS-C = SPACE
                   MOVE WS-C TO RESULT(WS-J:1)
                   ADD 1 TO WS-J
                   MOVE 1 TO WS-NEW-WORD
               ELSE
                   IF WS-NEW-WORD = 1
                       MOVE FUNCTION UPPER-CASE(WS-C)
                           TO RESULT(WS-J:1)
                       MOVE 0 TO WS-NEW-WORD
                   ELSE
                       MOVE FUNCTION LOWER-CASE(WS-C)
                           TO RESULT(WS-J:1)
                   END-IF
                   ADD 1 TO WS-J
               END-IF
           END-PERFORM""",
    {"inputs": {"L-TEXT": "hello world"}, "expect": "Hello World"},
    ws=["       01 WS-I        PIC 9(4).",
        "       01 WS-J        PIC 9(4).",
        "       01 WS-C        PIC X.",
        "       01 WS-NEW-WORD PIC 9."]))

A(custom(
    "ACRONYM", "make_acronym", "string",
    [("L-TEXT", "PIC X(50)")], "PIC X(50)",
    ["Extract first letter of each word.",
     ">>> make_acronym('hello world')", '"HW"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 1 TO WS-J
           MOVE 1 TO WS-NEW-WORD
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 50
               MOVE L-TEXT(WS-I:1) TO WS-C
               IF WS-C = SPACE
                   MOVE 1 TO WS-NEW-WORD
               ELSE
                   IF WS-NEW-WORD = 1
                       MOVE FUNCTION UPPER-CASE(WS-C)
                           TO RESULT(WS-J:1)
                       ADD 1 TO WS-J
                       MOVE 0 TO WS-NEW-WORD
                   END-IF
               END-IF
           END-PERFORM""",
    {"inputs": {"L-TEXT": "hello world"}, "expect": "HW"},
    ws=["       01 WS-I        PIC 9(4).",
        "       01 WS-J        PIC 9(4).",
        "       01 WS-C        PIC X.",
        "       01 WS-NEW-WORD PIC 9."]))

A(custom(
    "WORD-LENGTHS", "word_lengths", "string",
    [("L-TEXT", "PIC X(50)")], "PIC X(50)",
    ["Return lengths of each word space-separated.",
     ">>> word_lengths('a bb ccc')", '"1 2 3"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 0 TO WS-LEN
           MOVE 1 TO WS-J
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 50
               MOVE L-TEXT(WS-I:1) TO WS-C
               IF WS-C = SPACE
                   IF WS-LEN > 0
                       MOVE WS-LEN TO WS-EDIT
                       STRING FUNCTION TRIM(WS-EDIT)
                              DELIMITED BY SIZE
                              INTO RESULT WITH POINTER WS-J
                       MOVE SPACE TO RESULT(WS-J:1)
                       ADD 1 TO WS-J
                       MOVE 0 TO WS-LEN
                   END-IF
               ELSE
                   ADD 1 TO WS-LEN
               END-IF
           END-PERFORM
           IF WS-LEN > 0
               MOVE WS-LEN TO WS-EDIT
               STRING FUNCTION TRIM(WS-EDIT) DELIMITED BY SIZE
                      INTO RESULT WITH POINTER WS-J
           END-IF""",
    {"inputs": {"L-TEXT": "a bb ccc"}, "expect": "1 2 3"},
    ws=["       01 WS-I    PIC 9(4).",
        "       01 WS-J    PIC 9(4).",
        "       01 WS-C    PIC X.",
        "       01 WS-LEN  PIC 9(4).",
        "       01 WS-EDIT PIC Z(3)9."]))

A(custom(
    "REVERSE-EACH-WORD", "reverse_each_word", "string",
    [("L-TEXT", "PIC X(50)")], "PIC X(50)",
    ["Reverse characters in each word.",
     ">>> reverse_each_word('ab cd')", '"ba dc"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 1 TO WS-RESULT-PTR
           MOVE 1 TO WS-WORD-START
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 50
               MOVE L-TEXT(WS-I:1) TO WS-C
               IF WS-C = SPACE
                   MOVE WS-I TO WS-J
                   SUBTRACT 1 FROM WS-J
                   PERFORM UNTIL WS-J < WS-WORD-START
                       MOVE L-TEXT(WS-J:1) TO RESULT(WS-RESULT-PTR:1)
                       ADD 1 TO WS-RESULT-PTR
                       SUBTRACT 1 FROM WS-J
                   END-PERFORM
                   MOVE WS-C TO RESULT(WS-RESULT-PTR:1)
                   ADD 1 TO WS-RESULT-PTR
                   COMPUTE WS-WORD-START = WS-I + 1
               END-IF
           END-PERFORM""",
    {"inputs": {"L-TEXT": "ab cd"}, "expect": "ba dc"},
    ws=["       01 WS-I           PIC 9(4).",
        "       01 WS-J           PIC 9(4).",
        "       01 WS-C           PIC X.",
        "       01 WS-WORD-START  PIC 9(4).",
        "       01 WS-RESULT-PTR  PIC 9(4)."]))

A(custom(
    "SPLIT-BY-LEN", "split_by_length", "string",
    [("L-TEXT", "PIC X(50)"), ("L-LEN", "PIC 9(4)")], "PIC X(50)",
    ["Split string into chunks of length (with hyphens).",
     ">>> split_by_length('abcdef', 2)", '"ab-cd-ef"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 50 TO WS-TLEN
           PERFORM UNTIL WS-TLEN = 0
               IF L-TEXT(WS-TLEN:1) = SPACE
                   SUBTRACT 1 FROM WS-TLEN
               ELSE
                   EXIT PERFORM
               END-IF
           END-PERFORM
           MOVE 1 TO WS-PTR
           MOVE 1 TO WS-I
           PERFORM UNTIL WS-I > WS-TLEN
               IF WS-I > 1
                   MOVE "-" TO RESULT(WS-PTR:1)
                   ADD 1 TO WS-PTR
               END-IF
               COMPUTE WS-END = WS-I + L-LEN - 1
               IF WS-END > WS-TLEN
                   MOVE WS-TLEN TO WS-END
               END-IF
               PERFORM VARYING WS-J FROM WS-I BY 1
                   UNTIL WS-J > WS-END
                   MOVE L-TEXT(WS-J:1) TO RESULT(WS-PTR:1)
                   ADD 1 TO WS-PTR
               END-PERFORM
               COMPUTE WS-I = WS-END + 1
           END-PERFORM""",
    {"inputs": {"L-TEXT": "abcdef", "L-LEN": 2}, "expect": "ab-cd-ef"},
    ws=["       01 WS-I     PIC 9(4).",
        "       01 WS-J     PIC 9(4).",
        "       01 WS-PTR   PIC 9(4).",
        "       01 WS-TLEN  PIC 9(4).",
        "       01 WS-END   PIC 9(4)."]))

A(custom(
    "ZFILL", "zero_fill", "string",
    [("L-TEXT", "PIC X(30)"), ("L-WIDTH", "PIC 9(4)")], "PIC X(50)",
    ["Pad with zeros on left.",
     ">>> zero_fill('42', 4)", '"0042"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 30 TO WS-LEN
           PERFORM UNTIL WS-LEN = 0
               IF L-TEXT(WS-LEN:1) = SPACE
                   SUBTRACT 1 FROM WS-LEN
               ELSE
                   EXIT PERFORM
               END-IF
           END-PERFORM
           MOVE 1 TO WS-J
           COMPUTE WS-PAD = L-WIDTH - WS-LEN
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > WS-PAD
               MOVE "0" TO RESULT(WS-J:1)
               ADD 1 TO WS-J
           END-PERFORM
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > WS-LEN
               MOVE L-TEXT(WS-I:1) TO RESULT(WS-J:1)
               ADD 1 TO WS-J
           END-PERFORM""",
    {"inputs": {"L-TEXT": "42", "L-WIDTH": 4}, "expect": "0042"},
    ws=["       01 WS-I   PIC 9(4).",
        "       01 WS-J   PIC 9(4).",
        "       01 WS-LEN PIC 9(4).",
        "       01 WS-PAD PIC 9(4)."]))

A(custom(
    "JOIN-STRINGS", "join_with", "string",
    [("L-A", "PIC X(20)"), ("L-B", "PIC X(20)"),
     ("L-SEP", "PIC X")], "PIC X(50)",
    ["Join two strings with separator.",
     ">>> join_with('a', 'b', '-')", '"a-b"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 1 TO WS-PTR
           STRING FUNCTION TRIM(L-A) DELIMITED BY SIZE
                  L-SEP DELIMITED BY SIZE
                  FUNCTION TRIM(L-B) DELIMITED BY SIZE
                  INTO RESULT WITH POINTER WS-PTR""",
    {"inputs": {"L-A": "a", "L-B": "b", "L-SEP": "-"}, "expect": "a-b"},
    ws=["       01 WS-PTR PIC 9(4)."]))

A(custom(
    "BETWEEN", "get_between", "string",
    [("L-TEXT", "PIC X(50)"), ("L-LEFT", "PIC X(5)"),
     ("L-RIGHT", "PIC X(5)")], "PIC X(50)",
    ["Extract text between two delimiters.",
     ">>> get_between('a<b>c', '<', '>')", '"b"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 0 TO WS-START
           MOVE 0 TO WS-END
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 50
               IF L-TEXT(WS-I:1) = L-LEFT(1:1)
                   COMPUTE WS-START = WS-I + 1
                   EXIT PERFORM
               END-IF
           END-PERFORM
           PERFORM VARYING WS-I FROM WS-START BY 1 UNTIL WS-I > 50
               IF L-TEXT(WS-I:1) = L-RIGHT(1:1)
                   COMPUTE WS-END = WS-I - 1
                   EXIT PERFORM
               END-IF
           END-PERFORM
           MOVE 1 TO WS-J
           IF WS-START > 0 AND WS-END >= WS-START
               PERFORM VARYING WS-I FROM WS-START BY 1
                   UNTIL WS-I > WS-END
                   MOVE L-TEXT(WS-I:1) TO RESULT(WS-J:1)
                   ADD 1 TO WS-J
               END-PERFORM
           END-IF""",
    {"inputs": {"L-TEXT": "a<b>c", "L-LEFT": "<", "L-RIGHT": ">"}, "expect": "b"},
    ws=["       01 WS-I     PIC 9(4).",
        "       01 WS-J     PIC 9(4).",
        "       01 WS-START PIC 9(4).",
        "       01 WS-END   PIC 9(4)."]))

A(custom(
    "ISBINARY", "is_binary", "string",
    [("L-TEXT", "PIC X(50)")], "PIC X(5)",
    ["Check if string contains only 0 and 1.",
     ">>> is_binary('1010')", '"true"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 50 TO WS-LEN
           PERFORM UNTIL WS-LEN = 0
               IF L-TEXT(WS-LEN:1) = SPACE
                   SUBTRACT 1 FROM WS-LEN
               ELSE
                   EXIT PERFORM
               END-IF
           END-PERFORM
           MOVE 1 TO WS-OK
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > WS-LEN
               MOVE L-TEXT(WS-I:1) TO WS-C
               IF WS-C NOT = "0" AND WS-C NOT = "1"
                   MOVE 0 TO WS-OK
                   EXIT PERFORM
               END-IF
           END-PERFORM
           IF WS-OK = 1
               MOVE "true" TO RESULT
           ELSE
               MOVE "false" TO RESULT
           END-IF""",
    {"inputs": {"L-TEXT": "1010"}, "expect": "true"},
    ws=["       01 WS-I   PIC 9(4).",
        "       01 WS-LEN PIC 9(4).",
        "       01 WS-C   PIC X.",
        "       01 WS-OK  PIC 9."]))

# ── Batch 5: 10 ultimi archetipi per reaching ~100-110 target ────────────
A(custom(
    "ISOCTAL", "is_octal", "string",
    [("L-TEXT", "PIC X(50)")], "PIC X(5)",
    ["Check if string contains only 0-7.",
     ">>> is_octal('123')", '"true"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 50 TO WS-LEN
           PERFORM UNTIL WS-LEN = 0
               IF L-TEXT(WS-LEN:1) = SPACE
                   SUBTRACT 1 FROM WS-LEN
               ELSE
                   EXIT PERFORM
               END-IF
           END-PERFORM
           MOVE 1 TO WS-OK
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > WS-LEN
               MOVE L-TEXT(WS-I:1) TO WS-C
               IF WS-C < "0" OR WS-C > "7"
                   MOVE 0 TO WS-OK
                   EXIT PERFORM
               END-IF
           END-PERFORM
           IF WS-OK = 1
               MOVE "true" TO RESULT
           ELSE
               MOVE "false" TO RESULT
           END-IF""",
    {"inputs": {"L-TEXT": "123"}, "expect": "true"},
    ws=["       01 WS-I   PIC 9(4).",
        "       01 WS-LEN PIC 9(4).",
        "       01 WS-C   PIC X.",
        "       01 WS-OK  PIC 9."]))

A(custom(
    "ISHEX", "is_hexadecimal", "string",
    [("L-TEXT", "PIC X(50)")], "PIC X(5)",
    ["Check if string contains only 0-9,a-f.",
     ">>> is_hexadecimal('abc')", '"true"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 50 TO WS-LEN
           PERFORM UNTIL WS-LEN = 0
               IF L-TEXT(WS-LEN:1) = SPACE
                   SUBTRACT 1 FROM WS-LEN
               ELSE
                   EXIT PERFORM
               END-IF
           END-PERFORM
           MOVE 1 TO WS-OK
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > WS-LEN
               MOVE L-TEXT(WS-I:1) TO WS-C
               MOVE FUNCTION LOWER-CASE(WS-C) TO WS-LC
               IF WS-LC < "0" OR WS-LC > "9"
                   IF WS-LC < "a" OR WS-LC > "f"
                       MOVE 0 TO WS-OK
                       EXIT PERFORM
                   END-IF
               END-IF
           END-PERFORM
           IF WS-OK = 1
               MOVE "true" TO RESULT
           ELSE
               MOVE "false" TO RESULT
           END-IF""",
    {"inputs": {"L-TEXT": "abc"}, "expect": "true"},
    ws=["       01 WS-I   PIC 9(4).",
        "       01 WS-LEN PIC 9(4).",
        "       01 WS-C   PIC X.",
        "       01 WS-LC  PIC X.",
        "       01 WS-OK  PIC 9."]))

A(custom(
    "LTRIM-ALL", "ltrim_all", "string",
    [("L-TEXT", "PIC X(50)")], "PIC X(50)",
    ["Remove all leading whitespace chars.",
     ">>> ltrim_all('  abc')", '"abc"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 1 TO WS-START
           PERFORM UNTIL WS-START > 50
               MOVE L-TEXT(WS-START:1) TO WS-C
               IF WS-C NOT = SPACE AND WS-C NOT = X"09"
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
    ws=["       01 WS-I     PIC 9(4).",
        "       01 WS-J     PIC 9(4).",
        "       01 WS-C     PIC X.",
        "       01 WS-START PIC 9(4)."]))

A(custom(
    "INDEX-FROM", "index_from", "string",
    [("L-TEXT", "PIC X(50)"), ("L-SUBSTR", "PIC X(10)"),
     ("L-FROM", "PIC 9(4)")], "PIC X(10)",
    ["Find index of substring starting from position.",
     ">>> index_from('hello', 'l', 2)", '"3"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 10 TO WS-SLEN
           PERFORM UNTIL WS-SLEN = 0
               IF L-SUBSTR(WS-SLEN:1) = SPACE
                   SUBTRACT 1 FROM WS-SLEN
               ELSE
                   EXIT PERFORM
               END-IF
           END-PERFORM
           MOVE 0 TO WS-POS
           PERFORM VARYING WS-I FROM L-FROM BY 1 UNTIL WS-I > 50
               IF L-TEXT(WS-I:WS-SLEN) = L-SUBSTR(1:WS-SLEN)
                   MOVE WS-I TO WS-POS
                   EXIT PERFORM
               END-IF
           END-PERFORM
           MOVE WS-POS TO WS-EDIT
           MOVE FUNCTION TRIM(WS-EDIT) TO RESULT""",
    {"inputs": {"L-TEXT": "hello", "L-SUBSTR": "l", "L-FROM": 2}, "expect": "3"},
    ws=["       01 WS-I     PIC 9(4).",
        "       01 WS-SLEN  PIC 9(4).",
        "       01 WS-POS   PIC 9(4).",
        "       01 WS-EDIT  PIC Z(3)9."]))

A(custom(
    "CHUNK-BY", "chunk_string", "string",
    [("L-TEXT", "PIC X(50)"), ("L-SIZE", "PIC 9(4)")], "PIC X(50)",
    ["Split into chunks joined by commas.",
     ">>> chunk_string('abcdef', 2)", '"ab,cd,ef"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 50 TO WS-TLEN
           PERFORM UNTIL WS-TLEN = 0
               IF L-TEXT(WS-TLEN:1) = SPACE
                   SUBTRACT 1 FROM WS-TLEN
               ELSE
                   EXIT PERFORM
               END-IF
           END-PERFORM
           MOVE 1 TO WS-PTR
           MOVE 1 TO WS-I
           PERFORM UNTIL WS-I > WS-TLEN
               IF WS-I > 1
                   MOVE "," TO RESULT(WS-PTR:1)
                   ADD 1 TO WS-PTR
               END-IF
               COMPUTE WS-END = WS-I + L-SIZE - 1
               IF WS-END > WS-TLEN
                   MOVE WS-TLEN TO WS-END
               END-IF
               PERFORM VARYING WS-J FROM WS-I BY 1
                   UNTIL WS-J > WS-END
                   MOVE L-TEXT(WS-J:1) TO RESULT(WS-PTR:1)
                   ADD 1 TO WS-PTR
               END-PERFORM
               COMPUTE WS-I = WS-END + 1
           END-PERFORM""",
    {"inputs": {"L-TEXT": "abcdef", "L-SIZE": 2}, "expect": "ab,cd,ef"},
    ws=["       01 WS-I     PIC 9(4).",
        "       01 WS-J     PIC 9(4).",
        "       01 WS-PTR   PIC 9(4).",
        "       01 WS-TLEN  PIC 9(4).",
        "       01 WS-END   PIC 9(4)."]))

A(custom(
    "REPEAT-TO-LEN", "repeat_to_length", "string",
    [("L-TEXT", "PIC X(30)"), ("L-WIDTH", "PIC 9(4)")], "PIC X(100)",
    ["Repeat string until it reaches width.",
     ">>> repeat_to_length('ab', 5)", '"ababa"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 30 TO WS-LEN
           PERFORM UNTIL WS-LEN = 0
               IF L-TEXT(WS-LEN:1) = SPACE
                   SUBTRACT 1 FROM WS-LEN
               ELSE
                   EXIT PERFORM
               END-IF
           END-PERFORM
           MOVE 1 TO WS-J
           PERFORM UNTIL WS-J > L-WIDTH
               PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > WS-LEN
                   IF WS-J > L-WIDTH
                       EXIT PERFORM
                   END-IF
                   MOVE L-TEXT(WS-I:1) TO RESULT(WS-J:1)
                   ADD 1 TO WS-J
               END-PERFORM
           END-PERFORM""",
    {"inputs": {"L-TEXT": "ab", "L-WIDTH": 5}, "expect": "ababa"},
    ws=["       01 WS-I   PIC 9(4).",
        "       01 WS-J   PIC 9(4).",
        "       01 WS-LEN PIC 9(4)."]))

A(custom(
    "UNIQUE-CHARS", "unique_chars", "string",
    [("L-TEXT", "PIC X(50)")], "PIC X(50)",
    ["Extract unique characters in order.",
     ">>> unique_chars('aabbcc')", '"abc"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 1 TO WS-J
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 50
               MOVE L-TEXT(WS-I:1) TO WS-C
               IF WS-C = SPACE
                   EXIT PERFORM
               END-IF
               MOVE 1 TO WS-FOUND
               PERFORM VARYING WS-K FROM 1 BY 1 UNTIL WS-K >= WS-J
                   IF RESULT(WS-K:1) = WS-C
                       MOVE 0 TO WS-FOUND
                       EXIT PERFORM
                   END-IF
               END-PERFORM
               IF WS-FOUND = 1
                   MOVE WS-C TO RESULT(WS-J:1)
                   ADD 1 TO WS-J
               END-IF
           END-PERFORM""",
    {"inputs": {"L-TEXT": "aabbcc"}, "expect": "abc"},
    ws=["       01 WS-I     PIC 9(4).",
        "       01 WS-J     PIC 9(4).",
        "       01 WS-K     PIC 9(4).",
        "       01 WS-C     PIC X.",
        "       01 WS-FOUND PIC 9."]))

A(custom(
    "ISSPACE", "is_whitespace", "string",
    [("L-TEXT", "PIC X(50)")], "PIC X(5)",
    ["Check if string is all whitespace.",
     ">>> is_whitespace('   ')", '"true"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 1 TO WS-OK
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 50
               MOVE L-TEXT(WS-I:1) TO WS-C
               IF WS-C NOT = SPACE AND WS-C NOT = X"09"
                   MOVE 0 TO WS-OK
                   EXIT PERFORM
               END-IF
           END-PERFORM
           IF WS-OK = 1
               MOVE "true" TO RESULT
           ELSE
               MOVE "false" TO RESULT
           END-IF""",
    {"inputs": {"L-TEXT": "   "}, "expect": "true"},
    ws=["       01 WS-I  PIC 9(4).",
        "       01 WS-C  PIC X.",
        "       01 WS-OK PIC 9."]))

# ── Batch 6: 5 archetipi finali per reaching 111 ─────────────────────────
A(custom(
    "SLICE", "slice_string", "string",
    [("L-TEXT", "PIC X(50)"), ("L-START", "PIC 9(4)"),
     ("L-END", "PIC 9(4)")], "PIC X(50)",
    ["Return slice from start to end (exclusive, 0-indexed).",
     ">>> slice_string('hello', 1, 3)", '"el"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 1 TO WS-J
           COMPUTE WS-START = L-START + 1
           PERFORM VARYING WS-I FROM WS-START BY 1
               UNTIL WS-I > L-END
               MOVE L-TEXT(WS-I:1) TO RESULT(WS-J:1)
               ADD 1 TO WS-J
           END-PERFORM""",
    {"inputs": {"L-TEXT": "hello", "L-START": 1, "L-END": 3}, "expect": "el"},
    ws=["       01 WS-I     PIC 9(4).",
        "       01 WS-J     PIC 9(4).",
        "       01 WS-START PIC 9(4)."]))

A(custom(
    "EXTRACT-NUMS", "extract_numbers", "string",
    [("L-TEXT", "PIC X(50)")], "PIC X(50)",
    ["Extract all numeric characters.",
     ">>> extract_numbers('a1b2c3')", '"123"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 1 TO WS-J
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 50
               MOVE L-TEXT(WS-I:1) TO WS-C
               IF WS-C = SPACE
                   EXIT PERFORM
               END-IF
               IF WS-C >= "0" AND WS-C <= "9"
                   MOVE WS-C TO RESULT(WS-J:1)
                   ADD 1 TO WS-J
               END-IF
           END-PERFORM""",
    {"inputs": {"L-TEXT": "a1b2c3"}, "expect": "123"},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-J PIC 9(4).",
        "       01 WS-C PIC X."]))

A(custom(
    "COUNT-WORDS", "count_space_sep", "string",
    [("L-TEXT", "PIC X(50)")], "PIC X(10)",
    ["Count words separated by spaces.",
     ">>> count_space_sep('a  b   c')", '"3"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 0 TO WS-COUNT
           MOVE 0 TO WS-IN-WORD
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 50
               MOVE L-TEXT(WS-I:1) TO WS-C
               IF WS-C = SPACE
                   IF WS-IN-WORD = 1
                       ADD 1 TO WS-COUNT
                       MOVE 0 TO WS-IN-WORD
                   END-IF
               ELSE
                   MOVE 1 TO WS-IN-WORD
               END-IF
           END-PERFORM
           IF WS-IN-WORD = 1
               ADD 1 TO WS-COUNT
           END-IF
           MOVE WS-COUNT TO WS-EDIT
           MOVE FUNCTION TRIM(WS-EDIT) TO RESULT""",
    {"inputs": {"L-TEXT": "a  b   c"}, "expect": "3"},
    ws=["       01 WS-I       PIC 9(4).",
        "       01 WS-COUNT   PIC 9(4).",
        "       01 WS-C       PIC X.",
        "       01 WS-IN-WORD PIC 9.",
        "       01 WS-EDIT    PIC Z(3)9."]))

A(custom(
    "SPLIT-NTH", "nth_word", "string",
    [("L-TEXT", "PIC X(50)"), ("L-N", "PIC 9(4)")], "PIC X(50)",
    ["Return the nth word (1-indexed).",
     ">>> nth_word('a b c', 2)", '"b"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 1 TO WS-WORD-NUM
           MOVE 1 TO WS-J
           MOVE 0 TO WS-IN-WORD
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 50
               MOVE L-TEXT(WS-I:1) TO WS-C
               IF WS-C = SPACE
                   IF WS-IN-WORD = 1
                       ADD 1 TO WS-WORD-NUM
                       MOVE 0 TO WS-IN-WORD
                   END-IF
               ELSE
                   IF WS-WORD-NUM = L-N
                       MOVE WS-C TO RESULT(WS-J:1)
                       ADD 1 TO WS-J
                   END-IF
                   MOVE 1 TO WS-IN-WORD
               END-IF
           END-PERFORM""",
    {"inputs": {"L-TEXT": "a b c", "L-N": 2}, "expect": "b"},
    ws=["       01 WS-I        PIC 9(4).",
        "       01 WS-J        PIC 9(4).",
        "       01 WS-C        PIC X.",
        "       01 WS-WORD-NUM PIC 9(4).",
        "       01 WS-IN-WORD  PIC 9."]))

A(custom(
    "REMOVE-SUFFIX-CH", "remove_last_char", "string",
    [("L-TEXT", "PIC X(50)"), ("L-CH", "PIC X")], "PIC X(50)",
    ["Remove last occurrence of character.",
     ">>> remove_last_char('aabaa', 'a')", '"aaba"'],
    """\
           MOVE SPACES TO RESULT
           MOVE 50 TO WS-LEN
           PERFORM UNTIL WS-LEN = 0
               IF L-TEXT(WS-LEN:1) = SPACE
                   SUBTRACT 1 FROM WS-LEN
               ELSE
                   EXIT PERFORM
               END-IF
           END-PERFORM
           MOVE 0 TO WS-POS
           PERFORM VARYING WS-I FROM WS-LEN BY -1 UNTIL WS-I < 1
               IF L-TEXT(WS-I:1) = L-CH
                   MOVE WS-I TO WS-POS
                   EXIT PERFORM
               END-IF
           END-PERFORM
           MOVE 1 TO WS-J
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > WS-LEN
               IF WS-I NOT = WS-POS
                   MOVE L-TEXT(WS-I:1) TO RESULT(WS-J:1)
                   ADD 1 TO WS-J
               END-IF
           END-PERFORM""",
    {"inputs": {"L-TEXT": "aabaa", "L-CH": "a"}, "expect": "aaba"},
    ws=["       01 WS-I   PIC 9(4).",
        "       01 WS-J   PIC 9(4).",
        "       01 WS-LEN PIC 9(4).",
        "       01 WS-POS PIC 9(4)."]))


if __name__ == "__main__":
    from harness import run_one
    ok = 0
    for s in STRINGS:
        r, msg = run_one(s)
        ok += r
        print(f"{'PASS' if r else 'FAIL'}  {s['program_id']:9} {msg}")
    print(f"\n{ok}/{len(STRINGS)} archetipi stringa validati (runtime)")
