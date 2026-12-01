"""
Archetipi COBOLEval a OUTPUT LISTA (RESULT OCCURS) — runtime-verificati.

Motivazione: il modello produce liste con 35% pass. Questi archetipi insegnano gli
idiomi CORRETTI per popolare array OCCURS nel RESULT:
  - Dichiarare RESULT con OCCURS 100 TIMES INDEXED BY index
  - Riempire RESULT(1..count) coi valori giusti via PERFORM VARYING
  - Lasciare 0 nei restanti slot (il caller pre-azzera LINKED-ITEMS)
  - Usare indici PIC 9(4) UNSIGNED per subscript/reference

Ogni spec ha un `test` {inputs, expect}: il gate runtime (run_one_list) compila
caller + subprogramma, esegue, raccoglie i 100 slot del RESULT via DISPLAY,
e verifica che i primi `count` combacino con l'expect (lista Python).

Vincolo fixed-format: ogni riga ≤ colonna 72.

run_one_list(spec, workdir=None):
  Validatore self-contained che:
  1. Costruisce il subprogramma completo via swap_sections(assemble(build_skeleton(spec), ...))
  2. Costruisce un CALLER che dichiara LINKED-ITEMS, MOVE input, CALL il subprogramma,
     poi PERFORM VARYING su 100 slot facendo DISPLAY di ognuno (uno per riga)
  3. Compila caller+subprogramma con cobc -w -fixed -x
  4. Esegue, raccoglie i 100 numeri dal DISPLAY
  5. Normalizza a int (gestisce leading zero, segno) e confronta con expect
  6. Verifica che i restanti slot siano 0
  Ritorna (ok, messaggio)

Archetipi (20 totali):
  - Element-wise: DOUBLE-EACH, ADD-K, SQUARES, ABS-VALUES, NEGATE, REVERSE-ARR,
    PREFIX-SUM, RUNNING-MAX, MOD-K, CLAMP, SCALE, SIGN-NEG, TRIPLET, ALTERNATE
  - Filter (lunghezza variabile): ODD-FILTER, EVEN-FILTER, GREATER-K
  - Generate/Range: RANGE, MULTIPLES, OFFSET-RANGE

Uso:
  python3 gen_lists.py           # valida tutti via run_one_list, stampa PASS/FAIL
  from gen_lists import LISTS, run_one_list
  build_dataset.py importa LISTS e le fa passare per il 3-gate (compile+decontam+runtime).
"""
from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path

from coboleval_format import assemble, build_skeleton, linked_items_block, swap_sections
from builders import custom


def _fmt(v) -> str:
    """Formatta un valore Python per COBOL."""
    if isinstance(v, str):
        return '"' + v.replace('"', '') + '"'
    return str(v)


def run_one_list(spec: dict, workdir: Path | None = None) -> tuple[bool, str]:
    """
    Runtime-validator per archetipi LISTA. Ritorna (ok, messaggio).
    ok=True se RESULT(1..count) combacia con expect.

    Flusso:
    1. Costruisce il subprogramma completo da spec
    2. Costruisce un CALLER che dichiara LINKED-ITEMS, MOVE gli input,
       CALL il subprogramma, poi PERFORM VARYING su 100 slot del RESULT
       facendo DISPLAY di ognuno (uno per riga per facilità parsing)
    3. Compila e esegue
    4. Raccoglie i 100 numeri dal DISPLAY
    5. Confronta i primi len(expect) con expect (normalizzando a int)
    """
    own = workdir is None
    d = Path(tempfile.mkdtemp(prefix="cobol_list_")) if own else workdir
    pid = spec["program_id"].upper()

    # Costruisci il subprogramma completo
    full = swap_sections(assemble(build_skeleton(spec), spec["completion"]))
    (d / f"{pid}.cob").write_text(full)

    # Costruisci il CALLER che gestisce liste
    li = linked_items_block(spec)
    inputs = spec["test"]["inputs"]
    moves: list[str] = []

    for p in spec["params"]:
        name = p["name"]
        if name not in inputs:
            continue
        val = inputs[name]
        if isinstance(val, list):
            for i, e in enumerate(val, 1):
                moves.append(f"           MOVE {_fmt(e)} TO {name}({i})")
        else:
            moves.append(f"           MOVE {_fmt(val)} TO {name}")

    res = spec["result"]["name"]
    res_idx = spec["result"].get("index", "RJ")  # indice di loop per RESULT OCCURS

    # CALLER: dichiara LINKED-ITEMS, MOVE input, CALL, poi DISPLAY 100 slot
    caller = (
        "       IDENTIFICATION DIVISION.\n"
        "       PROGRAM-ID. CALLER.\n"
        "       DATA DIVISION.\n"
        "       WORKING-STORAGE SECTION.\n"
        "       01 WS-IDX PIC 9(4).\n"
        f"{li}\n"
        "       PROCEDURE DIVISION.\n"
        + "\n".join(moves) + "\n"
        f'           CALL "{pid}" USING LINKED-ITEMS\n'
        f"           PERFORM VARYING WS-IDX FROM 1 BY 1\n"
        f"             UNTIL WS-IDX > 100\n"
        f"               DISPLAY {res}(WS-IDX)\n"
        f"           END-PERFORM\n"
        "           STOP RUN.\n"
    )

    (d / f"CALL-{pid}.cob").write_text(caller)

    # Compila
    binp = d / f"run_{pid}"
    cp = subprocess.run(
        ["cobc", "-w", "-fixed", "-x", "-o", str(binp),
         str(d / f"CALL-{pid}.cob"), str(d / f"{pid}.cob")],
        capture_output=True, text=True, timeout=30,
    )
    if cp.returncode != 0:
        return False, f"compile fail: {cp.stderr.strip()[:200]}"

    # Esegui
    r = subprocess.run([str(binp)], capture_output=True, text=True, cwd=str(d), timeout=30)
    out = r.stdout.strip()

    if not out:
        return False, f"no output (stderr: {r.stderr.strip()[:150]})"

    # Raccogli i 100 numeri (uno per riga)
    lines = out.split('\n')
    if len(lines) < 100:
        return False, f"expected 100 lines, got {len(lines)}"

    # Normalizza a int e confronta con expect
    expect = spec["test"]["expect"]
    count = len(expect)

    try:
        got_vals = []
        for i in range(100):
            val_str = lines[i].strip()
            # Normalizza: "+0000000004" → 4
            val_int = int(val_str)
            got_vals.append(val_int)
    except (ValueError, IndexError) as e:
        return False, f"parse error: {e}, lines={lines[:5]}"

    # Confronta i primi count valori
    match = True
    for i in range(count):
        if got_vals[i] != expect[i]:
            match = False
            break

    # Verifica che i restanti siano 0 (caller pre-azzera)
    if match:
        for i in range(count, 100):
            if got_vals[i] != 0:
                match = False
                break

    if match:
        return True, f"OK: {count} vals match, rest are 0"
    else:
        got_short = got_vals[:min(count + 5, 100)]
        return False, f"mismatch: got {got_short}, expect {expect}"


# ── Archetipi lista ────────────────────────────────────────────────────────────

LISTS: list[dict] = []
A = LISTS.append


# 1. DOUBLE-EACH: raddoppia ogni elemento
A(custom(
    "DOUBLE-EACH", "double_each", "list",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Return a list where each element is doubled.",
     ">>> double_each([1, 2, 3], 3)", "[2, 4, 6]"],
    """\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               ADD 1 TO WS-RJ
               COMPUTE RESULT(WS-RJ) = L-VALUES(WS-I) * 2
           END-PERFORM""",
    {"inputs": {"L-VALUES": [1, 2, 3], "L-COUNT": 3},
     "expect": [2, 4, 6]},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-RJ PIC 9(4)."]))


# 2. ADD-K-EACH: aggiungi K a ogni elemento
A(custom(
    "ADD-K", "add_k_each", "list",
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
               COMPUTE RESULT(WS-RJ) = L-VALUES(WS-I) + L-K
           END-PERFORM""",
    {"inputs": {"L-VALUES": [1, 2, 3], "L-COUNT": 3, "L-K": 10},
     "expect": [11, 12, 13]},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-RJ PIC 9(4)."]))


# 3. SQUARES: quadrati degli elementi
A(custom(
    "SQUARES", "squares", "list",
    [("L-VALUES", "OCCURS 15 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Return a list of squares of the input elements.",
     ">>> squares([1, 2, 3], 3)", "[1, 4, 9]"],
    """\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               ADD 1 TO WS-RJ
               COMPUTE RESULT(WS-RJ) = L-VALUES(WS-I) * L-VALUES(WS-I)
           END-PERFORM""",
    {"inputs": {"L-VALUES": [1, 2, 3], "L-COUNT": 3},
     "expect": [1, 4, 9]},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-RJ PIC 9(4)."]))


# 4. ABS-VALUES: valori assoluti
A(custom(
    "ABS-VALUES", "abs_values", "list",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Return a list of absolute values.",
     ">>> abs_values([-1, 2, -3], 3)", "[1, 2, 3]"],
    """\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               ADD 1 TO WS-RJ
               COMPUTE RESULT(WS-RJ) = FUNCTION ABS(L-VALUES(WS-I))
           END-PERFORM""",
    {"inputs": {"L-VALUES": [-1, 2, -3], "L-COUNT": 3},
     "expect": [1, 2, 3]},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-RJ PIC 9(4)."]))


# 5. NEGATE-EACH: nega ogni elemento
A(custom(
    "NEGATE", "negate_each", "list",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Negate each element in the list.",
     ">>> negate([1, -2, 3], 3)", "[-1, 2, -3]"],
    """\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               ADD 1 TO WS-RJ
               COMPUTE RESULT(WS-RJ) = L-VALUES(WS-I) * -1
           END-PERFORM""",
    {"inputs": {"L-VALUES": [1, -2, 3], "L-COUNT": 3},
     "expect": [-1, 2, -3]},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-RJ PIC 9(4)."]))


# 6. REVERSE-ARRAY: inverti array
A(custom(
    "REVERSE-ARR", "reverse_array", "list",
    [("L-VALUES", "OCCURS 15 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Return the input list reversed.",
     ">>> reverse([1, 2, 3], 3)", "[3, 2, 1]"],
    """\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM L-COUNT BY -1 UNTIL WS-I < 1
               ADD 1 TO WS-RJ
               MOVE L-VALUES(WS-I) TO RESULT(WS-RJ)
           END-PERFORM""",
    {"inputs": {"L-VALUES": [1, 2, 3], "L-COUNT": 3},
     "expect": [3, 2, 1]},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-RJ PIC 9(4)."]))


# 7. PREFIX-SUM: somme cumulative
A(custom(
    "PREFIX-SUM", "prefix_sum", "list",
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
               ADD L-VALUES(WS-I) TO WS-SUM
               MOVE WS-SUM TO RESULT(WS-RJ)
           END-PERFORM""",
    {"inputs": {"L-VALUES": [1, 2, 3], "L-COUNT": 3},
     "expect": [1, 3, 6]},
    ws=["       01 WS-I   PIC 9(4).",
        "       01 WS-RJ   PIC 9(4).",
        "       01 WS-SUM  PIC S9(10)."]))


# 8. RUNNING-MAX: massimo scorrevole (finora)
A(custom(
    "RUNNING-MAX", "running_max", "list",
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
               IF L-VALUES(WS-I) > WS-MAX
                   MOVE L-VALUES(WS-I) TO WS-MAX
               END-IF
               MOVE WS-MAX TO RESULT(WS-RJ)
           END-PERFORM""",
    {"inputs": {"L-VALUES": [1, 3, 2, 4], "L-COUNT": 4},
     "expect": [1, 3, 3, 4]},
    ws=["       01 WS-I   PIC 9(4).",
        "       01 WS-RJ   PIC 9(4).",
        "       01 WS-MAX  PIC S9(10)."]))


# 9. MOD-K-EACH: modulo K di ogni elemento
A(custom(
    "MOD-K", "mod_k_each", "list",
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
               COMPUTE RESULT(WS-RJ) = FUNCTION MOD(L-VALUES(WS-I), L-K)
           END-PERFORM""",
    {"inputs": {"L-VALUES": [5, 10, 15], "L-COUNT": 3, "L-K": 3},
     "expect": [2, 1, 0]},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-RJ PIC 9(4)."]))


# 10. CLAMP: limita valori fra minimo e massimo
A(custom(
    "CLAMP", "clamp_values", "list",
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
               MOVE L-VALUES(WS-I) TO RESULT(WS-RJ)
               IF RESULT(WS-RJ) < L-MIN
                   MOVE L-MIN TO RESULT(WS-RJ)
               END-IF
               IF RESULT(WS-RJ) > L-MAX
                   MOVE L-MAX TO RESULT(WS-RJ)
               END-IF
           END-PERFORM""",
    {"inputs": {"L-VALUES": [1, 5, 3], "L-COUNT": 3, "L-MIN": 2, "L-MAX": 4},
     "expect": [2, 4, 3]},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-RJ PIC 9(4)."]))


# 11. RANGE-LIST: crea lista 0..n
A(custom(
    "RANGE", "range_list", "list",
    [("L-N", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Generate a list of integers from 0 to n inclusive.",
     ">>> range_list(4)", "[0, 1, 2, 3, 4]"],
    """\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 0 BY 1 UNTIL WS-I > L-N
               ADD 1 TO WS-RJ
               MOVE WS-I TO RESULT(WS-RJ)
           END-PERFORM""",
    {"inputs": {"L-N": 4},
     "expect": [0, 1, 2, 3, 4]},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-RJ PIC 9(4)."]))


# 12. MULTIPLES-OF-K: genera multipli di K
A(custom(
    "MULTIPLES", "multiples_of_k", "list",
    [("L-K", "PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Generate the first count multiples of k (k, 2k, 3k, ...).",
     ">>> multiples_of_k(3, 5)", "[3, 6, 9, 12, 15]"],
    """\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               ADD 1 TO WS-RJ
               COMPUTE RESULT(WS-RJ) = L-K * WS-I
           END-PERFORM""",
    {"inputs": {"L-K": 3, "L-COUNT": 5},
     "expect": [3, 6, 9, 12, 15]},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-RJ PIC 9(4)."]))


# 13. ODD-FILTER: filtra solo elementi dispari (lunghezza variabile)
A(custom(
    "ODD-FILTER", "odd_filter", "list",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Filter to keep only odd numbers.",
     ">>> odd_filter([1, 2, 3, 4, 5], 5)", "[1, 3, 5]"],
    """\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               COMPUTE WS-MOD = FUNCTION MOD(L-VALUES(WS-I), 2)
               IF WS-MOD NOT = 0
                   ADD 1 TO WS-RJ
                   MOVE L-VALUES(WS-I) TO RESULT(WS-RJ)
               END-IF
           END-PERFORM""",
    {"inputs": {"L-VALUES": [1, 2, 3, 4, 5], "L-COUNT": 5},
     "expect": [1, 3, 5]},
    ws=["       01 WS-I   PIC 9(4).",
        "       01 WS-RJ   PIC 9(4).",
        "       01 WS-MOD  PIC S9(9)."]))


# 14. EVEN-FILTER: filtra solo elementi pari
A(custom(
    "EVEN-FILTER", "even_filter", "list",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Filter to keep only even numbers.",
     ">>> even_filter([1, 2, 3, 4, 5], 5)", "[2, 4]"],
    """\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               COMPUTE WS-MOD = FUNCTION MOD(L-VALUES(WS-I), 2)
               IF WS-MOD = 0
                   ADD 1 TO WS-RJ
                   MOVE L-VALUES(WS-I) TO RESULT(WS-RJ)
               END-IF
           END-PERFORM""",
    {"inputs": {"L-VALUES": [1, 2, 3, 4, 5], "L-COUNT": 5},
     "expect": [2, 4]},
    ws=["       01 WS-I   PIC 9(4).",
        "       01 WS-RJ   PIC 9(4).",
        "       01 WS-MOD  PIC S9(9)."]))


# 15. GREATER-THAN-K: filtra elementi > K
A(custom(
    "GREATER-K", "greater_than_k", "list",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)"),
     ("L-K", "PIC S9(9)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Filter to keep only elements greater than k.",
     ">>> greater_than([1, 5, 3, 8, 2], 5, 3)", "[5, 8]"],
    """\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               IF L-VALUES(WS-I) > L-K
                   ADD 1 TO WS-RJ
                   MOVE L-VALUES(WS-I) TO RESULT(WS-RJ)
               END-IF
           END-PERFORM""",
    {"inputs": {"L-VALUES": [1, 5, 3, 8, 2], "L-COUNT": 5, "L-K": 3},
     "expect": [5, 8]},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-RJ PIC 9(4)."]))


# 16. ALTERNATE: ogni secondo elemento
A(custom(
    "ALTERNATE", "alternate", "list",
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


# 17. SIGN-CHANGE: dividi per -1 solo negativi (mantenendo positivi)
A(custom(
    "SIGN-NEG", "sign_to_positive", "list",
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
                   COMPUTE RESULT(WS-RJ) = L-VALUES(WS-I) * -1
               ELSE
                   MOVE L-VALUES(WS-I) TO RESULT(WS-RJ)
               END-IF
           END-PERFORM""",
    {"inputs": {"L-VALUES": [-5, 3, -2, 4], "L-COUNT": 4},
     "expect": [5, 3, 2, 4]},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-RJ PIC 9(4)."]))


# 18. SCALE-BY-K: moltiplica ogni elemento per K
A(custom(
    "SCALE", "scale_by_k", "list",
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
               COMPUTE RESULT(WS-RJ) = L-VALUES(WS-I) * L-K
           END-PERFORM""",
    {"inputs": {"L-VALUES": [1, 2, 3], "L-COUNT": 3, "L-K": 5},
     "expect": [5, 10, 15]},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-RJ PIC 9(4)."]))


# 19. OFFSET-RANGE: range con offset
A(custom(
    "OFFSET-RANGE", "offset_range", "list",
    [("L-START", "PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Generate count numbers starting from start.",
     ">>> offset_range(10, 3)", "[10, 11, 12]"],
    """\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM L-START BY 1 UNTIL WS-RJ >= L-COUNT
               ADD 1 TO WS-RJ
               MOVE WS-I TO RESULT(WS-RJ)
           END-PERFORM""",
    {"inputs": {"L-START": 10, "L-COUNT": 3},
     "expect": [10, 11, 12]},
    ws=["       01 WS-I PIC S9(9).",
        "       01 WS-RJ PIC 9(4)."]))


# 20. TRIPLET: triplica ogni elemento
A(custom(
    "TRIPLET", "triplet_each", "list",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Triple each element in the list.",
     ">>> triplet([1, 2, 3], 3)", "[3, 6, 9]"],
    """\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               ADD 1 TO WS-RJ
               COMPUTE RESULT(WS-RJ) = L-VALUES(WS-I) * 3
           END-PERFORM""",
    {"inputs": {"L-VALUES": [1, 2, 3], "L-COUNT": 3},
     "expect": [3, 6, 9]},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-RJ PIC 9(4)."]))


# 21. CUBE: cubica ogni elemento
A(custom(
    "CUBE", "cube_each", "list",
    [("L-VALUES", "OCCURS 15 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Return cubes of each element.",
     ">>> cube([1, 2, 3], 3)", "[1, 8, 27]"],
    """\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               ADD 1 TO WS-RJ
               COMPUTE RESULT(WS-RJ) = L-VALUES(WS-I) * L-VALUES(WS-I)
                                     * L-VALUES(WS-I)
           END-PERFORM""",
    {"inputs": {"L-VALUES": [1, 2, 3], "L-COUNT": 3},
     "expect": [1, 8, 27]},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-RJ PIC 9(4)."]))


# 22. HALF: dimezza ogni elemento (intero)
A(custom(
    "HALF", "half_each", "list",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Divide each element by 2 (integer division).",
     ">>> half([2, 4, 6, 7], 4)", "[1, 2, 3, 3]"],
    """\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               ADD 1 TO WS-RJ
               COMPUTE RESULT(WS-RJ) = L-VALUES(WS-I) / 2
           END-PERFORM""",
    {"inputs": {"L-VALUES": [2, 4, 6, 7], "L-COUNT": 4},
     "expect": [1, 2, 3, 3]},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-RJ PIC 9(4)."]))


# 23. SUBTRACT-K: sottrai K da ogni elemento
A(custom(
    "SUBTRACT-K", "subtract_k_each", "list",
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
               COMPUTE RESULT(WS-RJ) = L-VALUES(WS-I) - L-K
           END-PERFORM""",
    {"inputs": {"L-VALUES": [10, 20, 30], "L-COUNT": 3, "L-K": 5},
     "expect": [5, 15, 25]},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-RJ PIC 9(4)."]))


# 24. RUNNING-MIN: minimo scorrevole
A(custom(
    "RUNNING-MIN", "running_min", "list",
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
               IF L-VALUES(WS-I) < WS-MIN
                   MOVE L-VALUES(WS-I) TO WS-MIN
               END-IF
               MOVE WS-MIN TO RESULT(WS-RJ)
           END-PERFORM""",
    {"inputs": {"L-VALUES": [5, 3, 7, 2, 9], "L-COUNT": 5},
     "expect": [5, 3, 3, 2, 2]},
    ws=["       01 WS-I   PIC 9(4).",
        "       01 WS-RJ   PIC 9(4).",
        "       01 WS-MIN  PIC S9(10)."]))


# 25. LESS-THAN-K: filtra elementi < K
A(custom(
    "LESS-K", "less_than_k", "list",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)"),
     ("L-K", "PIC S9(9)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Filter to keep only elements less than k.",
     ">>> less_than([1, 5, 3, 8, 2], 5, 5)", "[1, 3, 2]"],
    """\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               IF L-VALUES(WS-I) < L-K
                   ADD 1 TO WS-RJ
                   MOVE L-VALUES(WS-I) TO RESULT(WS-RJ)
               END-IF
           END-PERFORM""",
    {"inputs": {"L-VALUES": [1, 5, 3, 8, 2], "L-COUNT": 5, "L-K": 5},
     "expect": [1, 3, 2]},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-RJ PIC 9(4)."]))


# 26. EQUALS-K: filtra elementi == K
A(custom(
    "EQUALS-K", "equals_k", "list",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)"),
     ("L-K", "PIC S9(9)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Filter to keep only elements equal to k.",
     ">>> equals_k([1, 5, 3, 5, 2], 5, 5)", "[5, 5]"],
    """\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               IF L-VALUES(WS-I) = L-K
                   ADD 1 TO WS-RJ
                   MOVE L-VALUES(WS-I) TO RESULT(WS-RJ)
               END-IF
           END-PERFORM""",
    {"inputs": {"L-VALUES": [1, 5, 3, 5, 2], "L-COUNT": 5, "L-K": 5},
     "expect": [5, 5]},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-RJ PIC 9(4)."]))


# 27. NOT-EQUALS-K: filtra elementi != K
A(custom(
    "NOT-EQUALS-K", "not_equals_k", "list",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)"),
     ("L-K", "PIC S9(9)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Filter to keep only elements not equal to k.",
     ">>> not_equals([1, 5, 3, 5, 2], 5, 5)", "[1, 3, 2]"],
    """\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               IF L-VALUES(WS-I) NOT = L-K
                   ADD 1 TO WS-RJ
                   MOVE L-VALUES(WS-I) TO RESULT(WS-RJ)
               END-IF
           END-PERFORM""",
    {"inputs": {"L-VALUES": [1, 5, 3, 5, 2], "L-COUNT": 5, "L-K": 5},
     "expect": [1, 3, 2]},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-RJ PIC 9(4)."]))


# 28. POWER-2: eleva al quadrato (come SQUARES ma variazione)
A(custom(
    "POWER-2-LIST", "power_of_2", "list",
    [("L-VALUES", "OCCURS 15 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Return elements raised to power 2.",
     ">>> power_2([2, 3, 4], 3)", "[4, 9, 16]"],
    """\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               ADD 1 TO WS-RJ
               COMPUTE RESULT(WS-RJ) = L-VALUES(WS-I) ** 2
           END-PERFORM""",
    {"inputs": {"L-VALUES": [2, 3, 4], "L-COUNT": 3},
     "expect": [4, 9, 16]},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-RJ PIC 9(4)."]))


# ── Batch 2 (archetypes 29-37) ─────────────────────────────────────────────────

# 29. RUNNING-SUM: somme cumulative (alias di PREFIX-SUM, diverso test)
A(custom(
    "RUNNING-SUM", "running_sum", "list",
    [("L-VALUES", "OCCURS 15 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Return cumulative sum at each position.",
     ">>> running_sum([2, 3, 4], 3)", "[2, 5, 9]"],
    """\
           MOVE 0 TO WS-SUM
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               ADD 1 TO WS-RJ
               ADD L-VALUES(WS-I) TO WS-SUM
               MOVE WS-SUM TO RESULT(WS-RJ)
           END-PERFORM""",
    {"inputs": {"L-VALUES": [2, 3, 4], "L-COUNT": 3},
     "expect": [2, 5, 9]},
    ws=["       01 WS-I   PIC 9(4).",
        "       01 WS-RJ   PIC 9(4).",
        "       01 WS-SUM  PIC S9(10)."]))


# 30. RECIPROCAL: inverso (1/x come intero, troncato)
A(custom(
    "RECIPROCAL", "reciprocal", "list",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Return integer reciprocals 1/x for each x.",
     ">>> reciprocal([1, 2, 4], 3)", "[1, 0, 0]"],
    """\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               ADD 1 TO WS-RJ
               IF L-VALUES(WS-I) NOT = 0
                   COMPUTE RESULT(WS-RJ) = 1 / L-VALUES(WS-I)
               ELSE
                   MOVE 0 TO RESULT(WS-RJ)
               END-IF
           END-PERFORM""",
    {"inputs": {"L-VALUES": [1, 2, 4], "L-COUNT": 3},
     "expect": [1, 0, 0]},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-RJ PIC 9(4)."]))


# 31. DUPLICATE-EACH: raddoppia ogni elemento inserendo copia
A(custom(
    "DUPLICATE-EACH", "duplicate_each", "list",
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


# 32. SKIP-EVERY-K: salta ogni K-esimo elemento
A(custom(
    "SKIP-EVERY-K", "skip_every_k", "list",
    [("L-VALUES", "OCCURS 25 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)"),
     ("L-K", "PIC 9(9)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Keep elements, skip every k-th element.",
     ">>> skip_every_k([1,2,3,4,5,6], 6, 2)", "[1,3,5]"],
    """\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               COMPUTE WS-MOD = FUNCTION MOD(WS-I, L-K)
               IF WS-MOD NOT = 0
                   ADD 1 TO WS-RJ
                   MOVE L-VALUES(WS-I) TO RESULT(WS-RJ)
               END-IF
           END-PERFORM""",
    {"inputs": {"L-VALUES": [1, 2, 3, 4, 5, 6], "L-COUNT": 6, "L-K": 2},
     "expect": [1, 3, 5]},
    ws=["       01 WS-I   PIC 9(4).",
        "       01 WS-RJ   PIC 9(4).",
        "       01 WS-MOD  PIC 9(9)."]))


# 33. DIVIDE-K: dividi ogni elemento per K
A(custom(
    "DIVIDE-K", "divide_k_each", "list",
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
                   COMPUTE RESULT(WS-RJ) = L-VALUES(WS-I) / L-K
               ELSE
                   MOVE 0 TO RESULT(WS-RJ)
               END-IF
           END-PERFORM""",
    {"inputs": {"L-VALUES": [20, 40, 60], "L-COUNT": 3, "L-K": 10},
     "expect": [2, 4, 6]},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-RJ PIC 9(4)."]))


# 34. FIRST-N: prendi i primi N elementi
A(custom(
    "FIRST-N", "first_n", "list",
    [("L-VALUES", "OCCURS 25 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)"),
     ("L-N", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Return first n elements of the list.",
     ">>> first_n([1, 2, 3, 4, 5], 5, 3)", "[1, 2, 3]"],
    """\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 1 BY 1
               UNTIL WS-I > L-COUNT OR WS-I > L-N
               ADD 1 TO WS-RJ
               MOVE L-VALUES(WS-I) TO RESULT(WS-RJ)
           END-PERFORM""",
    {"inputs": {"L-VALUES": [1, 2, 3, 4, 5], "L-COUNT": 5, "L-N": 3},
     "expect": [1, 2, 3]},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-RJ PIC 9(4)."]))


# 35. LAST-N: prendi gli ultimi N elementi
A(custom(
    "LAST-N-LIST", "last_n_list", "list",
    [("L-VALUES", "OCCURS 25 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)"),
     ("L-N", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Return last n elements of the list.",
     ">>> last_n([1, 2, 3, 4, 5], 5, 3)", "[3, 4, 5]"],
    """\
           MOVE 0 TO WS-RJ
           COMPUTE WS-START = L-COUNT - L-N + 1
           IF WS-START < 1
               MOVE 1 TO WS-START
           END-IF
           PERFORM VARYING WS-I FROM WS-START BY 1
               UNTIL WS-I > L-COUNT
               ADD 1 TO WS-RJ
               MOVE L-VALUES(WS-I) TO RESULT(WS-RJ)
           END-PERFORM""",
    {"inputs": {"L-VALUES": [1, 2, 3, 4, 5], "L-COUNT": 5, "L-N": 3},
     "expect": [3, 4, 5]},
    ws=["       01 WS-I     PIC 9(4).",
        "       01 WS-RJ     PIC 9(4).",
        "       01 WS-START  PIC S9(4)."]))


# 36. COUNT-GT-K: conta elementi > K
A(custom(
    "COUNT-GT-K", "count_greater_k", "list",
    [("L-VALUES", "OCCURS 25 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)"),
     ("L-K", "PIC S9(9)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Return list with single element: count of values > k.",
     ">>> count_gt_k([1, 5, 3, 8, 2], 5, 2)", "[3]"],
    """\
           MOVE 0 TO WS-COUNT
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               IF L-VALUES(WS-I) > L-K
                   ADD 1 TO WS-COUNT
               END-IF
           END-PERFORM
           ADD 1 TO WS-RJ
           MOVE WS-COUNT TO RESULT(WS-RJ)""",
    {"inputs": {"L-VALUES": [1, 5, 3, 8, 2], "L-COUNT": 5, "L-K": 2},
     "expect": [3]},
    ws=["       01 WS-I      PIC 9(4).",
        "       01 WS-RJ      PIC 9(4).",
        "       01 WS-COUNT   PIC 9(4)."]))


# 37. SUM-ALL: somma tutti gli elementi (risultato singolo)
A(custom(
    "SUM-ALL", "sum_all", "list",
    [("L-VALUES", "OCCURS 25 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Return list with single element: sum of all values.",
     ">>> sum_all([1, 2, 3, 4], 4)", "[10]"],
    """\
           MOVE 0 TO WS-SUM
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               ADD L-VALUES(WS-I) TO WS-SUM
           END-PERFORM
           MOVE 1 TO WS-RJ
           MOVE WS-SUM TO RESULT(WS-RJ)""",
    {"inputs": {"L-VALUES": [1, 2, 3, 4], "L-COUNT": 4},
     "expect": [10]},
    ws=["       01 WS-I   PIC 9(4).",
        "       01 WS-RJ   PIC 9(4).",
        "       01 WS-SUM  PIC S9(10)."]))


# ── Batch 3 (archetypes 38-47) ─────────────────────────────────────────────────

# 38. MAX-ALL: massimo di tutti gli elementi (risultato singolo)
A(custom(
    "MAX-ALL", "max_all", "list",
    [("L-VALUES", "OCCURS 25 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Return list with single element: max of all values.",
     ">>> max_all([3, 1, 4, 1, 5], 5)", "[5]"],
    """\
           MOVE -999999 TO WS-MAX
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               IF L-VALUES(WS-I) > WS-MAX
                   MOVE L-VALUES(WS-I) TO WS-MAX
               END-IF
           END-PERFORM
           MOVE 1 TO WS-RJ
           MOVE WS-MAX TO RESULT(WS-RJ)""",
    {"inputs": {"L-VALUES": [3, 1, 4, 1, 5], "L-COUNT": 5},
     "expect": [5]},
    ws=["       01 WS-I   PIC 9(4).",
        "       01 WS-RJ   PIC 9(4).",
        "       01 WS-MAX  PIC S9(10)."]))


# 39. MIN-ALL: minimo di tutti gli elementi (risultato singolo)
A(custom(
    "MIN-ALL", "min_all", "list",
    [("L-VALUES", "OCCURS 25 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Return list with single element: min of all values.",
     ">>> min_all([3, 1, 4, 1, 5], 5)", "[1]"],
    """\
           MOVE 999999 TO WS-MIN
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               IF L-VALUES(WS-I) < WS-MIN
                   MOVE L-VALUES(WS-I) TO WS-MIN
               END-IF
           END-PERFORM
           MOVE 1 TO WS-RJ
           MOVE WS-MIN TO RESULT(WS-RJ)""",
    {"inputs": {"L-VALUES": [3, 1, 4, 1, 5], "L-COUNT": 5},
     "expect": [1]},
    ws=["       01 WS-I   PIC 9(4).",
        "       01 WS-RJ   PIC 9(4).",
        "       01 WS-MIN  PIC S9(10)."]))


# 40. PRODUCT-ALL: prodotto di tutti gli elementi
A(custom(
    "PRODUCT-ALL", "product_all", "list",
    [("L-VALUES", "OCCURS 10 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Return list with single element: product of all values.",
     ">>> product_all([1, 2, 3, 4], 4)", "[24]"],
    """\
           MOVE 1 TO WS-PROD
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               COMPUTE WS-PROD = WS-PROD * L-VALUES(WS-I)
           END-PERFORM
           MOVE 1 TO WS-RJ
           MOVE WS-PROD TO RESULT(WS-RJ)""",
    {"inputs": {"L-VALUES": [1, 2, 3, 4], "L-COUNT": 4},
     "expect": [24]},
    ws=["       01 WS-I    PIC 9(4).",
        "       01 WS-RJ    PIC 9(4).",
        "       01 WS-PROD  PIC S9(10)."]))


# 41. INCREMENT-ALL: incrementa ogni elemento di 1
A(custom(
    "INCREMENT-ALL", "increment_all", "list",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Increment each element by 1.",
     ">>> increment_all([0, 1, 2], 3)", "[1, 2, 3]"],
    """\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               ADD 1 TO WS-RJ
               COMPUTE RESULT(WS-RJ) = L-VALUES(WS-I) + 1
           END-PERFORM""",
    {"inputs": {"L-VALUES": [0, 1, 2], "L-COUNT": 3},
     "expect": [1, 2, 3]},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-RJ PIC 9(4)."]))


# 42. DECREMENT-ALL: decrementa ogni elemento di 1
A(custom(
    "DECREMENT-ALL", "decrement_all", "list",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Decrement each element by 1.",
     ">>> decrement_all([1, 2, 3], 3)", "[0, 1, 2]"],
    """\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               ADD 1 TO WS-RJ
               COMPUTE RESULT(WS-RJ) = L-VALUES(WS-I) - 1
           END-PERFORM""",
    {"inputs": {"L-VALUES": [1, 2, 3], "L-COUNT": 3},
     "expect": [0, 1, 2]},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-RJ PIC 9(4)."]))


# 43. EVEN-INDICES: prendi elementi agli indici pari (0, 2, 4, ...)
A(custom(
    "EVEN-INDICES", "even_indices", "list",
    [("L-VALUES", "OCCURS 25 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Get elements at even indices (0-based).",
     ">>> even_indices([10, 20, 30, 40, 50], 5)", "[10, 30, 50]"],
    """\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 1 BY 2 UNTIL WS-I > L-COUNT
               ADD 1 TO WS-RJ
               MOVE L-VALUES(WS-I) TO RESULT(WS-RJ)
           END-PERFORM""",
    {"inputs": {"L-VALUES": [10, 20, 30, 40, 50], "L-COUNT": 5},
     "expect": [10, 30, 50]},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-RJ PIC 9(4)."]))


# 44. ODD-INDICES: prendi elementi agli indici dispari (1, 3, 5, ...)
A(custom(
    "ODD-INDICES", "odd_indices", "list",
    [("L-VALUES", "OCCURS 25 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Get elements at odd indices (0-based).",
     ">>> odd_indices([10, 20, 30, 40, 50], 5)", "[20, 40]"],
    """\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 2 BY 2 UNTIL WS-I > L-COUNT
               ADD 1 TO WS-RJ
               MOVE L-VALUES(WS-I) TO RESULT(WS-RJ)
           END-PERFORM""",
    {"inputs": {"L-VALUES": [10, 20, 30, 40, 50], "L-COUNT": 5},
     "expect": [20, 40]},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-RJ PIC 9(4)."]))


# 45. GREATER-OR-EQUAL-K: filtra elementi >= K
A(custom(
    "GREATER-OR-EQUAL-K", "greater_or_equal_k", "list",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)"),
     ("L-K", "PIC S9(9)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Filter to keep elements >= k.",
     ">>> greater_or_equal([1, 5, 3, 8, 2], 5, 3)", "[5, 3, 8]"],
    """\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               IF L-VALUES(WS-I) >= L-K
                   ADD 1 TO WS-RJ
                   MOVE L-VALUES(WS-I) TO RESULT(WS-RJ)
               END-IF
           END-PERFORM""",
    {"inputs": {"L-VALUES": [1, 5, 3, 8, 2], "L-COUNT": 5, "L-K": 3},
     "expect": [5, 3, 8]},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-RJ PIC 9(4)."]))


# 46. LESS-OR-EQUAL-K: filtra elementi <= K
A(custom(
    "LESS-OR-EQUAL-K", "less_or_equal_k", "list",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)"),
     ("L-K", "PIC S9(9)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Filter to keep elements <= k.",
     ">>> less_or_equal([1, 5, 3, 8, 2], 5, 5)", "[1, 5, 3, 2]"],
    """\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               IF L-VALUES(WS-I) <= L-K
                   ADD 1 TO WS-RJ
                   MOVE L-VALUES(WS-I) TO RESULT(WS-RJ)
               END-IF
           END-PERFORM""",
    {"inputs": {"L-VALUES": [1, 5, 3, 8, 2], "L-COUNT": 5, "L-K": 5},
     "expect": [1, 5, 3, 2]},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-RJ PIC 9(4)."]))


# 47. APPEND-K: aggiungi K in fondo alla lista
A(custom(
    "APPEND-K", "append_k", "list",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)"),
     ("L-K", "PIC S9(9)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Append k to the end of the list.",
     ">>> append_k([1, 2, 3], 3, 99)", "[1, 2, 3, 99]"],
    """\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               ADD 1 TO WS-RJ
               MOVE L-VALUES(WS-I) TO RESULT(WS-RJ)
           END-PERFORM
           ADD 1 TO WS-RJ
           MOVE L-K TO RESULT(WS-RJ)""",
    {"inputs": {"L-VALUES": [1, 2, 3], "L-COUNT": 3, "L-K": 99},
     "expect": [1, 2, 3, 99]},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-RJ PIC 9(4)."]))


# ── Batch 4 (archetypes 48-57) ─────────────────────────────────────────────────

# 48. SKIP-FIRST-N: salta i primi N elementi
A(custom(
    "SKIP-FIRST-N", "skip_first_n", "list",
    [("L-VALUES", "OCCURS 25 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)"),
     ("L-N", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Skip first n elements.",
     ">>> skip_first_n([1, 2, 3, 4, 5], 5, 2)", "[3, 4, 5]"],
    """\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               IF WS-I > L-N
                   ADD 1 TO WS-RJ
                   MOVE L-VALUES(WS-I) TO RESULT(WS-RJ)
               END-IF
           END-PERFORM""",
    {"inputs": {"L-VALUES": [1, 2, 3, 4, 5], "L-COUNT": 5, "L-N": 2},
     "expect": [3, 4, 5]},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-RJ PIC 9(4)."]))


# 49. SKIP-LAST-N: salta gli ultimi N elementi
A(custom(
    "SKIP-LAST-N", "skip_last_n", "list",
    [("L-VALUES", "OCCURS 25 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)"),
     ("L-N", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Skip last n elements.",
     ">>> skip_last_n([1, 2, 3, 4, 5], 5, 2)", "[1, 2, 3]"],
    """\
           MOVE 0 TO WS-RJ
           COMPUTE WS-LIMIT = L-COUNT - L-N
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > WS-LIMIT
               ADD 1 TO WS-RJ
               MOVE L-VALUES(WS-I) TO RESULT(WS-RJ)
           END-PERFORM""",
    {"inputs": {"L-VALUES": [1, 2, 3, 4, 5], "L-COUNT": 5, "L-N": 2},
     "expect": [1, 2, 3]},
    ws=["       01 WS-I     PIC 9(4).",
        "       01 WS-RJ     PIC 9(4).",
        "       01 WS-LIMIT  PIC 9(4)."]))


# 50. PAIR-SUMS: somma di coppie consecutive
A(custom(
    "PAIR-SUMS", "pair_sums", "list",
    [("L-VALUES", "OCCURS 25 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Sum consecutive pairs.",
     ">>> pair_sums([1, 2, 3, 4], 4)", "[3, 7]"],
    """\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 1 BY 2 UNTIL WS-I >= L-COUNT
               ADD 1 TO WS-RJ
               COMPUTE RESULT(WS-RJ) = L-VALUES(WS-I)
                                     + L-VALUES(WS-I + 1)
           END-PERFORM""",
    {"inputs": {"L-VALUES": [1, 2, 3, 4], "L-COUNT": 4},
     "expect": [3, 7]},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-RJ PIC 9(4)."]))


# 51. DIFF-CONSECUTIVE: differenze tra elementi consecutivi
A(custom(
    "DIFF-CONSECUTIVE", "diff_consecutive", "list",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Compute differences between consecutive elements.",
     ">>> diff_consecutive([1, 3, 5, 9], 4)", "[2, 2, 4]"],
    """\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 1 BY 1
               UNTIL WS-I >= L-COUNT
               ADD 1 TO WS-RJ
               COMPUTE RESULT(WS-RJ) = L-VALUES(WS-I + 1)
                                     - L-VALUES(WS-I)
           END-PERFORM""",
    {"inputs": {"L-VALUES": [1, 3, 5, 9], "L-COUNT": 4},
     "expect": [2, 2, 4]},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-RJ PIC 9(4)."]))


# 52. ZERO-PADS: aggiunge zeri in fondo fino a dimensione K
A(custom(
    "ZERO-PADS", "zero_pad", "list",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)"),
     ("L-SIZE", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Pad with zeros to reach size.",
     ">>> zero_pad([1, 2], 2, 5)", "[1, 2, 0, 0, 0]"],
    """\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               ADD 1 TO WS-RJ
               MOVE L-VALUES(WS-I) TO RESULT(WS-RJ)
           END-PERFORM
           PERFORM VARYING WS-I FROM WS-RJ BY 1
               UNTIL WS-I > L-SIZE
               ADD 1 TO WS-RJ
               MOVE 0 TO RESULT(WS-RJ)
           END-PERFORM""",
    {"inputs": {"L-VALUES": [1, 2], "L-COUNT": 2, "L-SIZE": 5},
     "expect": [1, 2, 0, 0, 0]},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-RJ PIC 9(4)."]))


# 53. REPEAT-K: ripeti ogni elemento K volte
A(custom(
    "REPEAT-K", "repeat_k", "list",
    [("L-VALUES", "OCCURS 15 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)"),
     ("L-K", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Repeat each element k times.",
     ">>> repeat_k([1, 2], 2, 2)", "[1, 1, 2, 2]"],
    """\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               PERFORM VARYING WS-J FROM 1 BY 1 UNTIL WS-J > L-K
                   ADD 1 TO WS-RJ
                   MOVE L-VALUES(WS-I) TO RESULT(WS-RJ)
               END-PERFORM
           END-PERFORM""",
    {"inputs": {"L-VALUES": [1, 2], "L-COUNT": 2, "L-K": 2},
     "expect": [1, 1, 2, 2]},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-J PIC 9(4).",
        "       01 WS-RJ PIC 9(4)."]))


# 54. SIGN-OF: estrai segno di ogni elemento (+1, 0, -1)
A(custom(
    "SIGN-OF", "sign_of", "list",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Return sign of each element: 1 (pos), 0, -1 (neg).",
     ">>> sign_of([-5, 0, 3], 3)", "[-1, 0, 1]"],
    """\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               ADD 1 TO WS-RJ
               IF L-VALUES(WS-I) > 0
                   MOVE 1 TO RESULT(WS-RJ)
               ELSE IF L-VALUES(WS-I) < 0
                   MOVE -1 TO RESULT(WS-RJ)
               ELSE
                   MOVE 0 TO RESULT(WS-RJ)
               END-IF
               END-IF
           END-PERFORM""",
    {"inputs": {"L-VALUES": [-5, 0, 3], "L-COUNT": 3},
     "expect": [-1, 0, 1]},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-RJ PIC 9(4)."]))


# 55. PARITY: controlla parità (1 pari, 0 dispari)
A(custom(
    "PARITY", "parity", "list",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Return parity: 1 if even, 0 if odd.",
     ">>> parity([1, 2, 3, 4], 4)", "[0, 1, 0, 1]"],
    """\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               ADD 1 TO WS-RJ
               COMPUTE WS-MOD = FUNCTION MOD(L-VALUES(WS-I), 2)
               IF WS-MOD = 0
                   MOVE 1 TO RESULT(WS-RJ)
               ELSE
                   MOVE 0 TO RESULT(WS-RJ)
               END-IF
           END-PERFORM""",
    {"inputs": {"L-VALUES": [1, 2, 3, 4], "L-COUNT": 4},
     "expect": [0, 1, 0, 1]},
    ws=["       01 WS-I   PIC 9(4).",
        "       01 WS-RJ   PIC 9(4).",
        "       01 WS-MOD  PIC 9(9)."]))


# 56. DISTINCT: filtra elementi unici (semplice, ordine mantenuto)
A(custom(
    "DISTINCT", "distinct", "list",
    [("L-VALUES", "OCCURS 25 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Keep first occurrence of each value (order preserved).",
     ">>> distinct([1, 2, 1, 3, 2], 5)", "[1, 2, 3]"],
    """\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               MOVE 1 TO WS-FOUND
               PERFORM VARYING WS-J FROM 1 BY 1
                   UNTIL WS-J >= WS-I
                   IF L-VALUES(WS-I) = L-VALUES(WS-J)
                       IF WS-J < WS-I
                           MOVE 0 TO WS-FOUND
                       END-IF
                   END-IF
               END-PERFORM
               IF WS-FOUND = 1
                   ADD 1 TO WS-RJ
                   MOVE L-VALUES(WS-I) TO RESULT(WS-RJ)
               END-IF
           END-PERFORM""",
    {"inputs": {"L-VALUES": [1, 2, 1, 3, 2], "L-COUNT": 5},
     "expect": [1, 2, 3]},
    ws=["       01 WS-I     PIC 9(4).",
        "       01 WS-J     PIC 9(4).",
        "       01 WS-RJ     PIC 9(4).",
        "       01 WS-FOUND  PIC 9."]))


# 57. MODULO-RESULTS: applica modulo K a ogni elemento
A(custom(
    "MODULO-RESULTS", "modulo_k_results", "list",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)"),
     ("L-K", "PIC 9(9)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Apply modulo k to each element.",
     ">>> modulo_k_results([7, 10, 15], 3, 5)", "[2, 0, 0]"],
    """\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               ADD 1 TO WS-RJ
               COMPUTE RESULT(WS-RJ) = FUNCTION MOD(L-VALUES(WS-I), L-K)
           END-PERFORM""",
    {"inputs": {"L-VALUES": [7, 10, 15], "L-COUNT": 3, "L-K": 5},
     "expect": [2, 0, 0]},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-RJ PIC 9(4)."]))


# ── Batch 5 (archetypes 58-67) ─────────────────────────────────────────────────

# 58. CUMULATIVE-PRODUCT: prodotto cumulativo
A(custom(
    "CUMULATIVE-PRODUCT", "cumulative_product", "list",
    [("L-VALUES", "OCCURS 10 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Return cumulative products.",
     ">>> cumulative_product([1, 2, 3, 2], 4)", "[1, 2, 6, 12]"],
    """\
           MOVE 1 TO WS-PROD
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               ADD 1 TO WS-RJ
               COMPUTE WS-PROD = WS-PROD * L-VALUES(WS-I)
               MOVE WS-PROD TO RESULT(WS-RJ)
           END-PERFORM""",
    {"inputs": {"L-VALUES": [1, 2, 3, 2], "L-COUNT": 4},
     "expect": [1, 2, 6, 12]},
    ws=["       01 WS-I    PIC 9(4).",
        "       01 WS-RJ    PIC 9(4).",
        "       01 WS-PROD  PIC S9(10)."]))


# 59. THRESHOLD-BINARY: converti a 0/1 basato su soglia K
A(custom(
    "THRESHOLD-BINARY", "threshold_binary", "list",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)"),
     ("L-K", "PIC S9(9)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Convert to binary: 1 if >= k, 0 otherwise.",
     ">>> threshold_binary([1, 5, 3, 8, 2], 5, 4)", "[0, 1, 0, 1, 0]"],
    """\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               ADD 1 TO WS-RJ
               IF L-VALUES(WS-I) >= L-K
                   MOVE 1 TO RESULT(WS-RJ)
               ELSE
                   MOVE 0 TO RESULT(WS-RJ)
               END-IF
           END-PERFORM""",
    {"inputs": {"L-VALUES": [1, 5, 3, 8, 2], "L-COUNT": 5, "L-K": 4},
     "expect": [0, 1, 0, 1, 0]},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-RJ PIC 9(4)."]))


# 60. CLAMP-MIN: limita il minimo (max con K)
A(custom(
    "CLAMP-MIN", "clamp_min", "list",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)"),
     ("L-MIN", "PIC S9(9)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Clamp minimum: replace values < min with min.",
     ">>> clamp_min([1, 5, 3, -2], 4, 2)", "[2, 5, 3, 2]"],
    """\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               ADD 1 TO WS-RJ
               IF L-VALUES(WS-I) < L-MIN
                   MOVE L-MIN TO RESULT(WS-RJ)
               ELSE
                   MOVE L-VALUES(WS-I) TO RESULT(WS-RJ)
               END-IF
           END-PERFORM""",
    {"inputs": {"L-VALUES": [1, 5, 3, -2], "L-COUNT": 4, "L-MIN": 2},
     "expect": [2, 5, 3, 2]},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-RJ PIC 9(4)."]))


# 61. CLAMP-MAX: limita il massimo (min con K)
A(custom(
    "CLAMP-MAX", "clamp_max", "list",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)"),
     ("L-MAX", "PIC S9(9)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Clamp maximum: replace values > max with max.",
     ">>> clamp_max([1, 5, 3, 8], 4, 6)", "[1, 5, 3, 6]"],
    """\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               ADD 1 TO WS-RJ
               IF L-VALUES(WS-I) > L-MAX
                   MOVE L-MAX TO RESULT(WS-RJ)
               ELSE
                   MOVE L-VALUES(WS-I) TO RESULT(WS-RJ)
               END-IF
           END-PERFORM""",
    {"inputs": {"L-VALUES": [1, 5, 3, 8], "L-COUNT": 4, "L-MAX": 6},
     "expect": [1, 5, 3, 6]},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-RJ PIC 9(4)."]))


# 62. OFFSET-ADD: aggiungi offset a ogni elemento
A(custom(
    "OFFSET-ADD", "offset_add", "list",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)"),
     ("L-OFFSET", "PIC S9(9)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Add offset to each element.",
     ">>> offset_add([1, 2, 3], 3, 10)", "[11, 12, 13]"],
    """\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               ADD 1 TO WS-RJ
               COMPUTE RESULT(WS-RJ) = L-VALUES(WS-I) + L-OFFSET
           END-PERFORM""",
    {"inputs": {"L-VALUES": [1, 2, 3], "L-COUNT": 3, "L-OFFSET": 10},
     "expect": [11, 12, 13]},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-RJ PIC 9(4)."]))


# 63. BOOLEAN-NOT: inverti logico (0->1, nonzero->0)
A(custom(
    "BOOLEAN-NOT", "boolean_not", "list",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Logical NOT: 0->1, nonzero->0.",
     ">>> boolean_not([0, 1, 2, 0], 4)", "[1, 0, 0, 1]"],
    """\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               ADD 1 TO WS-RJ
               IF L-VALUES(WS-I) = 0
                   MOVE 1 TO RESULT(WS-RJ)
               ELSE
                   MOVE 0 TO RESULT(WS-RJ)
               END-IF
           END-PERFORM""",
    {"inputs": {"L-VALUES": [0, 1, 2, 0], "L-COUNT": 4},
     "expect": [1, 0, 0, 1]},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-RJ PIC 9(4)."]))


# 64. MAP-RANGE: mappa interi 0 a K-1
A(custom(
    "MAP-RANGE", "map_range", "list",
    [("L-N", "PIC 9(4)"),
     ("L-K", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Map from 0..n to 0..k-1 (like range modulo k).",
     ">>> map_range(6, 3)", "[0, 1, 2, 0, 1, 2]"],
    """\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 0 BY 1 UNTIL WS-I >= L-N
               ADD 1 TO WS-RJ
               COMPUTE RESULT(WS-RJ) = FUNCTION MOD(WS-I, L-K)
           END-PERFORM""",
    {"inputs": {"L-N": 6, "L-K": 3},
     "expect": [0, 1, 2, 0, 1, 2]},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-RJ PIC 9(4)."]))


# 65. LINEAR-MAP: mappa elementi a valori lineari
A(custom(
    "LINEAR-MAP", "linear_map", "list",
    [("L-START", "PIC S9(9)"),
     ("L-STEP", "PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Generate arithmetic sequence: start, start+step, ...",
     ">>> linear_map(5, 2, 4)", "[5, 7, 9, 11]"],
    """\
           MOVE 0 TO WS-RJ
           MOVE L-START TO WS-VAL
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               ADD 1 TO WS-RJ
               MOVE WS-VAL TO RESULT(WS-RJ)
               ADD L-STEP TO WS-VAL
           END-PERFORM""",
    {"inputs": {"L-START": 5, "L-STEP": 2, "L-COUNT": 4},
     "expect": [5, 7, 9, 11]},
    ws=["       01 WS-I   PIC 9(4).",
        "       01 WS-RJ   PIC 9(4).",
        "       01 WS-VAL  PIC S9(9)."]))


# 66. MIX-PAIR: mescola coppie (0,1), (2,3), ...
A(custom(
    "MIX-PAIR", "mix_pair", "list",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Mix pairs: swap (0,1), (2,3), etc.",
     ">>> mix_pair([1, 2, 3, 4], 4)", "[2, 1, 4, 3]"],
    """\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 1 BY 2 UNTIL WS-I > L-COUNT
               IF WS-I + 1 <= L-COUNT
                   ADD 1 TO WS-RJ
                   MOVE L-VALUES(WS-I + 1) TO RESULT(WS-RJ)
                   ADD 1 TO WS-RJ
                   MOVE L-VALUES(WS-I) TO RESULT(WS-RJ)
               ELSE
                   ADD 1 TO WS-RJ
                   MOVE L-VALUES(WS-I) TO RESULT(WS-RJ)
               END-IF
           END-PERFORM""",
    {"inputs": {"L-VALUES": [1, 2, 3, 4], "L-COUNT": 4},
     "expect": [2, 1, 4, 3]},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-RJ PIC 9(4)."]))


# 67. INDEX-LIST: genera lista di indici (1, 2, 3, ...)
A(custom(
    "INDEX-LIST", "index_list", "list",
    [("L-COUNT", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Generate 1-based index list from 1 to count.",
     ">>> index_list(5)", "[1, 2, 3, 4, 5]"],
    """\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               ADD 1 TO WS-RJ
               MOVE WS-I TO RESULT(WS-RJ)
           END-PERFORM""",
    {"inputs": {"L-COUNT": 5},
     "expect": [1, 2, 3, 4, 5]},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-RJ PIC 9(4)."]))


# ── Batch 6 (archetypes 68-77) ─────────────────────────────────────────────────

# 68. PREPEND-K: aggiungi K in testa alla lista
A(custom(
    "PREPEND-K", "prepend_k", "list",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)"),
     ("L-K", "PIC S9(9)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Prepend k to the beginning of the list.",
     ">>> prepend_k([1, 2, 3], 3, 99)", "[99, 1, 2, 3]"],
    """\
           MOVE 1 TO WS-RJ
           MOVE L-K TO RESULT(WS-RJ)
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               ADD 1 TO WS-RJ
               MOVE L-VALUES(WS-I) TO RESULT(WS-RJ)
           END-PERFORM""",
    {"inputs": {"L-VALUES": [1, 2, 3], "L-COUNT": 3, "L-K": 99},
     "expect": [99, 1, 2, 3]},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-RJ PIC 9(4)."]))


# 69. ABS-DIFF-CONSECUTIVE: valore assoluto delle differenze
A(custom(
    "ABS-DIFF-CONSECUTIVE", "abs_diff_consecutive", "list",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Absolute differences between consecutive elements.",
     ">>> abs_diff_consecutive([1, 3, 5, 2], 4)", "[2, 2, 3]"],
    """\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 1 BY 1
               UNTIL WS-I >= L-COUNT
               ADD 1 TO WS-RJ
               COMPUTE RESULT(WS-RJ) = FUNCTION ABS(
                   L-VALUES(WS-I + 1) - L-VALUES(WS-I))
           END-PERFORM""",
    {"inputs": {"L-VALUES": [1, 3, 5, 2], "L-COUNT": 4},
     "expect": [2, 2, 3]},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-RJ PIC 9(4)."]))


# 70. MEDIAN-SIMPLE: mediana (con array ordinato di test)
A(custom(
    "MEDIAN-SIMPLE", "median_simple", "list",
    [("L-VALUES", "OCCURS 10 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Get median value (assumes sorted input).",
     ">>> median_simple([1, 2, 3], 3)", "[2]"],
    """\
           MOVE 1 TO WS-RJ
           COMPUTE WS-MID = (L-COUNT + 1) / 2
           MOVE L-VALUES(WS-MID) TO RESULT(WS-RJ)""",
    {"inputs": {"L-VALUES": [1, 2, 3], "L-COUNT": 3},
     "expect": [2]},
    ws=["       01 WS-MID PIC 9(4).",
        "       01 WS-RJ  PIC 9(4)."]))


# 71. NEGATE-SIGN: inverte solo se negativo (per negativi)
A(custom(
    "NEGATE-SIGN", "negate_negatives", "list",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Negate only negative numbers (make all positive).",
     ">>> negate_negatives([-5, 3, -2, 4], 4)", "[5, 3, 2, 4]"],
    """\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               ADD 1 TO WS-RJ
               IF L-VALUES(WS-I) < 0
                   COMPUTE RESULT(WS-RJ) = L-VALUES(WS-I) * -1
               ELSE
                   MOVE L-VALUES(WS-I) TO RESULT(WS-RJ)
               END-IF
           END-PERFORM""",
    {"inputs": {"L-VALUES": [-5, 3, -2, 4], "L-COUNT": 4},
     "expect": [5, 3, 2, 4]},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-RJ PIC 9(4)."]))


# 72. MAX-PAIR: massimo di coppie consecutive
A(custom(
    "MAX-PAIR", "max_pair", "list",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Get max of each consecutive pair.",
     ">>> max_pair([3, 7, 2, 5], 4)", "[7, 5]"],
    """\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 1 BY 2 UNTIL WS-I >= L-COUNT
               ADD 1 TO WS-RJ
               IF L-VALUES(WS-I) >= L-VALUES(WS-I + 1)
                   MOVE L-VALUES(WS-I) TO RESULT(WS-RJ)
               ELSE
                   MOVE L-VALUES(WS-I + 1) TO RESULT(WS-RJ)
               END-IF
           END-PERFORM""",
    {"inputs": {"L-VALUES": [3, 7, 2, 5], "L-COUNT": 4},
     "expect": [7, 5]},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-RJ PIC 9(4)."]))


# 73. SORT-ASCENDING: ordina in modo ascendente (bubble sort light)
A(custom(
    "SORT-ASCENDING", "sort_ascending", "list",
    [("L-VALUES", "OCCURS 12 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Sort in ascending order (bubble sort).",
     ">>> sort_ascending([3, 1, 4, 1, 5], 5)", "[1, 1, 3, 4, 5]"],
    """\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               ADD 1 TO WS-RJ
               MOVE L-VALUES(WS-I) TO RESULT(WS-RJ)
           END-PERFORM
           PERFORM VARYING WS-I FROM 1 BY 1
               UNTIL WS-I >= L-COUNT
               PERFORM VARYING WS-J FROM 1 BY 1
                   UNTIL WS-J >= L-COUNT
                   IF RESULT(WS-J) > RESULT(WS-J + 1)
                       MOVE RESULT(WS-J) TO WS-TEMP
                       MOVE RESULT(WS-J + 1) TO RESULT(WS-J)
                       MOVE WS-TEMP TO RESULT(WS-J + 1)
                   END-IF
               END-PERFORM
           END-PERFORM""",
    {"inputs": {"L-VALUES": [3, 1, 4, 1, 5], "L-COUNT": 5},
     "expect": [1, 1, 3, 4, 5]},
    ws=["       01 WS-I    PIC 9(4).",
        "       01 WS-J    PIC 9(4).",
        "       01 WS-RJ    PIC 9(4).",
        "       01 WS-TEMP  PIC S9(9)."]))


# 74. FILTER-POSITIVE: filtra solo numeri positivi
A(custom(
    "FILTER-POSITIVE", "filter_positive", "list",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Filter to keep only positive numbers.",
     ">>> filter_positive([-5, 3, 0, -2, 4], 5)", "[3, 4]"],
    """\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               IF L-VALUES(WS-I) > 0
                   ADD 1 TO WS-RJ
                   MOVE L-VALUES(WS-I) TO RESULT(WS-RJ)
               END-IF
           END-PERFORM""",
    {"inputs": {"L-VALUES": [-5, 3, 0, -2, 4], "L-COUNT": 5},
     "expect": [3, 4]},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-RJ PIC 9(4)."]))


# 75. FILTER-NEGATIVE: filtra solo numeri negativi
A(custom(
    "FILTER-NEGATIVE", "filter_negative", "list",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Filter to keep only negative numbers.",
     ">>> filter_negative([-5, 3, 0, -2, 4], 5)", "[-5, -2]"],
    """\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               IF L-VALUES(WS-I) < 0
                   ADD 1 TO WS-RJ
                   MOVE L-VALUES(WS-I) TO RESULT(WS-RJ)
               END-IF
           END-PERFORM""",
    {"inputs": {"L-VALUES": [-5, 3, 0, -2, 4], "L-COUNT": 5},
     "expect": [-5, -2]},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-RJ PIC 9(4)."]))


# 76. FILTER-NONZERO: filtra solo non-zero
A(custom(
    "FILTER-NONZERO", "filter_nonzero", "list",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Filter to keep only non-zero values.",
     ">>> filter_nonzero([0, 1, 0, 2, 0], 5)", "[1, 2]"],
    """\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               IF L-VALUES(WS-I) NOT = 0
                   ADD 1 TO WS-RJ
                   MOVE L-VALUES(WS-I) TO RESULT(WS-RJ)
               END-IF
           END-PERFORM""",
    {"inputs": {"L-VALUES": [0, 1, 0, 2, 0], "L-COUNT": 5},
     "expect": [1, 2]},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-RJ PIC 9(4)."]))


# 77. MIN-INDEX: ritorna indice dell'elemento minimo
A(custom(
    "MIN-INDEX", "min_index", "list",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Return 1-based index of minimum value.",
     ">>> min_index([3, 1, 4, 1, 5], 5)", "[2]"],
    """\
           MOVE 999999 TO WS-MIN
           MOVE 0 TO WS-MIN-IDX
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               IF L-VALUES(WS-I) < WS-MIN
                   MOVE L-VALUES(WS-I) TO WS-MIN
                   MOVE WS-I TO WS-MIN-IDX
               END-IF
           END-PERFORM
           MOVE 1 TO WS-RJ
           MOVE WS-MIN-IDX TO RESULT(WS-RJ)""",
    {"inputs": {"L-VALUES": [3, 1, 4, 1, 5], "L-COUNT": 5},
     "expect": [2]},
    ws=["       01 WS-I        PIC 9(4).",
        "       01 WS-RJ        PIC 9(4).",
        "       01 WS-MIN       PIC S9(10).",
        "       01 WS-MIN-IDX   PIC 9(4)."]))


# ── Batch 7 (archetypes 78-80) ─────────────────────────────────────────────────

# 78. MAX-INDEX: ritorna indice dell'elemento massimo
A(custom(
    "MAX-INDEX", "max_index", "list",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Return 1-based index of maximum value.",
     ">>> max_index([3, 1, 4, 1, 5], 5)", "[5]"],
    """\
           MOVE -999999 TO WS-MAX
           MOVE 0 TO WS-MAX-IDX
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               IF L-VALUES(WS-I) > WS-MAX
                   MOVE L-VALUES(WS-I) TO WS-MAX
                   MOVE WS-I TO WS-MAX-IDX
               END-IF
           END-PERFORM
           MOVE 1 TO WS-RJ
           MOVE WS-MAX-IDX TO RESULT(WS-RJ)""",
    {"inputs": {"L-VALUES": [3, 1, 4, 1, 5], "L-COUNT": 5},
     "expect": [5]},
    ws=["       01 WS-I        PIC 9(4).",
        "       01 WS-RJ        PIC 9(4).",
        "       01 WS-MAX       PIC S9(10).",
        "       01 WS-MAX-IDX   PIC 9(4)."]))


# 79. CONCAT-LISTS: concatena due liste
A(custom(
    "CONCAT-LISTS", "concat_lists", "list",
    [("L-VALUES1", "OCCURS 15 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT1", "PIC 9(4)"),
     ("L-VALUES2", "OCCURS 15 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT2", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Concatenate two lists.",
     ">>> concat([1, 2], 2, [3, 4], 2)", "[1, 2, 3, 4]"],
    """\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT1
               ADD 1 TO WS-RJ
               MOVE L-VALUES1(WS-I) TO RESULT(WS-RJ)
           END-PERFORM
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT2
               ADD 1 TO WS-RJ
               MOVE L-VALUES2(WS-I) TO RESULT(WS-RJ)
           END-PERFORM""",
    {"inputs": {"L-VALUES1": [1, 2], "L-COUNT1": 2,
                "L-VALUES2": [3, 4], "L-COUNT2": 2},
     "expect": [1, 2, 3, 4]},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-RJ PIC 9(4)."]))


# 80. SQRT-APPROX: radice quadrata approssimata (intero)
A(custom(
    "SQRT-APPROX", "sqrt_approx", "list",
    [("L-VALUES", "OCCURS 15 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Integer square roots.",
     ">>> sqrt_approx([4, 9, 16, 25], 4)", "[2, 3, 4, 5]"],
    """\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               ADD 1 TO WS-RJ
               MOVE 0 TO WS-J
               PERFORM UNTIL WS-J * WS-J > L-VALUES(WS-I)
                   ADD 1 TO WS-J
               END-PERFORM
               SUBTRACT 1 FROM WS-J
               MOVE WS-J TO RESULT(WS-RJ)
           END-PERFORM""",
    {"inputs": {"L-VALUES": [4, 9, 16, 25], "L-COUNT": 4},
     "expect": [2, 3, 4, 5]},
    ws=["       01 WS-I PIC 9(4).",
        "       01 WS-J PIC 9(4).",
        "       01 WS-RJ PIC 9(4)."]))


# ── Validazione e riepilogo ────────────────────────────────────────────────────

if __name__ == "__main__":
    print(f"Validating {len(LISTS)} list archetypes...\n")

    passed = 0
    failed = 0

    for i, spec in enumerate(LISTS, 1):
        pid = spec["program_id"]
        ok, msg = run_one_list(spec)
        status = "PASS" if ok else "FAIL"
        print(f"[{status}] {i:2d}. {pid:20s} — {msg}")
        if ok:
            passed += 1
        else:
            failed += 1

    print(f"\n{'='*60}")
    print(f"Result: {passed}/{len(LISTS)} validated")
    print(f"{'='*60}")
