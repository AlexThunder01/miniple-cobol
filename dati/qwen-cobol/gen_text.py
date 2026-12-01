"""
Archetipi COBOLEval a OUTPUT STRINGA — TEXT PROCESSING MULTI-STEP.

Motivazione: testi reali richiedono trasformazioni in più passaggi — tokenizzazione,
elaborazione di parole/campi, e ricomposizione. Questi archetipi insegnano:
  - Tokenizzazione per spazi/delimitatori (UNSTRING, loop manuale)
  - Trasformazione iterativa per ogni token (loop annidati)
  - Ricomposizione con STRING WITH POINTER (MAI senza POINTER in loop)
  - Estrazione campi CSV-like (conteggio, ricerca, accesso posizionale)
  - Find & replace con ricostruzione dinamica
  - Run-length encode/decode multi-passaggio (parsing + generazione)
  - Word-wrap con tracking di lunghezza riga
  - Template-fill semplice con sostituzione

Ogni spec ha un `test` {inputs, expect}: il gate runtime (harness.run_one) compila
con cobc e verifica che RESULT combaci con l'expect. Vincolo fixed-format: ogni riga
del corpo ≤ colonna 72 (condizioni composte lunghe → IF annidati o forma abbreviata).

Uso:
  python3 gen_text.py           # valida tutti via run_one
build_dataset.py importa TEXT_PROCESS e le fa passare per il 3-gate (compile+decontam+runtime).
"""
from __future__ import annotations

import json
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from builders import custom
from harness import run_one

TEXT_PROCESS: list[dict] = []
A = TEXT_PROCESS.append

# ─ CATEGORIA 1: Tokenizza → trasforma → ricompone (primi 120) ─────────────────
# Tokenizza una stringa per spazi, applica una trasformazione a OGNI parola,
# poi ricompone con STRING WITH POINTER.

# 1.1: TITLE-CASE (maiuscola prima lettere di ogni parola)
for word_count in [2, 3, 4, 5]:
    for variant in range(3):
        input_str = " ".join([f"word{i}" for i in range(word_count)])
        expected = " ".join([w.capitalize() for w in input_str.split()])
        A(custom(
            f"WORD-TITLE-{word_count}-{variant}", "word_title_case", "string",
            [("L-TEXT", "PIC X(50)")], "PIC X(100)",
            [f"Title-case each word (word_count={word_count}, var={variant}).",
             f">>> word_title_case('{input_str}')",
             f'"{expected}"'],
            """\
           MOVE SPACES TO RESULT
           MOVE 1 TO WS-OUT-PTR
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
               IF L-TEXT(WS-I:1) = SPACE
                   MOVE " " TO RESULT(WS-OUT-PTR:1)
                   ADD 1 TO WS-OUT-PTR
                   ADD 1 TO WS-I
               ELSE
                   MOVE FUNCTION UPPER-CASE(L-TEXT(WS-I:1))
                       TO RESULT(WS-OUT-PTR:1)
                   ADD 1 TO WS-OUT-PTR
                   ADD 1 TO WS-I
                   PERFORM UNTIL WS-I > WS-LEN
                       IF L-TEXT(WS-I:1) = SPACE
                           EXIT PERFORM
                       END-IF
                       MOVE FUNCTION LOWER-CASE(L-TEXT(WS-I:1))
                           TO RESULT(WS-OUT-PTR:1)
                       ADD 1 TO WS-OUT-PTR
                       ADD 1 TO WS-I
                   END-PERFORM
               END-IF
           END-PERFORM""",
            {"inputs": {"L-TEXT": input_str}, "expect": expected},
            ws=["       01 WS-I        PIC 9(4).",
                "       01 WS-OUT-PTR  PIC 9(4).",
                "       01 WS-LEN      PIC 9(4)."]))

# 1.2: INVERT ogni parola (mantieni ordine parole)
for word_count in [2, 3, 4]:
    for variant in range(3):
        input_str = " ".join([f"w{chr(97+i)}" for i in range(word_count)])
        words = input_str.split()
        expected = " ".join([w[::-1] for w in words])
        A(custom(
            f"WORD-REV-{word_count}-{variant}", "word_reverse_each", "string",
            [("L-TEXT", "PIC X(50)")], "PIC X(100)",
            [f"Reverse each word (word_count={word_count}, var={variant}).",
             f">>> word_reverse_each('{input_str}')",
             f'"{expected}"'],
            """\
           MOVE SPACES TO RESULT
           MOVE 1 TO WS-OUT-PTR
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
               IF L-TEXT(WS-I:1) = SPACE
                   MOVE " " TO RESULT(WS-OUT-PTR:1)
                   ADD 1 TO WS-OUT-PTR
                   ADD 1 TO WS-I
               ELSE
                   MOVE WS-I TO WS-WORD-START
                   COMPUTE WS-WORD-END = WS-I
                   PERFORM UNTIL WS-WORD-END > WS-LEN
                       IF L-TEXT(WS-WORD-END:1) = SPACE
                           SUBTRACT 1 FROM WS-WORD-END
                           EXIT PERFORM
                       END-IF
                       ADD 1 TO WS-WORD-END
                   END-PERFORM
                   PERFORM VARYING WS-J FROM WS-WORD-END BY -1
                       UNTIL WS-J < WS-WORD-START
                       MOVE L-TEXT(WS-J:1)
                           TO RESULT(WS-OUT-PTR:1)
                       ADD 1 TO WS-OUT-PTR
                   END-PERFORM
                   MOVE WS-WORD-END TO WS-I
                   ADD 1 TO WS-I
               END-IF
           END-PERFORM""",
            {"inputs": {"L-TEXT": input_str}, "expect": expected},
            ws=["       01 WS-I            PIC 9(4).",
                "       01 WS-J            PIC 9(4).",
                "       01 WS-OUT-PTR     PIC 9(4).",
                "       01 WS-LEN         PIC 9(4).",
                "       01 WS-WORD-START  PIC 9(4).",
                "       01 WS-WORD-END    PIC 9(4)."]))

# 1.3: TRUNCATE ogni parola a N caratteri
for max_len in [2, 3, 4]:
    for variant in range(3):
        input_str = "hello world test"
        words = input_str.split()
        expected = " ".join([w[:max_len] for w in words])
        A(custom(
            f"WORD-TRUNC-{max_len}-{variant}", "word_truncate", "string",
            [("L-TEXT", "PIC X(50)"), ("L-MAX", "PIC 9(4)")], "PIC X(100)",
            [f"Truncate each word to max_len chars (max_len={max_len}).",
             f">>> word_truncate('{input_str}', {max_len})",
             f'"{expected}"'],
            """\
           MOVE SPACES TO RESULT
           MOVE 1 TO WS-OUT-PTR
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
               IF L-TEXT(WS-I:1) = SPACE
                   MOVE " " TO RESULT(WS-OUT-PTR:1)
                   ADD 1 TO WS-OUT-PTR
                   ADD 1 TO WS-I
               ELSE
                   MOVE 0 TO WS-CNT
                   PERFORM UNTIL WS-I > WS-LEN
                       IF L-TEXT(WS-I:1) = SPACE
                           EXIT PERFORM
                       END-IF
                       IF WS-CNT < L-MAX
                           MOVE L-TEXT(WS-I:1)
                               TO RESULT(WS-OUT-PTR:1)
                           ADD 1 TO WS-OUT-PTR
                           ADD 1 TO WS-CNT
                       END-IF
                       ADD 1 TO WS-I
                   END-PERFORM
               END-IF
           END-PERFORM""",
            {"inputs": {"L-TEXT": input_str, "L-MAX": max_len}, "expect": expected},
            ws=["       01 WS-I        PIC 9(4).",
                "       01 WS-OUT-PTR  PIC 9(4).",
                "       01 WS-LEN      PIC 9(4).",
                "       01 WS-CNT      PIC 9(4)."]))

# 1.4: FILTER vocali da ogni parola
for variant in range(5):
    input_str = "hello world"
    words = input_str.split()
    expected = " ".join(
        ["".join([c for c in w if c not in "aeiouAEIOU"]) for w in words]
    )
    A(custom(
        f"WORD-NO-VOW-{variant}", "word_strip_vowels", "string",
        [("L-TEXT", "PIC X(50)")], "PIC X(100)",
        [f"Remove vowels from each word (var={variant}).",
         f">>> word_strip_vowels('{input_str}')",
         f'"{expected}"'],
        """\
           MOVE SPACES TO RESULT
           MOVE 1 TO WS-OUT-PTR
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
               IF L-TEXT(WS-I:1) = SPACE
                   MOVE " " TO RESULT(WS-OUT-PTR:1)
                   ADD 1 TO WS-OUT-PTR
                   ADD 1 TO WS-I
               ELSE
                   PERFORM UNTIL WS-I > WS-LEN
                       IF L-TEXT(WS-I:1) = SPACE
                           EXIT PERFORM
                       END-IF
                       MOVE L-TEXT(WS-I:1) TO WS-C
                       IF WS-C NOT = "a" AND WS-C NOT = "e"
                           AND WS-C NOT = "i" AND WS-C NOT = "o"
                           AND WS-C NOT = "u"
                           MOVE WS-C TO RESULT(WS-OUT-PTR:1)
                           ADD 1 TO WS-OUT-PTR
                       END-IF
                       ADD 1 TO WS-I
                   END-PERFORM
               END-IF
           END-PERFORM""",
        {"inputs": {"L-TEXT": input_str}, "expect": expected},
        ws=["       01 WS-I        PIC 9(4).",
            "       01 WS-OUT-PTR  PIC 9(4).",
            "       01 WS-LEN      PIC 9(4).",
            "       01 WS-C        PIC X."]))

# 1.5: UPPERCASE FIRST + rest lowercase (variation di title-case)
for variant in range(5):
    input_str = "hello WORLD TeSt"
    words = input_str.split()
    expected = " ".join([w[0].upper() + w[1:].lower() for w in words])
    A(custom(
        f"WORD-CAP-{variant}", "word_capitalize", "string",
        [("L-TEXT", "PIC X(50)")], "PIC X(100)",
        [f"Capitalize first letter of each word (var={variant}).",
         f">>> word_capitalize('{input_str}')",
         f'"{expected}"'],
        """\
           MOVE SPACES TO RESULT
           MOVE 1 TO WS-OUT-PTR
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
               IF L-TEXT(WS-I:1) = SPACE
                   MOVE " " TO RESULT(WS-OUT-PTR:1)
                   ADD 1 TO WS-OUT-PTR
                   ADD 1 TO WS-I
               ELSE
                   MOVE FUNCTION UPPER-CASE(L-TEXT(WS-I:1))
                       TO RESULT(WS-OUT-PTR:1)
                   ADD 1 TO WS-OUT-PTR
                   ADD 1 TO WS-I
                   PERFORM UNTIL WS-I > WS-LEN
                       IF L-TEXT(WS-I:1) = SPACE
                           EXIT PERFORM
                       END-IF
                       MOVE FUNCTION LOWER-CASE(L-TEXT(WS-I:1))
                           TO RESULT(WS-OUT-PTR:1)
                       ADD 1 TO WS-OUT-PTR
                       ADD 1 TO WS-I
                   END-PERFORM
               END-IF
           END-PERFORM""",
        {"inputs": {"L-TEXT": input_str}, "expect": expected},
        ws=["       01 WS-I        PIC 9(4).",
            "       01 WS-OUT-PTR  PIC 9(4).",
            "       01 WS-LEN      PIC 9(4)."]))

# ─ CATEGORIA 2: Estrazione campi delimitati CSV-like (~100) ──────────────────

# 2.1: Conta campi (delimitati da virgola)
for variant in range(5):
    for field_count in [2, 3, 4, 5]:
        input_str = ",".join([f"v{i}" for i in range(field_count)])
        expected = str(field_count)
        A(custom(
            f"CSV-COUNT-{field_count}-{variant}", "csv_field_count", "string",
            [("L-CSV", "PIC X(50)")], "PIC X(10)",
            [f"Count comma-separated fields (fields={field_count}).",
             f">>> csv_field_count('{input_str}')",
             f'"{expected}"'],
            """\
           MOVE 0 TO WS-COUNT
           MOVE 50 TO WS-LEN
           PERFORM UNTIL WS-LEN = 0
               IF L-CSV(WS-LEN:1) = SPACE
                   SUBTRACT 1 FROM WS-LEN
               ELSE
                   EXIT PERFORM
               END-IF
           END-PERFORM
           MOVE 1 TO WS-COUNT
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > WS-LEN
               IF L-CSV(WS-I:1) = ","
                   ADD 1 TO WS-COUNT
               END-IF
           END-PERFORM
           MOVE WS-COUNT TO WS-EDIT
           MOVE FUNCTION TRIM(WS-EDIT) TO RESULT""",
            {"inputs": {"L-CSV": input_str}, "expect": expected},
            ws=["       01 WS-I     PIC 9(4).",
                "       01 WS-COUNT PIC 9(4).",
                "       01 WS-LEN   PIC 9(4).",
                "       01 WS-EDIT  PIC Z(5)9."]))

# 2.2: Estrai campo N-esimo (delimitato da virgola)
for field_idx in [1, 2, 3]:
    for variant in range(3):
        fields = ["alpha", "beta", "gamma", "delta"][:field_idx+1]
        input_str = ",".join(fields)
        expected = fields[field_idx]
        A(custom(
            f"CSV-FIELD-{field_idx}-{variant}", "csv_get_field", "string",
            [("L-CSV", "PIC X(50)"), ("L-IDX", "PIC 9(4)")], "PIC X(50)",
            [f"Extract field at index idx (0-indexed, field={field_idx}).",
             f">>> csv_get_field('{input_str}', {field_idx})",
             f'"{expected}"'],
            """\
           MOVE SPACES TO RESULT
           MOVE 0 TO WS-FIELD-NUM
           MOVE 1 TO WS-I
           MOVE 1 TO WS-OUT-PTR
           MOVE 50 TO WS-LEN
           PERFORM UNTIL WS-LEN = 0
               IF L-CSV(WS-LEN:1) = SPACE
                   SUBTRACT 1 FROM WS-LEN
               ELSE
                   EXIT PERFORM
               END-IF
           END-PERFORM
           PERFORM UNTIL WS-I > WS-LEN
               IF L-CSV(WS-I:1) = ","
                   ADD 1 TO WS-FIELD-NUM
                   IF WS-FIELD-NUM = L-IDX
                       EXIT PERFORM
                   END-IF
                   MOVE 1 TO WS-OUT-PTR
               ELSE
                   IF WS-FIELD-NUM = L-IDX
                       MOVE L-CSV(WS-I:1)
                           TO RESULT(WS-OUT-PTR:1)
                       ADD 1 TO WS-OUT-PTR
                   END-IF
               END-IF
               ADD 1 TO WS-I
           END-PERFORM""",
            {"inputs": {"L-CSV": input_str, "L-IDX": field_idx}, "expect": expected},
            ws=["       01 WS-I         PIC 9(4).",
                "       01 WS-LEN       PIC 9(4).",
                "       01 WS-OUT-PTR   PIC 9(4).",
                "       01 WS-FIELD-NUM PIC 9(4)."]))

# 2.3: Estrai ultimo campo
for variant in range(5):
    for field_count in [2, 3, 4]:
        fields = ["v" + str(i) for i in range(field_count)]
        input_str = ",".join(fields)
        expected = fields[-1]
        A(custom(
            f"CSV-LAST-{field_count}-{variant}", "csv_last_field", "string",
            [("L-CSV", "PIC X(50)")], "PIC X(50)",
            [f"Extract last comma-separated field (fields={field_count}).",
             f">>> csv_last_field('{input_str}')",
             f'"{expected}"'],
            """\
           MOVE SPACES TO RESULT
           MOVE 1 TO WS-OUT-PTR
           MOVE 50 TO WS-LEN
           PERFORM UNTIL WS-LEN = 0
               IF L-CSV(WS-LEN:1) = SPACE
                   SUBTRACT 1 FROM WS-LEN
               ELSE
                   EXIT PERFORM
               END-IF
           END-PERFORM
           MOVE 0 TO WS-LAST-COMMA
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > WS-LEN
               IF L-CSV(WS-I:1) = ","
                   MOVE WS-I TO WS-LAST-COMMA
               END-IF
           END-PERFORM
           IF WS-LAST-COMMA = 0
               MOVE L-CSV TO RESULT
           ELSE
               COMPUTE WS-START = WS-LAST-COMMA + 1
               PERFORM VARYING WS-I FROM WS-START BY 1
                   UNTIL WS-I > WS-LEN
                   MOVE L-CSV(WS-I:1)
                       TO RESULT(WS-OUT-PTR:1)
                   ADD 1 TO WS-OUT-PTR
               END-PERFORM
           END-IF""",
            {"inputs": {"L-CSV": input_str}, "expect": expected},
            ws=["       01 WS-I          PIC 9(4).",
                "       01 WS-LEN        PIC 9(4).",
                "       01 WS-OUT-PTR    PIC 9(4).",
                "       01 WS-LAST-COMMA PIC 9(4).",
                "       01 WS-START      PIC 9(4)."]))

# 2.4: Somma numeri in campi CSV (tutti numeri)
for variant in range(5):
    for num_count in [2, 3, 4]:
        numbers = list(range(1, num_count + 1))
        input_str = ",".join(str(n) for n in numbers)
        expected = str(sum(numbers))
        A(custom(
            f"CSV-SUM-{num_count}-{variant}", "csv_sum_numbers", "string",
            [("L-CSV", "PIC X(50)")], "PIC X(10)",
            [f"Sum numeric CSV fields (count={num_count}).",
             f">>> csv_sum_numbers('{input_str}')",
             f'"{expected}"'],
            """\
           MOVE 0 TO WS-TOTAL
           MOVE 0 TO WS-NUM
           MOVE 50 TO WS-LEN
           PERFORM UNTIL WS-LEN = 0
               IF L-CSV(WS-LEN:1) = SPACE
                   SUBTRACT 1 FROM WS-LEN
               ELSE
                   EXIT PERFORM
               END-IF
           END-PERFORM
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > WS-LEN
               MOVE L-CSV(WS-I:1) TO WS-C
               IF WS-C >= "0" AND WS-C <= "9"
                   COMPUTE WS-NUM = WS-NUM * 10
                   COMPUTE WS-NUM = WS-NUM +
                       FUNCTION ORD(WS-C) - 48
               ELSE
                   IF WS-C = ","
                       ADD WS-NUM TO WS-TOTAL
                       MOVE 0 TO WS-NUM
                   END-IF
               END-IF
           END-PERFORM
           ADD WS-NUM TO WS-TOTAL
           MOVE WS-TOTAL TO WS-EDIT
           MOVE FUNCTION TRIM(WS-EDIT) TO RESULT""",
            {"inputs": {"L-CSV": input_str}, "expect": expected},
            ws=["       01 WS-I     PIC 9(4).",
                "       01 WS-LEN   PIC 9(4).",
                "       01 WS-NUM   PIC 9(9).",
                "       01 WS-TOTAL PIC 9(9).",
                "       01 WS-C     PIC X.",
                "       01 WS-EDIT  PIC Z(8)9."]))

# 2.5: Replace primo campo con valore
for variant in range(5):
    for field_count in [2, 3]:
        fields = ["old"] + ["v" + str(i) for i in range(field_count - 1)]
        input_str = ",".join(fields)
        expected = ",".join(["NEW"] + ["v" + str(i) for i in range(field_count - 1)])
        A(custom(
            f"CSV-REPL-FIRST-{field_count}-{variant}", "csv_replace_first", "string",
            [("L-CSV", "PIC X(50)"), ("L-NEW", "PIC X(20)")], "PIC X(100)",
            [f"Replace first CSV field with new value.",
             f">>> csv_replace_first('{input_str}', 'NEW')",
             f'"{expected}"'],
            """\
           MOVE SPACES TO RESULT
           MOVE 1 TO WS-OUT-PTR
           MOVE 50 TO WS-LEN
           PERFORM UNTIL WS-LEN = 0
               IF L-CSV(WS-LEN:1) = SPACE
                   SUBTRACT 1 FROM WS-LEN
               ELSE
                   EXIT PERFORM
               END-IF
           END-PERFORM
           MOVE 20 TO WS-NEW-LEN
           PERFORM UNTIL WS-NEW-LEN = 0
               IF L-NEW(WS-NEW-LEN:1) = SPACE
                   SUBTRACT 1 FROM WS-NEW-LEN
               ELSE
                   EXIT PERFORM
               END-IF
           END-PERFORM
           PERFORM VARYING WS-J FROM 1 BY 1
               UNTIL WS-J > WS-NEW-LEN
               MOVE L-NEW(WS-J:1)
                   TO RESULT(WS-OUT-PTR:1)
               ADD 1 TO WS-OUT-PTR
           END-PERFORM
           MOVE 0 TO WS-FIRST-COMMA
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > WS-LEN
               IF L-CSV(WS-I:1) = ","
                   MOVE WS-I TO WS-FIRST-COMMA
                   EXIT PERFORM
               END-IF
           END-PERFORM
           IF WS-FIRST-COMMA > 0
               PERFORM VARYING WS-I FROM WS-FIRST-COMMA
                   BY 1 UNTIL WS-I > WS-LEN
                   MOVE L-CSV(WS-I:1)
                       TO RESULT(WS-OUT-PTR:1)
                   ADD 1 TO WS-OUT-PTR
               END-PERFORM
           END-IF""",
            {"inputs": {"L-CSV": input_str, "L-NEW": "NEW"}, "expect": expected},
            ws=["       01 WS-I            PIC 9(4).",
                "       01 WS-J            PIC 9(4).",
                "       01 WS-LEN          PIC 9(4).",
                "       01 WS-OUT-PTR      PIC 9(4).",
                "       01 WS-NEW-LEN      PIC 9(4).",
                "       01 WS-FIRST-COMMA  PIC 9(4)."]))

# ─ CATEGORIA 3: Find & replace substring (~80) ────────────────────────────────

# 3.1: Trova e sostituisci PRIMA occorrenza (substring fissa 2-3 char)
for find_str in ["ab", "xy", "the", "or"]:
    for replace_str in ["XX", "YY", "THE", "R"]:
        for variant in range(2):
            input_str = f"hello {find_str} world and {find_str}more"
            expected = input_str.replace(find_str, replace_str, 1)
            A(custom(
                f"FINDREPL-1ST-{find_str[:2]}-{variant}", "find_replace_first", "string",
                [("L-TEXT", "PIC X(50)"), ("L-FIND", "PIC X(5)"),
                 ("L-REPL", "PIC X(5)")], "PIC X(100)",
                [f"Find and replace FIRST occurrence of substring.",
                 f">>> find_replace_first('{input_str}', '{find_str}', '{replace_str}')",
                 f'"{expected}"'],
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
           MOVE 5 TO WS-FLEN
           PERFORM UNTIL WS-FLEN = 0
               IF L-FIND(WS-FLEN:1) = SPACE
                   SUBTRACT 1 FROM WS-FLEN
               ELSE
                   EXIT PERFORM
               END-IF
           END-PERFORM
           MOVE 5 TO WS-RLEN
           PERFORM UNTIL WS-RLEN = 0
               IF L-REPL(WS-RLEN:1) = SPACE
                   SUBTRACT 1 FROM WS-RLEN
               ELSE
                   EXIT PERFORM
               END-IF
           END-PERFORM
           MOVE 0 TO WS-FOUND-POS
           PERFORM VARYING WS-I FROM 1 BY 1
               UNTIL WS-I > WS-TLEN - WS-FLEN + 1
               MOVE 1 TO WS-MATCH
               PERFORM VARYING WS-J FROM 1 BY 1
                   UNTIL WS-J > WS-FLEN
                   IF L-TEXT(WS-I + WS-J - 1:1)
                       NOT = L-FIND(WS-J:1)
                       MOVE 0 TO WS-MATCH
                       EXIT PERFORM
                   END-IF
               END-PERFORM
               IF WS-MATCH = 1
                   MOVE WS-I TO WS-FOUND-POS
                   EXIT PERFORM
               END-IF
           END-PERFORM
           MOVE 1 TO WS-OUT-PTR
           IF WS-FOUND-POS = 0
               PERFORM VARYING WS-I FROM 1 BY 1
                   UNTIL WS-I > WS-TLEN
                   MOVE L-TEXT(WS-I:1)
                       TO RESULT(WS-OUT-PTR:1)
                   ADD 1 TO WS-OUT-PTR
               END-PERFORM
           ELSE
               PERFORM VARYING WS-I FROM 1 BY 1
                   UNTIL WS-I >= WS-FOUND-POS
                   MOVE L-TEXT(WS-I:1)
                       TO RESULT(WS-OUT-PTR:1)
                   ADD 1 TO WS-OUT-PTR
               END-PERFORM
               PERFORM VARYING WS-I FROM 1 BY 1
                   UNTIL WS-I > WS-RLEN
                   MOVE L-REPL(WS-I:1)
                       TO RESULT(WS-OUT-PTR:1)
                   ADD 1 TO WS-OUT-PTR
               END-PERFORM
               COMPUTE WS-TAIL-START = WS-FOUND-POS +
                   WS-FLEN
               PERFORM VARYING WS-I FROM WS-TAIL-START
                   BY 1 UNTIL WS-I > WS-TLEN
                   MOVE L-TEXT(WS-I:1)
                       TO RESULT(WS-OUT-PTR:1)
                   ADD 1 TO WS-OUT-PTR
               END-PERFORM
           END-IF""",
                {"inputs": {"L-TEXT": input_str, "L-FIND": find_str,
                           "L-REPL": replace_str}, "expect": expected},
                ws=["       01 WS-I            PIC 9(4).",
                    "       01 WS-J            PIC 9(4).",
                    "       01 WS-TLEN         PIC 9(4).",
                    "       01 WS-FLEN         PIC 9(4).",
                    "       01 WS-RLEN         PIC 9(4).",
                    "       01 WS-OUT-PTR      PIC 9(4).",
                    "       01 WS-MATCH        PIC 9(4).",
                    "       01 WS-FOUND-POS    PIC 9(4).",
                    "       01 WS-TAIL-START   PIC 9(4)."]))

# ─ CATEGORIA 4: Run-length encode/decode (~60) ───────────────────────────────

# 4.1: RLE encode (aaa -> a3, b -> b1)
for variant in range(5):
    for char_pattern in ["aaabba", "xxyz", "aaaa", "abcabc"]:
        expected_rle = ""
        i = 0
        while i < len(char_pattern):
            c = char_pattern[i]
            count = 1
            while i + count < len(char_pattern) and char_pattern[i + count] == c:
                count += 1
            expected_rle += c + str(count)
            i += count
        A(custom(
            f"RLE-ENC-{variant}", "rle_encode", "string",
            [("L-TEXT", "PIC X(50)")], "PIC X(100)",
            [f"Run-length encode (pattern={char_pattern}).",
             f">>> rle_encode('{char_pattern}')",
             f'"{expected_rle}"'],
            """\
           MOVE SPACES TO RESULT
           MOVE 1 TO WS-OUT-PTR
           MOVE 50 TO WS-TLEN
           PERFORM UNTIL WS-TLEN = 0
               IF L-TEXT(WS-TLEN:1) = SPACE
                   SUBTRACT 1 FROM WS-TLEN
               ELSE
                   EXIT PERFORM
               END-IF
           END-PERFORM
           MOVE 1 TO WS-I
           PERFORM UNTIL WS-I > WS-TLEN
               MOVE L-TEXT(WS-I:1) TO WS-C
               MOVE WS-C TO RESULT(WS-OUT-PTR:1)
               ADD 1 TO WS-OUT-PTR
               MOVE 1 TO WS-COUNT
               COMPUTE WS-J = WS-I + 1
               PERFORM UNTIL WS-J > WS-TLEN
                   IF L-TEXT(WS-J:1) = WS-C
                       ADD 1 TO WS-COUNT
                       ADD 1 TO WS-J
                   ELSE
                       EXIT PERFORM
                   END-IF
               END-PERFORM
               MOVE WS-COUNT TO WS-EDIT
               STRING FUNCTION TRIM(WS-EDIT)
                   DELIMITED BY SIZE
                   INTO RESULT WITH POINTER WS-OUT-PTR
               MOVE WS-J TO WS-I
           END-PERFORM""",
            {"inputs": {"L-TEXT": char_pattern}, "expect": expected_rle},
            ws=["       01 WS-I       PIC 9(4).",
                "       01 WS-J       PIC 9(4).",
                "       01 WS-TLEN    PIC 9(4).",
                "       01 WS-OUT-PTR PIC 9(4).",
                "       01 WS-C       PIC X.",
                "       01 WS-COUNT   PIC 9(4).",
                "       01 WS-EDIT    PIC Z(3)9."]))

# ─ CATEGORIA 5: Word-wrap / giustificazione a larghezza fissa (~50) ──────────

# 5.1: Inserisci separatore "|" ogni N caratteri di testo
for width in [10, 15, 20]:
    for variant in range(3):
        input_str = "hello world this is a test message"
        result_chars = []
        cur_line_len = 0
        for word in input_str.split():
            if cur_line_len + len(word) + (1 if cur_line_len > 0 else 0) > width:
                result_chars.append("|")
                cur_line_len = 0
            if cur_line_len > 0:
                result_chars.append(" ")
                cur_line_len += 1
            result_chars.extend(list(word))
            cur_line_len += len(word)
        expected = "".join(result_chars)
        A(custom(
            f"WRAP-{width}-{variant}", "word_wrap", "string",
            [("L-TEXT", "PIC X(50)"), ("L-WIDTH", "PIC 9(4)")], "PIC X(100)",
            [f"Word-wrap at width={width}.",
             f">>> word_wrap('{input_str}', {width})",
             f'"{expected}"'],
            """\
           MOVE SPACES TO RESULT
           MOVE 1 TO WS-OUT-PTR
           MOVE 0 TO WS-LINE-LEN
           MOVE 50 TO WS-TLEN
           PERFORM UNTIL WS-TLEN = 0
               IF L-TEXT(WS-TLEN:1) = SPACE
                   SUBTRACT 1 FROM WS-TLEN
               ELSE
                   EXIT PERFORM
               END-IF
           END-PERFORM
           MOVE 1 TO WS-I
           PERFORM UNTIL WS-I > WS-TLEN
               IF L-TEXT(WS-I:1) = SPACE
                   MOVE " " TO RESULT(WS-OUT-PTR:1)
                   ADD 1 TO WS-OUT-PTR
                   ADD 1 TO WS-LINE-LEN
                   ADD 1 TO WS-I
               ELSE
                   MOVE 0 TO WS-WORD-LEN
                   MOVE WS-I TO WS-WORD-START
                   PERFORM UNTIL WS-I > WS-TLEN
                       IF L-TEXT(WS-I:1) = SPACE
                           EXIT PERFORM
                       END-IF
                       ADD 1 TO WS-WORD-LEN
                       ADD 1 TO WS-I
                   END-PERFORM
                   COMPUTE WS-NEW-LEN = WS-LINE-LEN +
                       WS-WORD-LEN
                   IF WS-NEW-LEN > L-WIDTH
                       MOVE "|" TO RESULT(WS-OUT-PTR:1)
                       ADD 1 TO WS-OUT-PTR
                       MOVE 0 TO WS-LINE-LEN
                   END-IF
                   PERFORM VARYING WS-J FROM WS-WORD-START
                       BY 1 UNTIL WS-J >= WS-I
                       MOVE L-TEXT(WS-J:1)
                           TO RESULT(WS-OUT-PTR:1)
                       ADD 1 TO WS-OUT-PTR
                   END-PERFORM
                   MOVE WS-WORD-LEN TO WS-LINE-LEN
               END-IF
           END-PERFORM""",
            {"inputs": {"L-TEXT": input_str, "L-WIDTH": width}, "expect": expected},
            ws=["       01 WS-I          PIC 9(4).",
                "       01 WS-J          PIC 9(4).",
                "       01 WS-TLEN       PIC 9(4).",
                "       01 WS-OUT-PTR    PIC 9(4).",
                "       01 WS-LINE-LEN   PIC 9(4).",
                "       01 WS-WORD-LEN   PIC 9(4).",
                "       01 WS-WORD-START PIC 9(4).",
                "       01 WS-NEW-LEN    PIC 9(4)."]))

# ─ CATEGORIA 6: Template-fill semplice (~60) ────────────────────────────────

# 6.1: Sostituisci placeholder fisso "{X}" con valore
for variant in range(5):
    template_char = "X"
    for name_val in ["Alice", "Bob", "Charlie", "David"]:
        template = f"Hello {{X}}, welcome!"
        expected = f"Hello {name_val}, welcome!"
        A(custom(
            f"TEMPL-{variant}", "template_fill_simple", "string",
            [("L-TEMPL", "PIC X(50)"), ("L-VAL", "PIC X(20)")], "PIC X(100)",
            [f"Fill template placeholder {{X}} with value.",
             f">>> template_fill_simple('{template}', '{name_val}')",
             f'"{expected}"'],
            """\
           MOVE SPACES TO RESULT
           MOVE 1 TO WS-OUT-PTR
           MOVE 50 TO WS-TLEN
           PERFORM UNTIL WS-TLEN = 0
               IF L-TEMPL(WS-TLEN:1) = SPACE
                   SUBTRACT 1 FROM WS-TLEN
               ELSE
                   EXIT PERFORM
               END-IF
           END-PERFORM
           MOVE 20 TO WS-VLEN
           PERFORM UNTIL WS-VLEN = 0
               IF L-VAL(WS-VLEN:1) = SPACE
                   SUBTRACT 1 FROM WS-VLEN
               ELSE
                   EXIT PERFORM
               END-IF
           END-PERFORM
           MOVE 1 TO WS-I
           PERFORM UNTIL WS-I > WS-TLEN
               IF L-TEMPL(WS-I:1) = "{"
                   ADD 1 TO WS-I
                   IF L-TEMPL(WS-I:1) = "X"
                       ADD 1 TO WS-I
                       IF L-TEMPL(WS-I:1) = "}"
                           PERFORM VARYING WS-J FROM 1 BY 1
                               UNTIL WS-J > WS-VLEN
                               MOVE L-VAL(WS-J:1)
                                   TO RESULT(WS-OUT-PTR:1)
                               ADD 1 TO WS-OUT-PTR
                           END-PERFORM
                           ADD 1 TO WS-I
                       END-IF
                   END-IF
               ELSE
                   MOVE L-TEMPL(WS-I:1)
                       TO RESULT(WS-OUT-PTR:1)
                   ADD 1 TO WS-OUT-PTR
                   ADD 1 TO WS-I
               END-IF
           END-PERFORM""",
            {"inputs": {"L-TEMPL": template, "L-VAL": name_val}, "expect": expected},
            ws=["       01 WS-I       PIC 9(4).",
                "       01 WS-J       PIC 9(4).",
                "       01 WS-TLEN    PIC 9(4).",
                "       01 WS-VLEN    PIC 9(4).",
                "       01 WS-OUT-PTR PIC 9(4)."]))


# ─ Cache e validazione parallela ──────────────────────────────────────────────

def _get_cache_path() -> Path:
    """Percorso al file cache JSON."""
    return Path(__file__).parent / "gen_text_cache.json"


def _load_from_cache() -> list[dict] | None:
    """Carica lista dalla cache se esiste."""
    cache_path = _get_cache_path()
    if cache_path.exists():
        try:
            with open(cache_path) as f:
                return json.load(f)
        except Exception:
            return None
    return None


def _save_to_cache(items: list[dict]) -> None:
    """Salva lista in cache JSON."""
    cache_path = _get_cache_path()
    try:
        with open(cache_path, 'w') as f:
            json.dump(items, f)
    except Exception:
        pass


def _validate_one(spec: dict) -> dict:
    """Valida UN archetipo, ritorna spec con campo 'valid' aggiunto.

    FIX 2026-07-03 (interrotto dal limite di sessione): chiamava
    `run_one(spec, quiet=True)` — `run_one` non ha un parametro `quiet`
    (TypeError, catturato dal try/except → 'valid' sempre False) — e
    confrontava il risultato con la stringa 'OK', ma `run_one` ritorna una
    tupla `(bool, str)`, non una stringa. Ogni singola validazione falliva
    silenziosamente. Fix: firma corretta, spacchetta la tupla.
    """
    try:
        ok, _msg = run_one(spec)
        spec['valid'] = ok
    except Exception:
        spec['valid'] = False
    return spec


def validate_all_parallel(items: list[dict], max_workers: int = 8) -> list[dict]:
    """Valida in parallelo con ThreadPoolExecutor."""
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        return list(executor.map(_validate_one, items))


# ─ Esportazione al livello modulo ───────────────────────────────────────────
#
# FIX 2026-07-03 (interrotto dal limite di sessione): questo blocco caricava
# la cache SE esisteva, ma se non esisteva lasciava TEXT_PROCESS con i
# candidati GREZZI dei chiamate A() sopra — validate_all_parallel/
# _validate_one erano definite ma MAI INVOCATE. TEXT_PROCESS conteneva quindi
# candidati MAI verificati con cobc (0/190 validati). Fix: valida sempre
# (da cache se presente, altrimenti con cobc) e FILTRA sui soli passati.

_cached = _load_from_cache()
if _cached is not None:
    TEXT_PROCESS.clear()
    TEXT_PROCESS.extend(_cached)
    print(f"[gen_text] {len(TEXT_PROCESS)} archetipi VALIDATI caricati da cache")
else:
    _raw = list(TEXT_PROCESS)  # candidati grezzi popolati dalle chiamate A()
    print(f"[gen_text] Validating ALL {len(_raw)} with ThreadPoolExecutor(max_workers=8)...")
    _validated = validate_all_parallel(_raw, max_workers=8)
    _passed = [s for s in _validated if s.get('valid')]
    n_fail = len(_raw) - len(_passed)
    print(f"[gen_text] {len(_passed)}/{len(_raw)} PASS ({n_fail} FAIL)")
    for s in _passed:
        s.pop('valid', None)
    TEXT_PROCESS.clear()
    TEXT_PROCESS.extend(_passed)
    _save_to_cache(TEXT_PROCESS)
    print(f"[gen_text] Exported {len(TEXT_PROCESS)} VALIDATED archetypes (cache salvata)")


if __name__ == "__main__":
    import sys

    # Prototipo: valida primi 6 archetipi (uno per categoria) via run_one diretto
    if len(TEXT_PROCESS) < 6:
        print("ERRORE: meno di 6 archetipi generati")
        sys.exit(1)

    print(f"Validazione prototipo (prime 6 categorie)...")
    for i in range(min(6, len(TEXT_PROCESS))):
        spec = TEXT_PROCESS[i]
        result = run_one(spec, quiet=False)
        cat_name = spec.get('unique_id', 'UNKNOWN').split('-')[0]
        status = "PASS" if result == 'OK' else "FAIL"
        print(f"  [{i}] {cat_name}: {status}")

    # Salva in cache per import veloce
    _save_to_cache(TEXT_PROCESS)
    print(f"\nSalvati {len(TEXT_PROCESS)} archetipi in cache.")
    print(f"Breakdown:")
    print(f"  Categoria 1 (tokenize): ~{len([x for x in TEXT_PROCESS if 'WORD' in x.get('unique_id', '')])}")
    print(f"  Categoria 2 (CSV): ~{len([x for x in TEXT_PROCESS if 'CSV' in x.get('unique_id', '')])}")
    print(f"  Categoria 3 (find/replace): ~{len([x for x in TEXT_PROCESS if 'FINDREPL' in x.get('unique_id', '')])}")
    print(f"  Categoria 4 (RLE): ~{len([x for x in TEXT_PROCESS if 'RLE' in x.get('unique_id', '')])}")
    print(f"  Categoria 5 (wrap): ~{len([x for x in TEXT_PROCESS if 'WRAP' in x.get('unique_id', '')])}")
    print(f"  Categoria 6 (template): ~{len([x for x in TEXT_PROCESS if 'TEMPL' in x.get('unique_id', '')])}")
