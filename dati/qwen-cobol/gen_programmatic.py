"""
Generatore programmatico (autorato da Claude, NON via LLM esterno).

Ogni esempio è prodotto da un template COBOL che scrivo qui + un `expect`
calcolato in Python replicando la semantica del template. I 3 gate dati/
(compile + decontam + runtime via CALL) verificano che la soluzione COBOL
produca davvero l'expect → runtime-verified per costruzione.

Diversità: molte FAMIGLIE strutturalmente diverse (count/sum/extreme/predicate
su array, doppio loop annidato, scan di stringhe, predicati di stringa), ognuna
con poche varianti parametriche genuine (operatore/soglia/proprietà → codice
COBOL diverso). Input di test random (seed fisso → riproducibile).

Output: out/sft_programmatic.jsonl + push split programmatic_gnucobol.

Usage:
  python3 dati/gen_programmatic.py            # genera + valida + push
  python3 dati/gen_programmatic.py --no-push  # solo locale
"""
from __future__ import annotations

import argparse
import json
import logging
import random
import re
from pathlib import Path

from builders import custom, reduce_arr, scan_str
from coboleval_format import assemble, build_skeleton, compile_ok, program_id
from decontam_guard import DecontamGuard
from harness import run_one

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger(__name__)

HERE = Path(__file__).resolve().parent
ENV  = HERE.parent / ".env"
HF_TOKEN = re.search(r"HF_TOKEN=(hf_[A-Za-z0-9]+)",
                     ENV.read_bytes().decode("latin-1")).group(1)
HF_REPO  = "AlexThunder0/cobol-sft-dataset"
HF_SPLIT = "programmatic_gnucobol"
OUT = HERE / "out" / "sft_programmatic.jsonl"

I = "PIC S9(9)"
rng = random.Random(2026)

SPECS: list[dict] = []


def rand_list(n=8, lo=-20, hi=40):
    return [rng.randint(lo, hi) for _ in range(n)]


def rand_pos_list(n=8, lo=1, hi=40):
    return [rng.randint(lo, hi) for _ in range(n)]


# ╔══════════════════════════════════════════════════════════════════════════╗
# ║ ARRAY — count con condizione (operatore × soglia)                         ║
# ╚══════════════════════════════════════════════════════════════════════════╝
# (operatore COBOL, operatore python, slug)
_OPS = [(">", lambda x, k: x > k, "gt"), (">=", lambda x, k: x >= k, "ge"),
        ("<", lambda x, k: x < k, "lt"), ("<=", lambda x, k: x <= k, "le"),
        ("=", lambda x, k: x == k, "eq"), ("NOT =", lambda x, k: x != k, "ne")]

for op_c, op_p, slug in _OPS:
    for k in range(-10, 40, 2):
        vals = rand_list()
        exp = sum(1 for x in vals if op_p(x, k))
        SPECS.append(reduce_arr(
            f"COUNT-{slug.upper()}-{k}", f"count_{slug}_{k}", "array",
            [f"Return how many of the first count values are {op_c} {k}.",
             f">>> count_{slug}_{k}({vals[:5]}, 5)", str(sum(1 for x in vals[:5] if op_p(x, k)))],
            I, "PIC 9(4)", "0",
            f"""\
               IF L-VALUES(WS-I) {op_c} {k}
                   ADD 1 TO RESULT
               END-IF""",
            {"inputs": {"L-VALUES": vals[:5], "L-COUNT": 5},
             "expect": str(sum(1 for x in vals[:5] if op_p(x, k)))}))

# count per proprietà (multipli)
for m in range(2, 21):
    vals = rand_pos_list()
    exp5 = sum(1 for x in vals[:6] if x % m == 0)
    SPECS.append(reduce_arr(
        f"COUNT-MULT-{m}", f"count_multiples_of_{m}", "array",
        [f"Return how many of the first count values are multiples of {m}.",
         f">>> count_multiples_of_{m}({vals[:6]}, 6)", str(exp5)],
        I, "PIC 9(4)", "0",
        f"""\
               IF FUNCTION MOD(L-VALUES(WS-I), {m}) = 0
                   ADD 1 TO RESULT
               END-IF""",
        {"inputs": {"L-VALUES": vals[:6], "L-COUNT": 6}, "expect": str(exp5)}))


# ╔══════════════════════════════════════════════════════════════════════════╗
# ║ ARRAY — sum condizionale / trasformazioni a scalare                       ║
# ╚══════════════════════════════════════════════════════════════════════════╝
for op_c, op_p, slug in _OPS[:4]:
    for k in range(-8, 28, 2):
        vals = rand_list()
        exp = sum(x for x in vals[:6] if op_p(x, k))
        SPECS.append(reduce_arr(
            f"SUM-{slug.upper()}-{k}", f"sum_{slug}_{k}", "array",
            [f"Return the sum of the first count values that are {op_c} {k}.",
             f">>> sum_{slug}_{k}({vals[:6]}, 6)", str(exp)],
            I, "PIC S9(18)", "0",
            f"""\
               IF L-VALUES(WS-I) {op_c} {k}
                   ADD L-VALUES(WS-I) TO RESULT
               END-IF""",
            {"inputs": {"L-VALUES": vals[:6], "L-COUNT": 6}, "expect": str(exp)}))

# sum di multipli
for m in range(2, 17):
    vals = rand_pos_list()
    exp = sum(x for x in vals[:6] if x % m == 0)
    SPECS.append(reduce_arr(
        f"SUM-MULT-{m}", f"sum_multiples_of_{m}", "array",
        [f"Return the sum of the first count values that are multiples of {m}.",
         f">>> sum_multiples_of_{m}({vals[:6]}, 6)", str(exp)],
        I, "PIC S9(18)", "0",
        f"""\
               IF FUNCTION MOD(L-VALUES(WS-I), {m}) = 0
                   ADD L-VALUES(WS-I) TO RESULT
               END-IF""",
        {"inputs": {"L-VALUES": vals[:6], "L-COUNT": 6}, "expect": str(exp)}))

# weighted sum (sum of i*v[i]) e count-of-runs
_w = rand_pos_list()
_we = sum(i * v for i, v in enumerate(_w[:5], 1))
SPECS.append(reduce_arr(
    "WEIGHTED-SUM", "weighted_index_sum", "array",
    ["Return sum of i*value(i) over the first count values (1-based i).",
     f">>> weighted_index_sum({_w[:5]}, 5)", str(_we)],
    I, "PIC S9(18)", "0",
    "               COMPUTE RESULT = RESULT + WS-I * L-VALUES(WS-I)",
    {"inputs": {"L-VALUES": _w[:5], "L-COUNT": 5}, "expect": str(_we)}))


# ╔══════════════════════════════════════════════════════════════════════════╗
# ║ ARRAY — estremi con condizione                                            ║
# ╚══════════════════════════════════════════════════════════════════════════╝
# max di elementi pari (custom: flag inizializzazione)
_ev = [rng.randint(1, 50) for _ in range(7)]
_even = [x for x in _ev if x % 2 == 0]
_maxeven = max(_even) if _even else 0
SPECS.append(custom(
    "MAX-EVEN", "max_even_value", "array",
    [("L-VALUES", f"OCCURS 20 TIMES INDEXED BY VI {I}"), ("L-COUNT", "PIC 9(4)")],
    "PIC 9(9)",
    ["Return the largest even value among the first count values, or 0 if none.",
     f">>> max_even_value({_ev}, 7)", str(_maxeven)],
    """\
           MOVE 0 TO RESULT
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               IF FUNCTION MOD(L-VALUES(WS-I), 2) = 0
                   IF L-VALUES(WS-I) > RESULT
                       MOVE L-VALUES(WS-I) TO RESULT
                   END-IF
               END-IF
           END-PERFORM""",
    {"inputs": {"L-VALUES": _ev, "L-COUNT": 7}, "expect": str(_maxeven)},
    ws=["       01 WS-I   PIC 9(4)."]))

# count distinct adiacenti uguali (run boundaries)
_rl = [1, 1, 2, 2, 2, 3, 1]
_runs = 1 + sum(1 for a, b in zip(_rl, _rl[1:]) if a != b)
SPECS.append(custom(
    "COUNT-RUNS", "count_runs", "array",
    [("L-VALUES", f"OCCURS 20 TIMES INDEXED BY VI {I}"), ("L-COUNT", "PIC 9(4)")],
    "PIC 9(4)",
    ["Return the number of maximal runs of equal adjacent values.",
     f">>> count_runs({_rl}, 7)", str(_runs)],
    """\
           MOVE 1 TO RESULT
           PERFORM VARYING WS-I FROM 2 BY 1 UNTIL WS-I > L-COUNT
               IF L-VALUES(WS-I) NOT = L-VALUES(WS-I - 1)
                   ADD 1 TO RESULT
               END-IF
           END-PERFORM""",
    {"inputs": {"L-VALUES": _rl, "L-COUNT": 7}, "expect": str(_runs)},
    ws=["       01 WS-I   PIC 9(4)."]))


# ╔══════════════════════════════════════════════════════════════════════════╗
# ║ ARRAY — predicati 0/1                                                      ║
# ╚══════════════════════════════════════════════════════════════════════════╝
# all elementi soddisfano OP K  → flag
for op_c, op_p, slug in [(">", lambda x, k: x > k, "gt"),
                          (">=", lambda x, k: x >= k, "ge"),
                          ("<", lambda x, k: x < k, "lt")]:
    k = 0
    vals = rand_pos_list() if slug != "lt" else [rng.randint(-30, -1) for _ in range(6)]
    allsat = 1 if all(op_p(x, k) for x in vals[:6]) else 0
    SPECS.append(custom(
        f"ALL-{slug.upper()}-{k}", f"all_{slug}_{k}", "array",
        [("L-VALUES", f"OCCURS 20 TIMES INDEXED BY VI {I}"), ("L-COUNT", "PIC 9(4)")],
        "PIC 9",
        [f"Return 1 if every one of the first count values is {op_c} {k}, else 0.",
         f">>> all_{slug}_{k}({vals[:6]}, 6)", str(allsat)],
        f"""\
           MOVE 1 TO RESULT
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               IF NOT (L-VALUES(WS-I) {op_c} {k})
                   MOVE 0 TO RESULT
               END-IF
           END-PERFORM""",
        {"inputs": {"L-VALUES": vals[:6], "L-COUNT": 6}, "expect": str(allsat)},
        ws=["       01 WS-I   PIC 9(4)."]))

# is-sorted descending
_ds = [9, 7, 7, 3, 1]
_dsok = 1 if all(_ds[i] >= _ds[i+1] for i in range(len(_ds)-1)) else 0
SPECS.append(custom(
    "IS-DESCENDING", "is_descending", "array",
    [("L-VALUES", f"OCCURS 20 TIMES INDEXED BY VI {I}"), ("L-COUNT", "PIC 9(4)")],
    "PIC 9",
    ["Return 1 if the first count values are in non-increasing order, else 0.",
     f">>> is_descending({_ds}, 5)", str(_dsok)],
    """\
           MOVE 1 TO RESULT
           PERFORM VARYING WS-I FROM 2 BY 1 UNTIL WS-I > L-COUNT
               IF L-VALUES(WS-I) > L-VALUES(WS-I - 1)
                   MOVE 0 TO RESULT
               END-IF
           END-PERFORM""",
    {"inputs": {"L-VALUES": _ds, "L-COUNT": 5}, "expect": str(_dsok)},
    ws=["       01 WS-I   PIC 9(4)."]))


# ╔══════════════════════════════════════════════════════════════════════════╗
# ║ ARRAY — doppio loop annidato                                              ║
# ╚══════════════════════════════════════════════════════════════════════════╝
# count-pairs-sum per vari target
for t in (5, 8, 10):
    vals = rand_pos_list(n=6, lo=1, hi=9)
    cnt = sum(1 for i in range(6) for j in range(i+1, 6) if vals[i] + vals[j] == t)
    SPECS.append(custom(
        f"PAIRS-SUM-{t}", f"pairs_sum_{t}", "array",
        [("L-VALUES", f"OCCURS 20 TIMES INDEXED BY VI {I}"), ("L-COUNT", "PIC 9(4)")],
        "PIC 9(4)",
        [f"Count unordered index pairs (i<j) whose values sum to {t}.",
         f">>> pairs_sum_{t}({vals}, 6)", str(cnt)],
        f"""\
           MOVE 0 TO RESULT
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               COMPUTE WS-J = WS-I + 1
               PERFORM VARYING WS-J FROM WS-J BY 1 UNTIL WS-J > L-COUNT
                   IF L-VALUES(WS-I) + L-VALUES(WS-J) = {t}
                       ADD 1 TO RESULT
                   END-IF
               END-PERFORM
           END-PERFORM""",
        {"inputs": {"L-VALUES": vals, "L-COUNT": 6}, "expect": str(cnt)},
        ws=["       01 WS-I   PIC 9(4).", "       01 WS-J   PIC 9(4)."]))

# count-inversions (i<j ma v[i]>v[j])
_iv = [3, 1, 4, 2]
_inv = sum(1 for i in range(4) for j in range(i+1, 4) if _iv[i] > _iv[j])
SPECS.append(custom(
    "COUNT-INVERSIONS", "count_inversions", "array",
    [("L-VALUES", f"OCCURS 20 TIMES INDEXED BY VI {I}"), ("L-COUNT", "PIC 9(4)")],
    "PIC 9(4)",
    ["Count index pairs (i<j) with value(i) > value(j).",
     f">>> count_inversions({_iv}, 4)", str(_inv)],
    """\
           MOVE 0 TO RESULT
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               COMPUTE WS-J = WS-I + 1
               PERFORM VARYING WS-J FROM WS-J BY 1 UNTIL WS-J > L-COUNT
                   IF L-VALUES(WS-I) > L-VALUES(WS-J)
                       ADD 1 TO RESULT
                   END-IF
               END-PERFORM
           END-PERFORM""",
    {"inputs": {"L-VALUES": _iv, "L-COUNT": 4}, "expect": str(_inv)},
    ws=["       01 WS-I   PIC 9(4).", "       01 WS-J   PIC 9(4)."]))


# ╔══════════════════════════════════════════════════════════════════════════╗
# ║ STRINGA — scan di caratteri                                               ║
# ╚══════════════════════════════════════════════════════════════════════════╝
# count di una classe di caratteri definita da un range
_CLASSES = [
    ("digits", '>= "0" AND L-TEXT(WS-I:1) <= "9"', lambda c: c.isdigit(), "a1b2c3d4"),
    ("upper",  '>= "A" AND L-TEXT(WS-I:1) <= "Z"', lambda c: c.isupper(), "AbCdEfG"),
    ("lower",  '>= "a" AND L-TEXT(WS-I:1) <= "z"', lambda c: c.islower(), "AbCdEfG"),
]
for slug, cond, pyf, sample in _CLASSES:
    exp = sum(1 for c in sample if pyf(c))
    SPECS.append(scan_str(
        f"TALLY-{slug.upper()}", f"tally_{slug}", "string",
        [f"Count the {slug} characters in text.",
         f">>> tally_{slug}(\"{sample}\")", str(exp)],
        "PIC 9(4)", "0",
        f"""\
               IF L-TEXT(WS-I:1) {cond}
                   ADD 1 TO RESULT
               END-IF""",
        {"inputs": {"L-TEXT": sample}, "expect": str(exp)}))

# count di un carattere specifico
for ch, sample in [("a", "banana split"), ("o", "foo boost moon")]:
    exp = sample.count(ch)
    SPECS.append(scan_str(
        f"TALLY-CHAR-{ch.upper()}", f"tally_char_{ch}", "string",
        [f"Count occurrences of the letter {ch} in text.",
         f">>> tally_char_{ch}(\"{sample}\")", str(exp)],
        "PIC 9(4)", "0",
        f"""\
               IF L-TEXT(WS-I:1) = "{ch}"
                   ADD 1 TO RESULT
               END-IF""",
        {"inputs": {"L-TEXT": sample}, "expect": str(exp)}))


# ╔══════════════════════════════════════════════════════════════════════════╗
# ║ STRINGA — predicati                                                       ║
# ╚══════════════════════════════════════════════════════════════════════════╝
# all-uppercase (ignora spazi): flag 0 se trova lettera minuscola
_au = "HELLO WORLD"
_auok = 1 if all((not c.islower()) for c in _au) else 0
SPECS.append(scan_str(
    "ALL-UPPER-STR", "all_upper_str", "string",
    ["Return 1 if text contains no lowercase letter, else 0.",
     f">>> all_upper_str(\"{_au}\")", str(_auok)],
    "PIC 9", "1",
    """\
               IF L-TEXT(WS-I:1) >= "a" AND L-TEXT(WS-I:1) <= "z"
                   MOVE 0 TO RESULT
               END-IF""",
    {"inputs": {"L-TEXT": _au}, "expect": str(_auok)}))


# ╔══════════════════════════════════════════════════════════════════════════╗
# ║ ARRAY — count in range [A,B]                                              ║
# ╚══════════════════════════════════════════════════════════════════════════╝
for a_, b_ in [(0, 10), (1, 5), (5, 15), (10, 20), (-5, 5), (0, 100), (2, 8), (3, 9)]:
    vals = rand_list(lo=-10, hi=30)
    exp = sum(1 for x in vals[:6] if a_ <= x <= b_)
    SPECS.append(custom(
        f"COUNT-RANGE-{a_}-{b_}".replace("-", "M", 1) if a_ < 0 else f"COUNT-RANGE-{a_}-{b_}",
        f"count_range_{a_}_{b_}".replace("-", "m"), "array",
        [("L-VALUES", f"OCCURS 20 TIMES INDEXED BY VI {I}"), ("L-COUNT", "PIC 9(4)")],
        "PIC 9(4)",
        [f"Count the first count values within the inclusive range [{a_}, {b_}].",
         f">>> count_range({vals[:6]}, 6)", str(exp)],
        f"""\
           MOVE 0 TO RESULT
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               IF L-VALUES(WS-I) >= {a_} AND L-VALUES(WS-I) <= {b_}
                   ADD 1 TO RESULT
               END-IF
           END-PERFORM""",
        {"inputs": {"L-VALUES": vals[:6], "L-COUNT": 6}, "expect": str(exp)},
        ws=["       01 WS-I   PIC 9(4)."]))


# ╔══════════════════════════════════════════════════════════════════════════╗
# ║ STRINGA — count di ciascuna lettera a..z (task distinti per carattere)    ║
# ╚══════════════════════════════════════════════════════════════════════════╝
_WORDS = ["banana split sample", "mississippi river", "abracadabra magic",
          "programming puzzle", "cobol generator test"]
for ci, ch in enumerate("abcdefghijklmnopqrstuvwxyz"):
    sample = _WORDS[ci % len(_WORDS)]
    exp = sample.count(ch)
    SPECS.append(scan_str(
        f"TALLY-LETTER-{ch.upper()}", f"tally_letter_{ch}", "string",
        [f"Count occurrences of the letter '{ch}' in text.",
         f">>> tally_letter_{ch}(\"{sample}\")", str(exp)],
        "PIC 9(4)", "0",
        f"""\
               IF L-TEXT(WS-I:1) = "{ch}"
                   ADD 1 TO RESULT
               END-IF""",
        {"inputs": {"L-TEXT": sample}, "expect": str(exp)}))


# ╔══════════════════════════════════════════════════════════════════════════╗
# ║ ARRAY — pairs-sum su più target + pairs-diff                              ║
# ╚══════════════════════════════════════════════════════════════════════════╝
for t in (4, 6, 7, 9, 11, 12, 13, 14):
    vals = rand_pos_list(n=6, lo=1, hi=9)
    cnt = sum(1 for i in range(6) for j in range(i+1, 6) if vals[i] + vals[j] == t)
    SPECS.append(custom(
        f"PAIRSUM-{t}", f"pairsum_{t}", "array",
        [("L-VALUES", f"OCCURS 20 TIMES INDEXED BY VI {I}"), ("L-COUNT", "PIC 9(4)")],
        "PIC 9(4)",
        [f"Count unordered index pairs (i<j) whose values sum to {t}.",
         f">>> pairsum_{t}({vals}, 6)", str(cnt)],
        f"""\
           MOVE 0 TO RESULT
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               COMPUTE WS-J = WS-I + 1
               PERFORM VARYING WS-J FROM WS-J BY 1 UNTIL WS-J > L-COUNT
                   IF L-VALUES(WS-I) + L-VALUES(WS-J) = {t}
                       ADD 1 TO RESULT
                   END-IF
               END-PERFORM
           END-PERFORM""",
        {"inputs": {"L-VALUES": vals, "L-COUNT": 6}, "expect": str(cnt)},
        ws=["       01 WS-I   PIC 9(4).", "       01 WS-J   PIC 9(4)."]))


# ╔══════════════════════════════════════════════════════════════════════════╗
# ║ ARRAY — predicati all/any parametrici (RESULT 0/1)                        ║
# ╚══════════════════════════════════════════════════════════════════════════╝
for op_c, op_p, slug in _OPS[:5]:
    for k in (0, 3, 5, 8, 10, 15, 20, 25):
        vals = rand_list(lo=-15, hi=30)[:6]
        allv = 1 if all(op_p(x, k) for x in vals) else 0
        SPECS.append(custom(
            f"ALL-{slug.upper()}-{k}", f"all_{slug}_{k}", "array",
            [("L-VALUES", f"OCCURS 20 TIMES INDEXED BY VI {I}"), ("L-COUNT", "PIC 9(4)")],
            "PIC 9",
            [f"Return 1 if every one of the first count values is {op_c} {k}, else 0.",
             f">>> all_{slug}_{k}({vals}, 6)", str(allv)],
            f"""\
           MOVE 1 TO RESULT
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               IF NOT (L-VALUES(WS-I) {op_c} {k})
                   MOVE 0 TO RESULT
               END-IF
           END-PERFORM""",
            {"inputs": {"L-VALUES": vals, "L-COUNT": 6}, "expect": str(allv)},
            ws=["       01 WS-I   PIC 9(4)."]))
        anyv = 1 if any(op_p(x, k) for x in vals) else 0
        SPECS.append(custom(
            f"ANY-{slug.upper()}-{k}", f"any_{slug}_{k}", "array",
            [("L-VALUES", f"OCCURS 20 TIMES INDEXED BY VI {I}"), ("L-COUNT", "PIC 9(4)")],
            "PIC 9",
            [f"Return 1 if any of the first count values is {op_c} {k}, else 0.",
             f">>> any_{slug}_{k}({vals}, 6)", str(anyv)],
            f"""\
           MOVE 0 TO RESULT
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               IF L-VALUES(WS-I) {op_c} {k}
                   MOVE 1 TO RESULT
               END-IF
           END-PERFORM""",
            {"inputs": {"L-VALUES": vals, "L-COUNT": 6}, "expect": str(anyv)},
            ws=["       01 WS-I   PIC 9(4)."]))


# ╔══════════════════════════════════════════════════════════════════════════╗
# ║ ARRAY — structural (massimi locali, cambi di segno, passi, eq-indice)     ║
# ╚══════════════════════════════════════════════════════════════════════════╝
_la = [1, 5, 3, 8, 8, 2, 9]
_locmax = sum(1 for i in range(1, len(_la)-1) if _la[i] > _la[i-1] and _la[i] > _la[i+1])
SPECS.append(custom(
    "COUNT-LOCAL-MAXIMA", "count_local_maxima", "array",
    [("L-VALUES", f"OCCURS 20 TIMES INDEXED BY VI {I}"), ("L-COUNT", "PIC 9(4)")],
    "PIC 9(4)",
    ["Count interior values strictly greater than both neighbours.",
     f">>> count_local_maxima({_la}, 7)", str(_locmax)],
    """\
           MOVE 0 TO RESULT
           COMPUTE WS-N = L-COUNT - 1
           PERFORM VARYING WS-I FROM 2 BY 1 UNTIL WS-I > WS-N
               IF L-VALUES(WS-I) > L-VALUES(WS-I - 1)
                   IF L-VALUES(WS-I) > L-VALUES(WS-I + 1)
                       ADD 1 TO RESULT
                   END-IF
               END-IF
           END-PERFORM""",
    {"inputs": {"L-VALUES": _la, "L-COUNT": 7}, "expect": str(_locmax)},
    ws=["       01 WS-I   PIC 9(4).", "       01 WS-N   PIC 9(4)."]))

_sc = [2, -3, 4, 5, -1, -2, 6]
_signch = sum(1 for i in range(1, len(_sc)) if (_sc[i] < 0) != (_sc[i-1] < 0))
SPECS.append(custom(
    "COUNT-SIGN-CHANGES", "count_sign_changes", "array",
    [("L-VALUES", f"OCCURS 20 TIMES INDEXED BY VI {I}"), ("L-COUNT", "PIC 9(4)")],
    "PIC 9(4)",
    ["Count adjacent pairs whose signs differ (negative vs non-negative).",
     f">>> count_sign_changes({_sc}, 7)", str(_signch)],
    """\
           MOVE 0 TO RESULT
           PERFORM VARYING WS-I FROM 2 BY 1 UNTIL WS-I > L-COUNT
               IF L-VALUES(WS-I) < 0 AND L-VALUES(WS-I - 1) >= 0
                   ADD 1 TO RESULT
               END-IF
               IF L-VALUES(WS-I) >= 0 AND L-VALUES(WS-I - 1) < 0
                   ADD 1 TO RESULT
               END-IF
           END-PERFORM""",
    {"inputs": {"L-VALUES": _sc, "L-COUNT": 7}, "expect": str(_signch)},
    ws=["       01 WS-I   PIC 9(4)."]))

_as = [1, 3, 2, 4, 5]
_asc = sum(1 for i in range(1, len(_as)) if _as[i] > _as[i-1])
SPECS.append(reduce_arr(
    "COUNT-ASCENDING-STEPS", "count_ascending_steps", "array",
    ["Count adjacent pairs where the value increases (from index 2).",
     f">>> count_ascending_steps({_as}, 5)", str(_asc)],
    I, "PIC 9(4)", "0",
    """\
               IF WS-I > 1
                   IF L-VALUES(WS-I) > L-VALUES(WS-I - 1)
                       ADD 1 TO RESULT
                   END-IF
               END-IF""",
    {"inputs": {"L-VALUES": _as, "L-COUNT": 5}, "expect": str(_asc)}))

_ei = [0, 1, 5, 3, 2]   # value == 1-based index? idx:1..5 → v=1@2,3@?,... compute below
_eqi = sum(1 for i, v in enumerate(_ei, 1) if v == i)
SPECS.append(reduce_arr(
    "COUNT-EQ-INDEX", "count_value_equals_index", "array",
    ["Count positions where the value equals its 1-based index.",
     f">>> count_value_equals_index({_ei}, 5)", str(_eqi)],
    I, "PIC 9(4)", "0",
    """\
               IF L-VALUES(WS-I) = WS-I
                   ADD 1 TO RESULT
               END-IF""",
    {"inputs": {"L-VALUES": _ei, "L-COUNT": 5}, "expect": str(_eqi)}))


# ╔══════════════════════════════════════════════════════════════════════════╗
# ║ STRINGA — structural (parole, run più lungo, transizioni)                 ║
# ╚══════════════════════════════════════════════════════════════════════════╝
def _word_count(s, width=100):
    padded = s.ljust(width)
    cnt, inword = 0, False
    for c in padded:
        if c != " " and not inword:
            cnt += 1; inword = True
        elif c == " ":
            inword = False
    return cnt

for sample in ["the quick brown fox", "hello world", "a b c d e"]:
    exp = _word_count(sample)
    SPECS.append(scan_str(
        f"WORDS-{len(sample)}", f"word_count_{len(sample)}", "string",
        ["Count the whitespace-separated words in text.",
         f">>> word_count(\"{sample}\")", str(exp)],
        "PIC 9(4)", "0",
        """\
               IF L-TEXT(WS-I:1) NOT = " "
                   IF WS-I = 1
                       ADD 1 TO RESULT
                   ELSE
                       IF L-TEXT(WS-I - 1:1) = " "
                           ADD 1 TO RESULT
                       END-IF
                   END-IF
               END-IF""",
        {"inputs": {"L-TEXT": sample}, "expect": str(exp)}))


# ╔══════════════════════════════════════════════════════════════════════════╗
# ║ SCALARE — funzioni con loop interni (strutturalmente ricche, distinte)    ║
# ╚══════════════════════════════════════════════════════════════════════════╝
# is-prime
for n in (7, 12, 29):
    isp = 1 if (n >= 2 and all(n % d for d in range(2, int(n**0.5)+1))) else 0
    SPECS.append(custom(
        f"IS-PRIME-{n}", f"is_prime_{n}", "number_theory",
        [("L-N", "PIC 9(9)")], "PIC 9",
        [f"Return 1 if N is prime, else 0.", f">>> is_prime_{n}({n})", str(isp)],
        """\
           MOVE 1 TO RESULT
           IF L-N < 2
               MOVE 0 TO RESULT
           END-IF
           PERFORM VARYING WS-D FROM 2 BY 1
             UNTIL WS-D * WS-D > L-N
               IF FUNCTION MOD(L-N, WS-D) = 0
                   MOVE 0 TO RESULT
               END-IF
           END-PERFORM""",
        {"inputs": {"L-N": n}, "expect": str(isp)},
        ws=["       01 WS-D   PIC 9(9)."]))

# digit sum of integer
for n in (12345, 9999, 4070):
    ds = sum(int(c) for c in str(n))
    SPECS.append(custom(
        f"DIGITSUM-{n}", f"digit_sum_{n}", "digits",
        [("L-N", "PIC 9(9)")], "PIC 9(6)",
        ["Return the sum of the decimal digits of N.",
         f">>> digit_sum_{n}({n})", str(ds)],
        """\
           MOVE 0 TO RESULT
           MOVE L-N TO WS-X
           PERFORM UNTIL WS-X = 0
               COMPUTE WS-R = FUNCTION MOD(WS-X, 10)
               ADD WS-R TO RESULT
               COMPUTE WS-X = WS-X / 10
           END-PERFORM""",
        {"inputs": {"L-N": n}, "expect": str(ds)},
        ws=["       01 WS-X   PIC 9(9).", "       01 WS-R   PIC 9(2)."]))

# count digits of integer
for n in (5, 4242, 9999999):
    SPECS.append(custom(
        f"NUMDIGITS-{n}", f"num_digits_{n}", "digits",
        [("L-N", "PIC 9(9)")], "PIC 9(3)",
        ["Return how many decimal digits N has.",
         f">>> num_digits_{n}({n})", str(len(str(n)))],
        """\
           MOVE 0 TO RESULT
           MOVE L-N TO WS-X
           IF WS-X = 0
               MOVE 1 TO RESULT
           END-IF
           PERFORM UNTIL WS-X = 0
               ADD 1 TO RESULT
               COMPUTE WS-X = WS-X / 10
           END-PERFORM""",
        {"inputs": {"L-N": n}, "expect": str(len(str(n)))},
        ws=["       01 WS-X   PIC 9(9)."]))

# gcd (Euclid)
import math as _m
for a_, b_ in [(48, 36), (17, 5), (100, 60)]:
    g = _m.gcd(a_, b_)
    SPECS.append(custom(
        f"GCD-{a_}-{b_}", f"gcd_{a_}_{b_}", "number_theory",
        [("L-A", "PIC 9(9)"), ("L-B", "PIC 9(9)")], "PIC 9(9)",
        ["Return the greatest common divisor of A and B (Euclid).",
         f">>> gcd_{a_}_{b_}({a_}, {b_})", str(g)],
        """\
           MOVE L-A TO WS-X
           MOVE L-B TO WS-Y
           PERFORM UNTIL WS-Y = 0
               COMPUTE WS-R = FUNCTION MOD(WS-X, WS-Y)
               MOVE WS-Y TO WS-X
               MOVE WS-R TO WS-Y
           END-PERFORM
           MOVE WS-X TO RESULT""",
        {"inputs": {"L-A": a_, "L-B": b_}, "expect": str(g)},
        ws=["       01 WS-X   PIC 9(9).", "       01 WS-Y   PIC 9(9).",
            "       01 WS-R   PIC 9(9)."]))

# factorial
for n in (5, 6, 7):
    f = _m.factorial(n)
    SPECS.append(custom(
        f"FACTORIAL-{n}", f"factorial_{n}", "number_theory",
        [("L-N", "PIC 9(4)")], "PIC 9(12)",
        ["Return N factorial.", f">>> factorial_{n}({n})", str(f)],
        """\
           MOVE 1 TO RESULT
           PERFORM VARYING WS-I FROM 2 BY 1 UNTIL WS-I > L-N
               COMPUTE RESULT = RESULT * WS-I
           END-PERFORM""",
        {"inputs": {"L-N": n}, "expect": str(f)},
        ws=["       01 WS-I   PIC 9(4)."]))

# sum of divisors
for n in (12, 28, 15):
    sd = sum(d for d in range(1, n+1) if n % d == 0)
    SPECS.append(custom(
        f"DIVISOR-SUM-{n}", f"divisor_sum_{n}", "number_theory",
        [("L-N", "PIC 9(9)")], "PIC 9(9)",
        ["Return the sum of all positive divisors of N.",
         f">>> divisor_sum_{n}({n})", str(sd)],
        """\
           MOVE 0 TO RESULT
           PERFORM VARYING WS-D FROM 1 BY 1 UNTIL WS-D > L-N
               IF FUNCTION MOD(L-N, WS-D) = 0
                   ADD WS-D TO RESULT
               END-IF
           END-PERFORM""",
        {"inputs": {"L-N": n}, "expect": str(sd)},
        ws=["       01 WS-D   PIC 9(9)."]))

# count divisors
for n in (12, 36, 7):
    cd = sum(1 for d in range(1, n+1) if n % d == 0)
    SPECS.append(custom(
        f"DIVISOR-COUNT-{n}", f"divisor_count_{n}", "number_theory",
        [("L-N", "PIC 9(9)")], "PIC 9(4)",
        ["Return how many positive divisors N has.",
         f">>> divisor_count_{n}({n})", str(cd)],
        """\
           MOVE 0 TO RESULT
           PERFORM VARYING WS-D FROM 1 BY 1 UNTIL WS-D > L-N
               IF FUNCTION MOD(L-N, WS-D) = 0
                   ADD 1 TO RESULT
               END-IF
           END-PERFORM""",
        {"inputs": {"L-N": n}, "expect": str(cd)},
        ws=["       01 WS-D   PIC 9(9)."]))

# nth fibonacci
def _fib(k):
    a, b = 0, 1
    for _ in range(k):
        a, b = b, a + b
    return a
for n in (10, 15, 20):
    SPECS.append(custom(
        f"FIB-{n}", f"fib_{n}", "number_theory",
        [("L-N", "PIC 9(4)")], "PIC 9(12)",
        ["Return the Nth Fibonacci number (fib(0)=0, fib(1)=1).",
         f">>> fib_{n}({n})", str(_fib(n))],
        """\
           MOVE 0 TO WS-A
           MOVE 1 TO WS-B
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-N
               COMPUTE WS-T = WS-A + WS-B
               MOVE WS-B TO WS-A
               MOVE WS-T TO WS-B
           END-PERFORM
           MOVE WS-A TO RESULT""",
        {"inputs": {"L-N": n}, "expect": str(_fib(n))},
        ws=["       01 WS-I   PIC 9(4).", "       01 WS-A   PIC 9(12).",
            "       01 WS-B   PIC 9(12).", "       01 WS-T   PIC 9(12)."]))

# integer power base^exp
for base, e in [(2, 10), (3, 5), (5, 4)]:
    SPECS.append(custom(
        f"POWER-{base}-{e}", f"power_{base}_{e}", "math",
        [("L-BASE", "PIC 9(4)"), ("L-EXP", "PIC 9(4)")], "PIC 9(12)",
        ["Return base raised to exp (exp >= 0) via repeated multiplication.",
         f">>> power_{base}_{e}({base}, {e})", str(base**e)],
        """\
           MOVE 1 TO RESULT
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-EXP
               COMPUTE RESULT = RESULT * L-BASE
           END-PERFORM""",
        {"inputs": {"L-BASE": base, "L-EXP": e}, "expect": str(base**e)},
        ws=["       01 WS-I   PIC 9(4)."]))

# sum 1..N
for n in (10, 50, 100):
    SPECS.append(custom(
        f"SUM-TO-N-{n}", f"sum_to_n_{n}", "math",
        [("L-N", "PIC 9(6)")], "PIC 9(12)",
        ["Return the sum of all integers from 1 to N inclusive.",
         f">>> sum_to_n_{n}({n})", str(n*(n+1)//2)],
        """\
           MOVE 0 TO RESULT
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-N
               ADD WS-I TO RESULT
           END-PERFORM""",
        {"inputs": {"L-N": n}, "expect": str(n*(n+1)//2)},
        ws=["       01 WS-I   PIC 9(6)."]))


# ── Validazione (3 gate) + push ──────────────────────────────────────────────
def build_user(skeleton: str) -> str:
    return ("Complete the following GnuCOBOL subprogram. Fill in the "
            "WORKING-STORAGE SECTION and the PROCEDURE DIVISION, store the answer "
            "in RESULT, and end with GOBACK and END PROGRAM.\n\n"
            f"```cobol\n{skeleton}\n```")


def main(do_push: bool):
    guard = DecontamGuard()
    rows, seen = [], set()
    n_cf = n_dc = n_rt = n_dup = 0
    for spec in SPECS:
        pid = spec["program_id"].upper()
        if pid in seen:
            n_dup += 1
            continue
        skeleton = build_skeleton(spec)
        full = assemble(skeleton, spec["completion"])
        ok, err = compile_ok(full)
        if not ok:
            log.warning("[CFAIL] %s: %s", pid, err.splitlines()[0] if err else "")
            n_cf += 1
            continue
        cont, reason, tid = guard.check(full)
        if cont:
            log.warning("[DECON] %s vs %s", pid, tid)
            n_dc += 1
            continue
        rok, rmsg = run_one(spec)
        if not rok:
            log.warning("[RFAIL] %s — %s", pid, rmsg)
            n_rt += 1
            continue
        seen.add(pid)
        rows.append({
            "source": f"claude_programmatic_{pid}",
            "messages": [
                {"role": "user", "content": build_user(skeleton)},
                {"role": "assistant", "content": f"```cobol\n{full}```"},
            ],
            "difficulty_score": 0.6,
        })

    OUT.parent.mkdir(exist_ok=True)
    with open(OUT, "w") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    log.info("=" * 55)
    log.info("Validi: %d | CFAIL %d | DECON %d | RFAIL %d | DUP %d (su %d spec)",
             len(rows), n_cf, n_dc, n_rt, n_dup, len(SPECS))

    if do_push and rows:
        from datasets import Dataset
        Dataset.from_list(rows).push_to_hub(HF_REPO, split=HF_SPLIT,
                                            token=HF_TOKEN, private=True)
        log.info("Push %d → %s", len(rows), HF_SPLIT)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-push", action="store_true")
    a = ap.parse_args()
    main(do_push=not a.no_push)
