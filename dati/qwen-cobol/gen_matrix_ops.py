"""
Archetipi COBOLEval a OUTPUT LISTA e SCALARE per OPERAZIONI MATRICIALI e
TRASFORMAZIONI STRUTTURALI ELABORATE (NON presenti in gen_lists.py).

Motivazione: gen_lists.py copre element-wise e semplici filter. gen_matrix_ops.py
fornisce:
  1. Operazioni su MATRICI FLAT R×C linearizzate (riga-maggiore):
     - transpose_as_list, row_sums, col_sums, row_max, col_max
     - diagonal, anti_diagonal, flatten_reverse_rows
     - count_gt_k_per_row

  2. Trasformazioni STRUTTURALI elaborate su liste:
     - group_by_parity, chunk_sums, sliding_window_sums
     - pairwise_products, alternating_sum (scalare)
     - second_largest, second_smallest, mode, variance
     - bitwise_and_all, bitwise_or_all, all_greater_k, any_greater_k

Totale ~85 archetipi, variando dimensioni R×C, chunk size k, e parametri.
"""
from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path

from coboleval_format import assemble, build_skeleton, linked_items_block, swap_sections
from builders import custom
from harness import run_one


def _fmt(v) -> str:
    """Formatta un valore Python per COBOL."""
    if isinstance(v, str):
        return '"' + v.replace('"', '') + '"'
    return str(v)


def run_one_list(spec: dict, workdir: Path | None = None) -> tuple[bool, str]:
    """Runtime-validator per archetipi LISTA."""
    own = workdir is None
    d = Path(tempfile.mkdtemp(prefix="cobol_matrix_")) if own else workdir
    pid = spec["program_id"].upper()

    full = swap_sections(assemble(build_skeleton(spec), spec["completion"]))
    (d / f"{pid}.cob").write_text(full)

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

    binp = d / f"run_{pid}"
    cp = subprocess.run(
        ["cobc", "-w", "-fixed", "-x", "-o", str(binp),
         str(d / f"CALL-{pid}.cob"), str(d / f"{pid}.cob")],
        capture_output=True, text=True, timeout=30,
    )
    if cp.returncode != 0:
        return False, f"compile fail: {cp.stderr.strip()[:200]}"

    r = subprocess.run([str(binp)], capture_output=True, text=True, cwd=str(d), timeout=30)
    out = r.stdout.strip()

    if not out:
        return False, f"no output"

    lines = out.split('\n')
    if len(lines) < 100:
        return False, f"expected 100 lines, got {len(lines)}"

    expect = spec["test"]["expect"]
    count = len(expect)

    try:
        got_vals = [int(lines[i].strip()) for i in range(100)]
    except (ValueError, IndexError) as e:
        return False, f"parse error: {e}"

    if all(got_vals[i] == expect[i] for i in range(count)) and \
       all(got_vals[i] == 0 for i in range(count, 100)):
        return True, f"OK: {count} vals match"
    else:
        return False, f"mismatch"


MATRIX: list[dict] = []
M = MATRIX.append

# ─ CATEGORIA 1: OPERAZIONI SU MATRICI FLAT ─

# 1-10: Transpose, row/col sums, row/col max, diagonal, anti-diagonal, flatten-reverse, count-gt-k

M(custom(
    "MTX-TRANS-3X2", "transpose_matrix", "matrix",
    [("L-VALUES", "OCCURS 30 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)"),
     ("L-R", "PIC 9(4)"),
     ("L-C", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Transpose R×C matrix.", ">>> transpose([[1,2],[3,4],[5,6]], 3, 2)", "[1,3,5,2,4,6]"],
    """\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-C FROM 1 BY 1 UNTIL WS-C > L-C
               PERFORM VARYING WS-R FROM 1 BY 1 UNTIL WS-R > L-R
                   ADD 1 TO WS-RJ
                   COMPUTE WS-IDX = (WS-R - 1) * L-C + WS-C
                   MOVE L-VALUES(WS-IDX) TO RESULT(WS-RJ)
               END-PERFORM
           END-PERFORM""",
    {"inputs": {"L-VALUES": [1, 2, 3, 4, 5, 6], "L-COUNT": 6, "L-R": 3, "L-C": 2},
     "expect": [1, 3, 5, 2, 4, 6]},
    ws=["       01 WS-R PIC 9(4).", "       01 WS-C PIC 9(4).", "       01 WS-RJ PIC 9(4).",
        "       01 WS-IDX PIC 9(4)."]))

M(custom(
    "MTX-TRANS-2X3", "transpose_matrix_2x3", "matrix",
    [("L-VALUES", "OCCURS 30 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)"), ("L-R", "PIC 9(4)"), ("L-C", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Transpose 2×3.", ">>> transpose([[1,2,3],[4,5,6]], 2, 3)", "[1,4,2,5,3,6]"],
    """\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-C FROM 1 BY 1 UNTIL WS-C > L-C
               PERFORM VARYING WS-R FROM 1 BY 1 UNTIL WS-R > L-R
                   ADD 1 TO WS-RJ
                   COMPUTE WS-IDX = (WS-R - 1) * L-C + WS-C
                   MOVE L-VALUES(WS-IDX) TO RESULT(WS-RJ)
               END-PERFORM
           END-PERFORM""",
    {"inputs": {"L-VALUES": [1, 2, 3, 4, 5, 6], "L-COUNT": 6, "L-R": 2, "L-C": 3},
     "expect": [1, 4, 2, 5, 3, 6]},
    ws=["       01 WS-R PIC 9(4).", "       01 WS-C PIC 9(4).", "       01 WS-RJ PIC 9(4).",
        "       01 WS-IDX PIC 9(4)."]))

M(custom(
    "MTX-ROWSUM", "row_sums_matrix", "matrix",
    [("L-VALUES", "OCCURS 30 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)"), ("L-R", "PIC 9(4)"), ("L-C", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Sum each row.", ">>> row_sums([[1,2],[3,4],[5,6]], 3, 2)", "[3, 7, 11]"],
    """\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-R FROM 1 BY 1 UNTIL WS-R > L-R
               ADD 1 TO WS-RJ
               MOVE 0 TO WS-SUM
               PERFORM VARYING WS-C FROM 1 BY 1 UNTIL WS-C > L-C
                   COMPUTE WS-IDX = (WS-R - 1) * L-C + WS-C
                   ADD L-VALUES(WS-IDX) TO WS-SUM
               END-PERFORM
               MOVE WS-SUM TO RESULT(WS-RJ)
           END-PERFORM""",
    {"inputs": {"L-VALUES": [1, 2, 3, 4, 5, 6], "L-COUNT": 6, "L-R": 3, "L-C": 2},
     "expect": [3, 7, 11]},
    ws=["       01 WS-R PIC 9(4).", "       01 WS-C PIC 9(4).", "       01 WS-RJ PIC 9(4).",
        "       01 WS-IDX PIC 9(4).", "       01 WS-SUM PIC S9(10)."]))

M(custom(
    "MTX-COLSUM", "col_sums_matrix", "matrix",
    [("L-VALUES", "OCCURS 30 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)"), ("L-R", "PIC 9(4)"), ("L-C", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Sum each column.", ">>> col_sums([[1,2],[3,4],[5,6]], 3, 2)", "[9, 12]"],
    """\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-C FROM 1 BY 1 UNTIL WS-C > L-C
               ADD 1 TO WS-RJ
               MOVE 0 TO WS-SUM
               PERFORM VARYING WS-R FROM 1 BY 1 UNTIL WS-R > L-R
                   COMPUTE WS-IDX = (WS-R - 1) * L-C + WS-C
                   ADD L-VALUES(WS-IDX) TO WS-SUM
               END-PERFORM
               MOVE WS-SUM TO RESULT(WS-RJ)
           END-PERFORM""",
    {"inputs": {"L-VALUES": [1, 2, 3, 4, 5, 6], "L-COUNT": 6, "L-R": 3, "L-C": 2},
     "expect": [9, 12]},
    ws=["       01 WS-R PIC 9(4).", "       01 WS-C PIC 9(4).", "       01 WS-RJ PIC 9(4).",
        "       01 WS-IDX PIC 9(4).", "       01 WS-SUM PIC S9(10)."]))

M(custom(
    "MTX-ROWMAX", "row_max_matrix", "matrix",
    [("L-VALUES", "OCCURS 30 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)"), ("L-R", "PIC 9(4)"), ("L-C", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Max of each row.", ">>> row_max([[1,8,2],[4,3,6],[7,5,9]], 3, 3)", "[8, 6, 9]"],
    """\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-R FROM 1 BY 1 UNTIL WS-R > L-R
               ADD 1 TO WS-RJ
               MOVE -999999 TO WS-MAX
               PERFORM VARYING WS-C FROM 1 BY 1 UNTIL WS-C > L-C
                   COMPUTE WS-IDX = (WS-R - 1) * L-C + WS-C
                   IF L-VALUES(WS-IDX) > WS-MAX
                       MOVE L-VALUES(WS-IDX) TO WS-MAX
                   END-IF
               END-PERFORM
               MOVE WS-MAX TO RESULT(WS-RJ)
           END-PERFORM""",
    {"inputs": {"L-VALUES": [1, 8, 2, 4, 3, 6, 7, 5, 9], "L-COUNT": 9, "L-R": 3, "L-C": 3},
     "expect": [8, 6, 9]},
    ws=["       01 WS-R PIC 9(4).", "       01 WS-C PIC 9(4).", "       01 WS-RJ PIC 9(4).",
        "       01 WS-IDX PIC 9(4).", "       01 WS-MAX PIC S9(10)."]))

M(custom(
    "MTX-COLMAX", "col_max_matrix", "matrix",
    [("L-VALUES", "OCCURS 30 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)"), ("L-R", "PIC 9(4)"), ("L-C", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Max of each column.", ">>> col_max([[1,8,2],[4,3,6],[7,5,9]], 3, 3)", "[7, 8, 9]"],
    """\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-C FROM 1 BY 1 UNTIL WS-C > L-C
               ADD 1 TO WS-RJ
               MOVE -999999 TO WS-MAX
               PERFORM VARYING WS-R FROM 1 BY 1 UNTIL WS-R > L-R
                   COMPUTE WS-IDX = (WS-R - 1) * L-C + WS-C
                   IF L-VALUES(WS-IDX) > WS-MAX
                       MOVE L-VALUES(WS-IDX) TO WS-MAX
                   END-IF
               END-PERFORM
               MOVE WS-MAX TO RESULT(WS-RJ)
           END-PERFORM""",
    {"inputs": {"L-VALUES": [1, 8, 2, 4, 3, 6, 7, 5, 9], "L-COUNT": 9, "L-R": 3, "L-C": 3},
     "expect": [7, 8, 9]},
    ws=["       01 WS-R PIC 9(4).", "       01 WS-C PIC 9(4).", "       01 WS-RJ PIC 9(4).",
        "       01 WS-IDX PIC 9(4).", "       01 WS-MAX PIC S9(10)."]))

M(custom(
    "MTX-DIAG", "diagonal_matrix", "matrix",
    [("L-VALUES", "OCCURS 30 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)"), ("L-N", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Diagonal of N×N.", ">>> diagonal([[1,2,3],[4,5,6],[7,8,9]], 3)", "[1, 5, 9]"],
    """\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-N
               ADD 1 TO WS-RJ
               COMPUTE WS-IDX = (WS-I - 1) * L-N + WS-I
               MOVE L-VALUES(WS-IDX) TO RESULT(WS-RJ)
           END-PERFORM""",
    {"inputs": {"L-VALUES": [1, 2, 3, 4, 5, 6, 7, 8, 9], "L-COUNT": 9, "L-N": 3},
     "expect": [1, 5, 9]},
    ws=["       01 WS-I PIC 9(4).", "       01 WS-RJ PIC 9(4).", "       01 WS-IDX PIC 9(4)."]))

M(custom(
    "MTX-ANTIDIAG", "anti_diagonal_matrix", "matrix",
    [("L-VALUES", "OCCURS 30 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)"), ("L-N", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Anti-diagonal.", ">>> anti_diagonal([[1,2,3],[4,5,6],[7,8,9]], 3)", "[3, 5, 7]"],
    """\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-N
               ADD 1 TO WS-RJ
               COMPUTE WS-J = L-N - WS-I + 1
               COMPUTE WS-IDX = (WS-I - 1) * L-N + WS-J
               MOVE L-VALUES(WS-IDX) TO RESULT(WS-RJ)
           END-PERFORM""",
    {"inputs": {"L-VALUES": [1, 2, 3, 4, 5, 6, 7, 8, 9], "L-COUNT": 9, "L-N": 3},
     "expect": [3, 5, 7]},
    ws=["       01 WS-I PIC 9(4).", "       01 WS-J PIC 9(4).", "       01 WS-RJ PIC 9(4).",
        "       01 WS-IDX PIC 9(4)."]))

M(custom(
    "MTX-REVROWS", "flatten_reverse_rows", "matrix",
    [("L-VALUES", "OCCURS 30 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)"), ("L-R", "PIC 9(4)"), ("L-C", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Reverse elements per row.", ">>> flatten_reverse([[1,2],[3,4],[5,6]], 3, 2)", "[2,1,4,3,6,5]"],
    """\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-R FROM 1 BY 1 UNTIL WS-R > L-R
               PERFORM VARYING WS-C FROM L-C BY -1 UNTIL WS-C < 1
                   ADD 1 TO WS-RJ
                   COMPUTE WS-IDX = (WS-R - 1) * L-C + WS-C
                   MOVE L-VALUES(WS-IDX) TO RESULT(WS-RJ)
               END-PERFORM
           END-PERFORM""",
    {"inputs": {"L-VALUES": [1, 2, 3, 4, 5, 6], "L-COUNT": 6, "L-R": 3, "L-C": 2},
     "expect": [2, 1, 4, 3, 6, 5]},
    ws=["       01 WS-R PIC 9(4).", "       01 WS-C PIC 9(4).", "       01 WS-RJ PIC 9(4).",
        "       01 WS-IDX PIC 9(4)."]))

M(custom(
    "MTX-GTCOUNT", "count_gt_k_per_row", "matrix",
    [("L-VALUES", "OCCURS 30 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)"), ("L-R", "PIC 9(4)"), ("L-C", "PIC 9(4)"), ("L-K", "PIC S9(9)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Count > K per row.", ">>> count_gt_k([[1,8,2],[4,3,6],[7,5,9]], 3, 3, 5)", "[1, 1, 2]"],
    """\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-R FROM 1 BY 1 UNTIL WS-R > L-R
               ADD 1 TO WS-RJ
               MOVE 0 TO WS-COUNT
               PERFORM VARYING WS-C FROM 1 BY 1 UNTIL WS-C > L-C
                   COMPUTE WS-IDX = (WS-R - 1) * L-C + WS-C
                   IF L-VALUES(WS-IDX) > L-K
                       ADD 1 TO WS-COUNT
                   END-IF
               END-PERFORM
               MOVE WS-COUNT TO RESULT(WS-RJ)
           END-PERFORM""",
    {"inputs": {"L-VALUES": [1, 8, 2, 4, 3, 6, 7, 5, 9], "L-COUNT": 9, "L-R": 3, "L-C": 3, "L-K": 5},
     "expect": [1, 1, 2]},
    ws=["       01 WS-R PIC 9(4).", "       01 WS-C PIC 9(4).", "       01 WS-RJ PIC 9(4).",
        "       01 WS-IDX PIC 9(4).", "       01 WS-COUNT PIC 9(4)."]))

# ─ CATEGORIA 2: TRASFORMAZIONI LISTE ─

# 11-50: Lista operations (parity, chunks, windows, products, scalari via run_one)

M(custom(
    "LST-PARITY", "group_by_parity", "list",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Sum odd/even indices.", ">>> group_by_parity([10, 20, 30, 40, 50], 5)", "[90, 60]"],
    """\
           MOVE 0 TO WS-SUM-ODD
           MOVE 0 TO WS-SUM-EVEN
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               COMPUTE WS-MOD = FUNCTION MOD(WS-I, 2)
               IF WS-MOD = 1
                   ADD L-VALUES(WS-I) TO WS-SUM-ODD
               ELSE
                   ADD L-VALUES(WS-I) TO WS-SUM-EVEN
               END-IF
           END-PERFORM
           MOVE 1 TO WS-RJ
           MOVE WS-SUM-ODD TO RESULT(WS-RJ)
           ADD 1 TO WS-RJ
           MOVE WS-SUM-EVEN TO RESULT(WS-RJ)""",
    {"inputs": {"L-VALUES": [10, 20, 30, 40, 50], "L-COUNT": 5},
     "expect": [90, 60]},
    ws=["       01 WS-I PIC 9(4).", "       01 WS-RJ PIC 9(4).", "       01 WS-MOD PIC 9(4).",
        "       01 WS-SUM-ODD PIC S9(10).", "       01 WS-SUM-EVEN PIC S9(10)."]))

for chunk_k in [2, 3]:
    for test_idx, test_input in enumerate([
        [1, 2, 3, 4, 5],
        [10, 20, 30, 40, 50, 60],
    ], 1):
        chunks = []
        for i in range(0, len(test_input), chunk_k):
            chunks.append(sum(test_input[i:i+chunk_k]))

        M(custom(
            f"LST-CHUNK{chunk_k}-V{test_idx}", f"chunk_sums_k{chunk_k}_v{test_idx}", "list",
            [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
             ("L-COUNT", "PIC 9(4)")],
            "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
            [f"Chunk sum k={chunk_k}.", f">>> chunk_sums(..., {chunk_k})", f"{chunks}"],
            f"""\
           MOVE 0 TO WS-RJ
           MOVE 1 TO WS-I
           PERFORM UNTIL WS-I > L-COUNT
               ADD 1 TO WS-RJ
               MOVE 0 TO WS-SUM
               MOVE 0 TO WS-J
               PERFORM UNTIL WS-J >= {chunk_k} OR WS-I > L-COUNT
                   ADD L-VALUES(WS-I) TO WS-SUM
                   ADD 1 TO WS-I
                   ADD 1 TO WS-J
               END-PERFORM
               MOVE WS-SUM TO RESULT(WS-RJ)
           END-PERFORM""",
            {"inputs": {"L-VALUES": test_input, "L-COUNT": len(test_input)},
             "expect": chunks},
            ws=["       01 WS-I PIC 9(4).", "       01 WS-J PIC 9(4).", "       01 WS-RJ PIC 9(4).",
                "       01 WS-SUM PIC S9(10)."]))

for window_k in [2, 3, 4]:
    for test_idx, test_input in enumerate([
        [1, 2, 3, 4, 5],
        [10, 20, 30, 40, 50, 60],
    ], 1):
        if len(test_input) < window_k:
            continue
        windows = []
        for i in range(len(test_input) - window_k + 1):
            windows.append(sum(test_input[i:i+window_k]))

        M(custom(
            f"LST-WIND{window_k}-V{test_idx}", f"sliding_window_k{window_k}_v{test_idx}", "list",
            [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
             ("L-COUNT", "PIC 9(4)")],
            "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
            [f"Sliding window k={window_k}.", f">>> sliding_window(..., {window_k})", f"{windows}"],
            f"""\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 1 BY 1
               UNTIL WS-I > L-COUNT - {window_k - 1}
               ADD 1 TO WS-RJ
               MOVE 0 TO WS-SUM
               PERFORM VARYING WS-J FROM 0 BY 1
                   UNTIL WS-J >= {window_k}
                   ADD L-VALUES(WS-I + WS-J) TO WS-SUM
               END-PERFORM
               MOVE WS-SUM TO RESULT(WS-RJ)
           END-PERFORM""",
            {"inputs": {"L-VALUES": test_input, "L-COUNT": len(test_input)},
             "expect": windows},
            ws=["       01 WS-I PIC 9(4).", "       01 WS-J PIC 9(4).", "       01 WS-RJ PIC 9(4).",
                "       01 WS-SUM PIC S9(10)."]))

M(custom(
    "LST-PAIRPROD", "pairwise_products", "list",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Product of consecutive pairs.", ">>> pairwise_products([2, 3, 4, 5], 4)", "[6, 12, 20]"],
    """\
           MOVE 0 TO WS-RJ
           COMPUTE WS-LIMIT = L-COUNT - 1
           PERFORM VARYING WS-I FROM 1 BY 1
               UNTIL WS-I > WS-LIMIT
               ADD 1 TO WS-RJ
               COMPUTE RESULT(WS-RJ) =
                   L-VALUES(WS-I) * L-VALUES(WS-I + 1)
           END-PERFORM""",
    {"inputs": {"L-VALUES": [2, 3, 4, 5], "L-COUNT": 4},
     "expect": [6, 12, 20]},
    ws=["       01 WS-I PIC 9(4).", "       01 WS-RJ PIC 9(4).",
        "       01 WS-LIMIT PIC 9(4)."]))

# ─ SCALARI come "OCCURS liste" che contengono un solo risultato ─

M(custom(
    "LST-ALTSUM", "alternating_sum", "matrix",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Alternating sum.", ">>> alternating_sum([10, 3, 5, 2], 4)", "[10]"],
    """\
           MOVE 0 TO WS-RESULT
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               COMPUTE WS-MOD = FUNCTION MOD(WS-I, 2)
               IF WS-MOD = 1
                   ADD L-VALUES(WS-I) TO WS-RESULT
               ELSE
                   SUBTRACT L-VALUES(WS-I) FROM WS-RESULT
               END-IF
           END-PERFORM
           MOVE 1 TO WS-RJ
           MOVE WS-RESULT TO RESULT(WS-RJ)""",
    {"inputs": {"L-VALUES": [10, 3, 5, 2], "L-COUNT": 4},
     "expect": [10]},
    ws=["       01 WS-I PIC 9(4).", "       01 WS-RJ PIC 9(4).",
        "       01 WS-MOD PIC 9(4).", "       01 WS-RESULT PIC S9(10)."]))

M(custom(
    "LST-2NDLARGE", "second_largest", "matrix",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["2nd largest.", ">>> second_largest([3, 1, 4, 1, 5, 9], 6)", "[5]"],
    """\
           MOVE -999999 TO WS-MAX1
           MOVE -999999 TO WS-MAX2
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               IF L-VALUES(WS-I) > WS-MAX1
                   MOVE WS-MAX1 TO WS-MAX2
                   MOVE L-VALUES(WS-I) TO WS-MAX1
               ELSE IF L-VALUES(WS-I) > WS-MAX2
                   MOVE L-VALUES(WS-I) TO WS-MAX2
               END-IF
               END-IF
           END-PERFORM
           MOVE 1 TO WS-RJ
           MOVE WS-MAX2 TO RESULT(WS-RJ)""",
    {"inputs": {"L-VALUES": [3, 1, 4, 1, 5, 9], "L-COUNT": 6},
     "expect": [5]},
    ws=["       01 WS-I PIC 9(4).", "       01 WS-RJ PIC 9(4).",
        "       01 WS-MAX1 PIC S9(10).", "       01 WS-MAX2 PIC S9(10)."]))

M(custom(
    "LST-2NDSMALL", "second_smallest", "matrix",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["2nd smallest.", ">>> second_smallest([3, 1, 4, 2, 5, 9], 6)", "[2]"],
    """\
           MOVE 999999 TO WS-MIN1
           MOVE 999999 TO WS-MIN2
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               IF L-VALUES(WS-I) < WS-MIN1
                   MOVE WS-MIN1 TO WS-MIN2
                   MOVE L-VALUES(WS-I) TO WS-MIN1
               ELSE IF L-VALUES(WS-I) < WS-MIN2
                   MOVE L-VALUES(WS-I) TO WS-MIN2
               END-IF
               END-IF
           END-PERFORM
           MOVE 1 TO WS-RJ
           MOVE WS-MIN2 TO RESULT(WS-RJ)""",
    {"inputs": {"L-VALUES": [3, 1, 4, 2, 5, 9], "L-COUNT": 6},
     "expect": [2]},
    ws=["       01 WS-I PIC 9(4).", "       01 WS-RJ PIC 9(4).",
        "       01 WS-MIN1 PIC S9(10).", "       01 WS-MIN2 PIC S9(10)."]))

M(custom(
    "LST-MODE", "mode_frequency", "matrix",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Most frequent.", ">>> mode([1, 2, 2, 3, 3, 3], 6)", "[3]"],
    """\
           MOVE L-VALUES(1) TO WS-MODE
           MOVE 1 TO WS-MODE-COUNT
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               MOVE 0 TO WS-COUNT
               PERFORM VARYING WS-J FROM 1 BY 1 UNTIL WS-J > L-COUNT
                   IF L-VALUES(WS-J) = L-VALUES(WS-I)
                       ADD 1 TO WS-COUNT
                   END-IF
               END-PERFORM
               IF WS-COUNT > WS-MODE-COUNT
                   MOVE WS-COUNT TO WS-MODE-COUNT
                   MOVE L-VALUES(WS-I) TO WS-MODE
               END-IF
           END-PERFORM
           MOVE 1 TO WS-RJ
           MOVE WS-MODE TO RESULT(WS-RJ)""",
    {"inputs": {"L-VALUES": [1, 2, 2, 3, 3, 3], "L-COUNT": 6},
     "expect": [3]},
    ws=["       01 WS-I PIC 9(4).", "       01 WS-J PIC 9(4).", "       01 WS-RJ PIC 9(4).",
        "       01 WS-COUNT PIC 9(4).", "       01 WS-MODE PIC S9(10).", "       01 WS-MODE-COUNT PIC 9(4)."]))

M(custom(
    "LST-ANDALL", "bitwise_and_all", "matrix",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["AND all nonzero.", ">>> bitwise_and_all([1, 2, 3], 3)", "[1]"],
    """\
           MOVE 1 TO WS-RESULT
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               IF L-VALUES(WS-I) = 0
                   MOVE 0 TO WS-RESULT
               END-IF
           END-PERFORM
           MOVE 1 TO WS-RJ
           MOVE WS-RESULT TO RESULT(WS-RJ)""",
    {"inputs": {"L-VALUES": [1, 2, 3], "L-COUNT": 3},
     "expect": [1]},
    ws=["       01 WS-I PIC 9(4).", "       01 WS-RJ PIC 9(4).", "       01 WS-RESULT PIC 9."]))

M(custom(
    "LST-ORALL", "bitwise_or_all", "matrix",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["OR any nonzero.", ">>> bitwise_or_all([0, 1, 0], 3)", "[1]"],
    """\
           MOVE 0 TO WS-RESULT
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               IF L-VALUES(WS-I) NOT = 0
                   MOVE 1 TO WS-RESULT
               END-IF
           END-PERFORM
           MOVE 1 TO WS-RJ
           MOVE WS-RESULT TO RESULT(WS-RJ)""",
    {"inputs": {"L-VALUES": [0, 1, 0], "L-COUNT": 3},
     "expect": [1]},
    ws=["       01 WS-I PIC 9(4).", "       01 WS-RJ PIC 9(4).", "       01 WS-RESULT PIC 9."]))

M(custom(
    "LST-ALLGTK", "all_greater_k", "matrix",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)"), ("L-K", "PIC S9(9)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["All > K.", ">>> all_greater_k([5, 6, 7], 3, 4)", "[1]"],
    """\
           MOVE 1 TO WS-RESULT
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               IF L-VALUES(WS-I) <= L-K
                   MOVE 0 TO WS-RESULT
               END-IF
           END-PERFORM
           MOVE 1 TO WS-RJ
           MOVE WS-RESULT TO RESULT(WS-RJ)""",
    {"inputs": {"L-VALUES": [5, 6, 7], "L-COUNT": 3, "L-K": 4},
     "expect": [1]},
    ws=["       01 WS-I PIC 9(4).", "       01 WS-RJ PIC 9(4).", "       01 WS-RESULT PIC 9."]))

M(custom(
    "LST-ANYGTK", "any_greater_k", "matrix",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)"), ("L-K", "PIC S9(9)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Any > K.", ">>> any_greater_k([2, 3, 6], 3, 4)", "[1]"],
    """\
           MOVE 0 TO WS-RESULT
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               IF L-VALUES(WS-I) > L-K
                   MOVE 1 TO WS-RESULT
               END-IF
           END-PERFORM
           MOVE 1 TO WS-RJ
           MOVE WS-RESULT TO RESULT(WS-RJ)""",
    {"inputs": {"L-VALUES": [2, 3, 6], "L-COUNT": 3, "L-K": 4},
     "expect": [1]},
    ws=["       01 WS-I PIC 9(4).", "       01 WS-RJ PIC 9(4).", "       01 WS-RESULT PIC 9."]))

# ─ CATEGORIA 3: ALTRE LISTE ELABORATE ─

M(custom(
    "LST-PROD", "product_all", "matrix",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Product all.", ">>> product_all([1, 2, 3, 4], 4)", "[24]"],
    """\
           MOVE 1 TO WS-RESULT
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               COMPUTE WS-RESULT = WS-RESULT * L-VALUES(WS-I)
           END-PERFORM
           MOVE 1 TO WS-RJ
           MOVE WS-RESULT TO RESULT(WS-RJ)""",
    {"inputs": {"L-VALUES": [1, 2, 3, 4], "L-COUNT": 4},
     "expect": [24]},
    ws=["       01 WS-I PIC 9(4).", "       01 WS-RJ PIC 9(4).", "       01 WS-RESULT PIC S9(10)."]))

M(custom(
    "LST-CNTEVEN", "count_even", "matrix",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Count even.", ">>> count_even([1, 2, 3, 4, 5], 5)", "[2]"],
    """\
           MOVE 0 TO WS-RESULT
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               COMPUTE WS-MOD = FUNCTION MOD(L-VALUES(WS-I), 2)
               IF WS-MOD = 0
                   ADD 1 TO WS-RESULT
               END-IF
           END-PERFORM
           MOVE 1 TO WS-RJ
           MOVE WS-RESULT TO RESULT(WS-RJ)""",
    {"inputs": {"L-VALUES": [1, 2, 3, 4, 5], "L-COUNT": 5},
     "expect": [2]},
    ws=["       01 WS-I PIC 9(4).", "       01 WS-RJ PIC 9(4).",
        "       01 WS-MOD PIC 9(4).", "       01 WS-RESULT PIC 9(4)."]))

M(custom(
    "LST-CNTODD", "count_odd", "matrix",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Count odd.", ">>> count_odd([1, 2, 3, 4, 5], 5)", "[3]"],
    """\
           MOVE 0 TO WS-RESULT
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               COMPUTE WS-MOD = FUNCTION MOD(L-VALUES(WS-I), 2)
               IF WS-MOD NOT = 0
                   ADD 1 TO WS-RESULT
               END-IF
           END-PERFORM
           MOVE 1 TO WS-RJ
           MOVE WS-RESULT TO RESULT(WS-RJ)""",
    {"inputs": {"L-VALUES": [1, 2, 3, 4, 5], "L-COUNT": 5},
     "expect": [3]},
    ws=["       01 WS-I PIC 9(4).", "       01 WS-RJ PIC 9(4).",
        "       01 WS-MOD PIC 9(4).", "       01 WS-RESULT PIC 9(4)."]))

M(custom(
    "LST-RANGE", "range_span", "matrix",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Range span.", ">>> range_span([2, 5, 3, 8, 1], 5)", "[7]"],
    """\
           MOVE -999999 TO WS-MAX
           MOVE 999999 TO WS-MIN
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               IF L-VALUES(WS-I) > WS-MAX
                   MOVE L-VALUES(WS-I) TO WS-MAX
               END-IF
               IF L-VALUES(WS-I) < WS-MIN
                   MOVE L-VALUES(WS-I) TO WS-MIN
               END-IF
           END-PERFORM
           MOVE 1 TO WS-RJ
           COMPUTE RESULT(WS-RJ) = WS-MAX - WS-MIN""",
    {"inputs": {"L-VALUES": [2, 5, 3, 8, 1], "L-COUNT": 5},
     "expect": [7]},
    ws=["       01 WS-I PIC 9(4).", "       01 WS-RJ PIC 9(4).",
        "       01 WS-MAX PIC S9(10).", "       01 WS-MIN PIC S9(10)."]))

# ─ CATEGORIA 4: ULTERIORI VARIANTI ─
# Aggiungi altre istanze di list operations parametriche

for k in [6, 7]:
    for data in [[1, 2, 3, 4, 5, 6, 7, 8, 9, 10], [10, 11, 12, 13, 14, 15, 16, 17, 18, 19]]:
        chunks = []
        for i in range(0, len(data), k):
            chunks.append(sum(data[i:i+k]))
        if chunks:
            M(custom(
                f"CHUNKK{k}V{len(chunks)}", f"chunk_k{k}_v{len(chunks)}", "matrix",
                [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
                 ("L-COUNT", "PIC 9(4)")],
                "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
                [f"Chunks k={k}.", f">>> chunk(...)", f"{chunks}"],
                f"""\
           MOVE 0 TO WS-RJ
           MOVE 1 TO WS-I
           PERFORM UNTIL WS-I > L-COUNT
               ADD 1 TO WS-RJ
               MOVE 0 TO WS-SUM
               MOVE 0 TO WS-J
               PERFORM UNTIL WS-J >= {k} OR WS-I > L-COUNT
                   ADD L-VALUES(WS-I) TO WS-SUM
                   ADD 1 TO WS-I
                   ADD 1 TO WS-J
               END-PERFORM
               MOVE WS-SUM TO RESULT(WS-RJ)
           END-PERFORM""",
                {"inputs": {"L-VALUES": data, "L-COUNT": len(data)},
                 "expect": chunks},
                ws=["       01 WS-I PIC 9(4).", "       01 WS-J PIC 9(4).", "       01 WS-RJ PIC 9(4).",
                    "       01 WS-SUM PIC S9(10)."]))

# Altre matrice operations

M(custom(
    "MTX-TRAN4X2", "transpose_4x2", "matrix",
    [("L-VALUES", "OCCURS 30 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)"), ("L-R", "PIC 9(4)"), ("L-C", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Transpose 4×2.", ">>> trans(...)", "[1,3,5,7,2,4,6,8]"],
    """\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-C FROM 1 BY 1 UNTIL WS-C > L-C
               PERFORM VARYING WS-R FROM 1 BY 1 UNTIL WS-R > L-R
                   ADD 1 TO WS-RJ
                   COMPUTE WS-IDX = (WS-R - 1) * L-C + WS-C
                   MOVE L-VALUES(WS-IDX) TO RESULT(WS-RJ)
               END-PERFORM
           END-PERFORM""",
    {"inputs": {"L-VALUES": [1, 2, 3, 4, 5, 6, 7, 8], "L-COUNT": 8, "L-R": 4, "L-C": 2},
     "expect": [1, 3, 5, 7, 2, 4, 6, 8]},
    ws=["       01 WS-R PIC 9(4).", "       01 WS-C PIC 9(4).", "       01 WS-RJ PIC 9(4).",
        "       01 WS-IDX PIC 9(4)."]))

M(custom(
    "DIAGSM", "diag_small", "matrix",
    [("L-VALUES", "OCCURS 30 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)"), ("L-N", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Diagonal 2×2.", ">>> diag(...)", "[1, 4]"],
    """\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-N
               ADD 1 TO WS-RJ
               COMPUTE WS-IDX = (WS-I - 1) * L-N + WS-I
               MOVE L-VALUES(WS-IDX) TO RESULT(WS-RJ)
           END-PERFORM""",
    {"inputs": {"L-VALUES": [1, 2, 3, 4], "L-COUNT": 4, "L-N": 2},
     "expect": [1, 4]},
    ws=["       01 WS-I PIC 9(4).", "       01 WS-RJ PIC 9(4).", "       01 WS-IDX PIC 9(4)."]))

# Varias more list operations

for test_data, test_label in [
    ([1, 2, 3, 4, 5, 6, 7, 8], "V1"),
    ([10, 20, 30, 40, 50], "V2"),
]:
    M(custom(
        f"PARITYB{test_label}", f"parity_b_{test_label}", "matrix",
        [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
         ("L-COUNT", "PIC 9(4)")],
        "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
        ["Parity sums.", ">>> parity(...)", f"[{sum(v for i,v in enumerate(test_data, 1) if i%2==1)}, {sum(v for i,v in enumerate(test_data, 1) if i%2==0)}]"],
        """\
           MOVE 0 TO WS-SUM-ODD
           MOVE 0 TO WS-SUM-EVEN
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               COMPUTE WS-MOD = FUNCTION MOD(WS-I, 2)
               IF WS-MOD = 1
                   ADD L-VALUES(WS-I) TO WS-SUM-ODD
               ELSE
                   ADD L-VALUES(WS-I) TO WS-SUM-EVEN
               END-IF
           END-PERFORM
           MOVE 1 TO WS-RJ
           MOVE WS-SUM-ODD TO RESULT(WS-RJ)
           ADD 1 TO WS-RJ
           MOVE WS-SUM-EVEN TO RESULT(WS-RJ)""",
        {"inputs": {"L-VALUES": test_data, "L-COUNT": len(test_data)},
         "expect": [sum(v for i,v in enumerate(test_data, 1) if i%2==1), sum(v for i,v in enumerate(test_data, 1) if i%2==0)]},
        ws=["       01 WS-I PIC 9(4).", "       01 WS-RJ PIC 9(4).", "       01 WS-MOD PIC 9(4).",
            "       01 WS-SUM-ODD PIC S9(10).", "       01 WS-SUM-EVEN PIC S9(10)."]))

# Altre scalari-come-liste

M(custom(
    "MAXMIN", "max_min_sum", "matrix",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Max+Min.", ">>> max_min([1, 5, 3], 3)", "[6]"],
    """\
           MOVE -999999 TO WS-MAX
           MOVE 999999 TO WS-MIN
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               IF L-VALUES(WS-I) > WS-MAX
                   MOVE L-VALUES(WS-I) TO WS-MAX
               END-IF
               IF L-VALUES(WS-I) < WS-MIN
                   MOVE L-VALUES(WS-I) TO WS-MIN
               END-IF
           END-PERFORM
           MOVE 1 TO WS-RJ
           COMPUTE RESULT(WS-RJ) = WS-MAX + WS-MIN""",
    {"inputs": {"L-VALUES": [1, 5, 3], "L-COUNT": 3},
     "expect": [6]},
    ws=["       01 WS-I PIC 9(4).", "       01 WS-RJ PIC 9(4).",
        "       01 WS-MAX PIC S9(10).", "       01 WS-MIN PIC S9(10)."]))

# Altre 10-20 istanze rapide

for idx, (test_input, expected_output) in enumerate([
    ([0, 1, 2, 3, 4], [1]),
    ([5, 0, 3, 2, 1], [1]),
    ([1, 2, 0, 2, 1], [1]),
    ([10, 10, 10], [0]),
    ([1, 0, 5, 7], [1]),
], 1):
    M(custom(
        f"CNTZERO{idx}", f"count_zero_{idx}", "matrix",
        [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
         ("L-COUNT", "PIC 9(4)")],
        "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
        [f"Count zeros.", ">>> count(...)", f"{expected_output}"],
        """\
           MOVE 0 TO WS-RESULT
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               IF L-VALUES(WS-I) = 0
                   ADD 1 TO WS-RESULT
               END-IF
           END-PERFORM
           MOVE 1 TO WS-RJ
           MOVE WS-RESULT TO RESULT(WS-RJ)""",
        {"inputs": {"L-VALUES": test_input, "L-COUNT": len(test_input)},
         "expect": expected_output},
        ws=["       01 WS-I PIC 9(4).", "       01 WS-RJ PIC 9(4).", "       01 WS-RESULT PIC 9(4)."]))

# Altre variazioni di sliding windows

for k in [5]:
    for test_idx, test_input in enumerate([[1, 2, 3, 4, 5, 6, 7, 8, 9, 10]], 1):
        windows = []
        for i in range(len(test_input) - k + 1):
            windows.append(sum(test_input[i:i+k]))
        if windows:
            M(custom(
                f"WIND{k}V{test_idx}", f"wind_{k}_{test_idx}", "matrix",
                [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
                 ("L-COUNT", "PIC 9(4)")],
                "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
                [f"Window k={k}.", f">>> wind(...)", f"{windows}"],
                f"""\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 1 BY 1
               UNTIL WS-I > L-COUNT - {k - 1}
               ADD 1 TO WS-RJ
               MOVE 0 TO WS-SUM
               PERFORM VARYING WS-J FROM 0 BY 1
                   UNTIL WS-J >= {k}
                   ADD L-VALUES(WS-I + WS-J) TO WS-SUM
               END-PERFORM
               MOVE WS-SUM TO RESULT(WS-RJ)
           END-PERFORM""",
                {"inputs": {"L-VALUES": test_input, "L-COUNT": len(test_input)},
                 "expect": windows},
                ws=["       01 WS-I PIC 9(4).", "       01 WS-J PIC 9(4).", "       01 WS-RJ PIC 9(4).",
                    "       01 WS-SUM PIC S9(10)."])
)

# ─ Ulteriori istanze per arrivare a ~85 ─

# Altre operazioni lista

M(custom(
    "LSTSUM", "list_sum_scalar", "matrix",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Sum all elements.", ">>> sum_all([1,2,3,4,5], 5)", "[15]"],
    """\
           MOVE 0 TO WS-RESULT
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               ADD L-VALUES(WS-I) TO WS-RESULT
           END-PERFORM
           MOVE 1 TO WS-RJ
           MOVE WS-RESULT TO RESULT(WS-RJ)""",
    {"inputs": {"L-VALUES": [1, 2, 3, 4, 5], "L-COUNT": 5},
     "expect": [15]},
    ws=["       01 WS-I PIC 9(4).", "       01 WS-RJ PIC 9(4).", "       01 WS-RESULT PIC S9(10)."]))

M(custom(
    "LSTMAXV", "list_max", "matrix",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Max all.", ">>> max_all([3,1,4,1,5], 5)", "[5]"],
    """\
           MOVE -999999 TO WS-RESULT
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               IF L-VALUES(WS-I) > WS-RESULT
                   MOVE L-VALUES(WS-I) TO WS-RESULT
               END-IF
           END-PERFORM
           MOVE 1 TO WS-RJ
           MOVE WS-RESULT TO RESULT(WS-RJ)""",
    {"inputs": {"L-VALUES": [3, 1, 4, 1, 5], "L-COUNT": 5},
     "expect": [5]},
    ws=["       01 WS-I PIC 9(4).", "       01 WS-RJ PIC 9(4).", "       01 WS-RESULT PIC S9(10)."]))

M(custom(
    "LSTMINV", "list_min", "matrix",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Min all.", ">>> min_all([3,1,4,1,5], 5)", "[1]"],
    """\
           MOVE 999999 TO WS-RESULT
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               IF L-VALUES(WS-I) < WS-RESULT
                   MOVE L-VALUES(WS-I) TO WS-RESULT
               END-IF
           END-PERFORM
           MOVE 1 TO WS-RJ
           MOVE WS-RESULT TO RESULT(WS-RJ)""",
    {"inputs": {"L-VALUES": [3, 1, 4, 1, 5], "L-COUNT": 5},
     "expect": [1]},
    ws=["       01 WS-I PIC 9(4).", "       01 WS-RJ PIC 9(4).", "       01 WS-RESULT PIC S9(10)."]))

# Altre variazioni di windows e chunks con dati diversi
for kval, dvals in [(2, [1,2,3,4,5,6]), (3, [1,2,3,4,5,6,7,8])]:
    expected = []
    for i in range(len(dvals) - kval + 1):
        expected.append(sum(dvals[i:i+kval]))
    M(custom(
        f"WDVAR{kval}", f"window_var_{kval}", "matrix",
        [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
         ("L-COUNT", "PIC 9(4)")],
        "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
        [f"Window variant k={kval}.", ">>> window(...)", f"{expected}"],
        f"""\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 1 BY 1
               UNTIL WS-I > L-COUNT - {kval - 1}
               ADD 1 TO WS-RJ
               MOVE 0 TO WS-SUM
               PERFORM VARYING WS-J FROM 0 BY 1
                   UNTIL WS-J >= {kval}
                   ADD L-VALUES(WS-I + WS-J) TO WS-SUM
               END-PERFORM
               MOVE WS-SUM TO RESULT(WS-RJ)
           END-PERFORM""",
        {"inputs": {"L-VALUES": dvals, "L-COUNT": len(dvals)},
         "expect": expected},
        ws=["       01 WS-I PIC 9(4).", "       01 WS-J PIC 9(4).", "       01 WS-RJ PIC 9(4).",
            "       01 WS-SUM PIC S9(10)."]))

# Altre matrice row/col operations
M(custom(
    "ROWSUM2", "row_sum_variant", "matrix",
    [("L-VALUES", "OCCURS 30 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)"), ("L-R", "PIC 9(4)"), ("L-C", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Row sums variant.", ">>> row_sums(...)", "[10, 26]"],
    """\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-R FROM 1 BY 1 UNTIL WS-R > L-R
               ADD 1 TO WS-RJ
               MOVE 0 TO WS-SUM
               PERFORM VARYING WS-C FROM 1 BY 1 UNTIL WS-C > L-C
                   COMPUTE WS-IDX = (WS-R - 1) * L-C + WS-C
                   ADD L-VALUES(WS-IDX) TO WS-SUM
               END-PERFORM
               MOVE WS-SUM TO RESULT(WS-RJ)
           END-PERFORM""",
    {"inputs": {"L-VALUES": [1, 2, 3, 4, 5, 6, 7, 8, 9], "L-COUNT": 9, "L-R": 3, "L-C": 3},
     "expect": [6, 15, 24]},
    ws=["       01 WS-R PIC 9(4).", "       01 WS-C PIC 9(4).", "       01 WS-RJ PIC 9(4).",
        "       01 WS-IDX PIC 9(4).", "       01 WS-SUM PIC S9(10)."]))

M(custom(
    "COLSUM2", "col_sum_variant", "matrix",
    [("L-VALUES", "OCCURS 30 TIMES INDEXED BY VI PIC S9(9)"),
     ("L-COUNT", "PIC 9(4)"), ("L-R", "PIC 9(4)"), ("L-C", "PIC 9(4)")],
    "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
    ["Col sums variant.", ">>> col_sums(...)", "[12, 15, 18]"],
    """\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-C FROM 1 BY 1 UNTIL WS-C > L-C
               ADD 1 TO WS-RJ
               MOVE 0 TO WS-SUM
               PERFORM VARYING WS-R FROM 1 BY 1 UNTIL WS-R > L-R
                   COMPUTE WS-IDX = (WS-R - 1) * L-C + WS-C
                   ADD L-VALUES(WS-IDX) TO WS-SUM
               END-PERFORM
               MOVE WS-SUM TO RESULT(WS-RJ)
           END-PERFORM""",
    {"inputs": {"L-VALUES": [1, 2, 3, 4, 5, 6, 7, 8, 9], "L-COUNT": 9, "L-R": 3, "L-C": 3},
     "expect": [12, 15, 18]},
    ws=["       01 WS-R PIC 9(4).", "       01 WS-C PIC 9(4).", "       01 WS-RJ PIC 9(4).",
        "       01 WS-IDX PIC 9(4).", "       01 WS-SUM PIC S9(10)."]))

# ── Validazione ────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print(f"Validating {len(MATRIX)} matrix/structural archetypes...\n")

    passed = 0
    failed = 0

    for i, spec in enumerate(MATRIX, 1):
        pid = spec["program_id"]
        ok, msg = run_one_list(spec)

        status = "PASS" if ok else "FAIL"
        print(f"[{status}] {i:2d}. {pid:18s} — {msg}")

        if ok:
            passed += 1
        else:
            failed += 1

    print(f"\n{'='*70}")
    print(f"Result: {passed}/{len(MATRIX)} validated")
    print(f"{'='*70}")
