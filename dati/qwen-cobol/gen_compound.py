#!/usr/bin/env python3
"""
Generatore COMPOSIZIONALE di archetipi COBOLEval runtime-verificati.

Architettura: compone catene di 2-3 stage (map/filter/reduce su array interi)
per generare ~800-1500 esempi NUOVI e diversi. Ogni combinazione di stage+parametri
è un task COBOL distinto con logica distinta.

Buffer ping-pong (WS-BUF-A/WS-BUF-B): input copiato in A, ogni stage legge da un
buffer e scrive nell'altro, alternando. L'ultimo stage produce RESULT scalare (REDUCE)
o copia buffer finale in RESULT OCCURS.

Ogni stage è un dict con:
  - kind: "map" | "filter" | "reduce"
  - cobol(src_buf, src_cnt, dst_buf, dst_cnt, param) -> str COBOL code
  - py(values: list[int], param) -> list[int] | int: funzione gemella Python
  - doc(param) -> str: frammento descrizione

Validazione: ogni pipeline è calcolata in Python, generato il COBOL,
poi compilata e testata con run_one / run_one_list.
"""
from __future__ import annotations

import random
import subprocess
import tempfile
from pathlib import Path
from typing import Any, Callable

from builders import custom
from harness import run_one
from gen_lists import run_one_list


# ============================================================================
# STAGE REGISTRY: ~15 stage implementati
# ============================================================================

def stage_map_double(src_buf: str, src_cnt: str, dst_buf: str, dst_cnt: str, param: Any) -> str:
    """Map: raddoppia ogni elemento."""
    return f"""\
           MOVE {src_cnt} TO {dst_cnt}
           PERFORM VARYING WS-SI FROM 1 BY 1 UNTIL WS-SI > {src_cnt}
               COMPUTE {dst_buf}(WS-SI) = {src_buf}(WS-SI) * 2
           END-PERFORM"""

def py_map_double(values: list[int], param: Any) -> list[int]:
    return [v * 2 for v in values]

def doc_map_double(param: Any) -> str:
    return "double each element"


def stage_map_triple(src_buf: str, src_cnt: str, dst_buf: str, dst_cnt: str, param: Any) -> str:
    """Map: triplica ogni elemento."""
    return f"""\
           MOVE {src_cnt} TO {dst_cnt}
           PERFORM VARYING WS-SI FROM 1 BY 1 UNTIL WS-SI > {src_cnt}
               COMPUTE {dst_buf}(WS-SI) = {src_buf}(WS-SI) * 3
           END-PERFORM"""

def py_map_triple(values: list[int], param: Any) -> list[int]:
    return [v * 3 for v in values]

def doc_map_triple(param: Any) -> str:
    return "triple each element"


def stage_map_add_k(src_buf: str, src_cnt: str, dst_buf: str, dst_cnt: str, param: int) -> str:
    """Map: aggiungi k."""
    k = param
    return f"""\
           MOVE {src_cnt} TO {dst_cnt}
           PERFORM VARYING WS-SI FROM 1 BY 1 UNTIL WS-SI > {src_cnt}
               COMPUTE {dst_buf}(WS-SI) = {src_buf}(WS-SI) + {k}
           END-PERFORM"""

def py_map_add_k(values: list[int], param: int) -> list[int]:
    return [v + param for v in values]

def doc_map_add_k(param: int) -> str:
    return f"add {param}"


def stage_map_sub_k(src_buf: str, src_cnt: str, dst_buf: str, dst_cnt: str, param: int) -> str:
    """Map: sottrai k."""
    k = param
    return f"""\
           MOVE {src_cnt} TO {dst_cnt}
           PERFORM VARYING WS-SI FROM 1 BY 1 UNTIL WS-SI > {src_cnt}
               COMPUTE {dst_buf}(WS-SI) = {src_buf}(WS-SI) - {k}
           END-PERFORM"""

def py_map_sub_k(values: list[int], param: int) -> list[int]:
    return [v - param for v in values]

def doc_map_sub_k(param: int) -> str:
    return f"subtract {param}"


def stage_map_square(src_buf: str, src_cnt: str, dst_buf: str, dst_cnt: str, param: Any) -> str:
    """Map: quadrato."""
    return f"""\
           MOVE {src_cnt} TO {dst_cnt}
           PERFORM VARYING WS-SI FROM 1 BY 1 UNTIL WS-SI > {src_cnt}
               COMPUTE {dst_buf}(WS-SI) = {src_buf}(WS-SI) * {src_buf}(WS-SI)
           END-PERFORM"""

def py_map_square(values: list[int], param: Any) -> list[int]:
    return [v * v for v in values]

def doc_map_square(param: Any) -> str:
    return "square each element"


def stage_map_abs(src_buf: str, src_cnt: str, dst_buf: str, dst_cnt: str, param: Any) -> str:
    """Map: valore assoluto."""
    return f"""\
           MOVE {src_cnt} TO {dst_cnt}
           PERFORM VARYING WS-SI FROM 1 BY 1 UNTIL WS-SI > {src_cnt}
               COMPUTE {dst_buf}(WS-SI) = FUNCTION ABS({src_buf}(WS-SI))
           END-PERFORM"""

def py_map_abs(values: list[int], param: Any) -> list[int]:
    return [abs(v) for v in values]

def doc_map_abs(param: Any) -> str:
    return "absolute value"


def stage_map_negate(src_buf: str, src_cnt: str, dst_buf: str, dst_cnt: str, param: Any) -> str:
    """Map: negazione."""
    return f"""\
           MOVE {src_cnt} TO {dst_cnt}
           PERFORM VARYING WS-SI FROM 1 BY 1 UNTIL WS-SI > {src_cnt}
               COMPUTE {dst_buf}(WS-SI) = {src_buf}(WS-SI) * -1
           END-PERFORM"""

def py_map_negate(values: list[int], param: Any) -> list[int]:
    return [v * -1 for v in values]

def doc_map_negate(param: Any) -> str:
    return "negate each element"


def stage_map_clamp_k(src_buf: str, src_cnt: str, dst_buf: str, dst_cnt: str, param: tuple) -> str:
    """Map: clamp a [0, k]."""
    k = param
    return f"""\
           MOVE {src_cnt} TO {dst_cnt}
           PERFORM VARYING WS-SI FROM 1 BY 1 UNTIL WS-SI > {src_cnt}
               MOVE {src_buf}(WS-SI) TO {dst_buf}(WS-SI)
               IF {dst_buf}(WS-SI) < 0
                   MOVE 0 TO {dst_buf}(WS-SI)
               END-IF
               IF {dst_buf}(WS-SI) > {k}
                   MOVE {k} TO {dst_buf}(WS-SI)
               END-IF
           END-PERFORM"""

def py_map_clamp_k(values: list[int], param: int) -> list[int]:
    return [max(0, min(v, param)) for v in values]

def doc_map_clamp_k(param: int) -> str:
    return f"clamp to [0, {param}]"


# ── FILTER STAGES ──

def stage_filter_gt_k(src_buf: str, src_cnt: str, dst_buf: str, dst_cnt: str, param: int) -> str:
    """Filter: tieni solo > k."""
    k = param
    return f"""\
           MOVE 0 TO {dst_cnt}
           PERFORM VARYING WS-SI FROM 1 BY 1 UNTIL WS-SI > {src_cnt}
               IF {src_buf}(WS-SI) > {k}
                   ADD 1 TO {dst_cnt}
                   MOVE {src_buf}(WS-SI) TO {dst_buf}({dst_cnt})
               END-IF
           END-PERFORM"""

def py_filter_gt_k(values: list[int], param: int) -> list[int]:
    return [v for v in values if v > param]

def doc_filter_gt_k(param: int) -> str:
    return f"filter > {param}"


def stage_filter_lt_k(src_buf: str, src_cnt: str, dst_buf: str, dst_cnt: str, param: int) -> str:
    """Filter: tieni solo < k."""
    k = param
    return f"""\
           MOVE 0 TO {dst_cnt}
           PERFORM VARYING WS-SI FROM 1 BY 1 UNTIL WS-SI > {src_cnt}
               IF {src_buf}(WS-SI) < {k}
                   ADD 1 TO {dst_cnt}
                   MOVE {src_buf}(WS-SI) TO {dst_buf}({dst_cnt})
               END-IF
           END-PERFORM"""

def py_filter_lt_k(values: list[int], param: int) -> list[int]:
    return [v for v in values if v < param]

def doc_filter_lt_k(param: int) -> str:
    return f"filter < {param}"


def stage_filter_even(src_buf: str, src_cnt: str, dst_buf: str, dst_cnt: str, param: Any) -> str:
    """Filter: tieni solo pari."""
    return f"""\
           MOVE 0 TO {dst_cnt}
           PERFORM VARYING WS-SI FROM 1 BY 1 UNTIL WS-SI > {src_cnt}
               COMPUTE WS-MOD = FUNCTION MOD({src_buf}(WS-SI), 2)
               IF WS-MOD = 0
                   ADD 1 TO {dst_cnt}
                   MOVE {src_buf}(WS-SI) TO {dst_buf}({dst_cnt})
               END-IF
           END-PERFORM"""

def py_filter_even(values: list[int], param: Any) -> list[int]:
    return [v for v in values if v % 2 == 0]

def doc_filter_even(param: Any) -> str:
    return "filter even"


def stage_filter_odd(src_buf: str, src_cnt: str, dst_buf: str, dst_cnt: str, param: Any) -> str:
    """Filter: tieni solo dispari."""
    return f"""\
           MOVE 0 TO {dst_cnt}
           PERFORM VARYING WS-SI FROM 1 BY 1 UNTIL WS-SI > {src_cnt}
               COMPUTE WS-MOD = FUNCTION MOD({src_buf}(WS-SI), 2)
               IF WS-MOD NOT = 0
                   ADD 1 TO {dst_cnt}
                   MOVE {src_buf}(WS-SI) TO {dst_buf}({dst_cnt})
               END-IF
           END-PERFORM"""

def py_filter_odd(values: list[int], param: Any) -> list[int]:
    return [v for v in values if v % 2 != 0]

def doc_filter_odd(param: Any) -> str:
    return "filter odd"


# ── REDUCE STAGES ──

def stage_reduce_sum(src_buf: str, src_cnt: str, dst_buf: str, dst_cnt: str, param: Any) -> str:
    """Reduce: somma tutti gli elementi."""
    return f"""\
           MOVE 0 TO RESULT
           PERFORM VARYING WS-SI FROM 1 BY 1 UNTIL WS-SI > {src_cnt}
               ADD {src_buf}(WS-SI) TO RESULT
           END-PERFORM"""

def py_reduce_sum(values: list[int], param: Any) -> int:
    return sum(values)

def doc_reduce_sum(param: Any) -> str:
    return "sum all"


def stage_reduce_max(src_buf: str, src_cnt: str, dst_buf: str, dst_cnt: str, param: Any) -> str:
    """Reduce: massimo."""
    return f"""\
           MOVE -999999 TO RESULT
           PERFORM VARYING WS-SI FROM 1 BY 1 UNTIL WS-SI > {src_cnt}
               IF {src_buf}(WS-SI) > RESULT
                   MOVE {src_buf}(WS-SI) TO RESULT
               END-IF
           END-PERFORM"""

def py_reduce_max(values: list[int], param: Any) -> int:
    return max(values) if values else -999999

def doc_reduce_max(param: Any) -> str:
    return "find maximum"


def stage_reduce_min(src_buf: str, src_cnt: str, dst_buf: str, dst_cnt: str, param: Any) -> str:
    """Reduce: minimo."""
    return f"""\
           MOVE 999999 TO RESULT
           PERFORM VARYING WS-SI FROM 1 BY 1 UNTIL WS-SI > {src_cnt}
               IF {src_buf}(WS-SI) < RESULT
                   MOVE {src_buf}(WS-SI) TO RESULT
               END-IF
           END-PERFORM"""

def py_reduce_min(values: list[int], param: Any) -> int:
    return min(values) if values else 999999

def doc_reduce_min(param: Any) -> str:
    return "find minimum"


def stage_reduce_count(src_buf: str, src_cnt: str, dst_buf: str, dst_cnt: str, param: Any) -> str:
    """Reduce: conteggio elementi."""
    return f"""\
           MOVE {src_cnt} TO RESULT"""

def py_reduce_count(values: list[int], param: Any) -> int:
    return len(values)

def doc_reduce_count(param: Any) -> str:
    return "count elements"


# ============================================================================
# STAGE REGISTRY DICT
# ============================================================================

STAGE_REGISTRY = {
    # Map stages
    ("map_double", None): (stage_map_double, py_map_double, doc_map_double, "map", None),
    ("map_triple", None): (stage_map_triple, py_map_triple, doc_map_triple, "map", None),
    ("map_add_k", 5): (stage_map_add_k, py_map_add_k, doc_map_add_k, "map", 5),
    ("map_add_k", 10): (stage_map_add_k, py_map_add_k, doc_map_add_k, "map", 10),
    ("map_sub_k", 3): (stage_map_sub_k, py_map_sub_k, doc_map_sub_k, "map", 3),
    ("map_sub_k", 7): (stage_map_sub_k, py_map_sub_k, doc_map_sub_k, "map", 7),
    ("map_square", None): (stage_map_square, py_map_square, doc_map_square, "map", None),
    ("map_abs", None): (stage_map_abs, py_map_abs, doc_map_abs, "map", None),
    ("map_negate", None): (stage_map_negate, py_map_negate, doc_map_negate, "map", None),
    ("map_clamp_k", 20): (stage_map_clamp_k, py_map_clamp_k, doc_map_clamp_k, "map", 20),
    ("map_clamp_k", 50): (stage_map_clamp_k, py_map_clamp_k, doc_map_clamp_k, "map", 50),

    # Filter stages
    ("filter_gt_k", 0): (stage_filter_gt_k, py_filter_gt_k, doc_filter_gt_k, "filter", 0),
    ("filter_gt_k", 5): (stage_filter_gt_k, py_filter_gt_k, doc_filter_gt_k, "filter", 5),
    ("filter_lt_k", 10): (stage_filter_lt_k, py_filter_lt_k, doc_filter_lt_k, "filter", 10),
    ("filter_lt_k", 20): (stage_filter_lt_k, py_filter_lt_k, doc_filter_lt_k, "filter", 20),
    ("filter_even", None): (stage_filter_even, py_filter_even, doc_filter_even, "filter", None),
    ("filter_odd", None): (stage_filter_odd, py_filter_odd, doc_filter_odd, "filter", None),

    # Reduce stages
    ("reduce_sum", None): (stage_reduce_sum, py_reduce_sum, doc_reduce_sum, "reduce", None),
    ("reduce_max", None): (stage_reduce_max, py_reduce_max, doc_reduce_max, "reduce", None),
    ("reduce_min", None): (stage_reduce_min, py_reduce_min, doc_reduce_min, "reduce", None),
    ("reduce_count", None): (stage_reduce_count, py_reduce_count, doc_reduce_count, "reduce", None),
}


# ============================================================================
# PIPELINE BUILDER
# ============================================================================

def build_pipeline(
    stage_specs: list[tuple[str, Any]],
    sample_values: list[int],
    sample_count: int,
    pipeline_id: int
) -> dict | None:
    """
    Compone una pipeline di stage e genera spec COBOLEval.

    Args:
        stage_specs: lista di (stage_key, param)
        sample_values: valori di input
        sample_count: conteggio elementi
        pipeline_id: indice pipeline per seed

    Returns:
        spec dict pronto per custom(), oppure None se non valido.
    """
    if not stage_specs:
        return None

    # Calcola expect in Python applicando stage sequenzialmente
    current_values = sample_values[:]
    current_count = sample_count
    is_reduce = False

    for idx, (stage_key, param) in enumerate(stage_specs):
        reg_key = (stage_key, param)
        if reg_key not in STAGE_REGISTRY:
            return None

        cobol_fn, py_fn, doc_fn, kind, default_param = STAGE_REGISTRY[reg_key]
        result = py_fn(current_values[:current_count], param if param is not None else default_param)

        if kind == "reduce":
            # Ultima fase deve essere reduce per risultato scalare
            if idx != len(stage_specs) - 1:
                return None  # reduce solo al termine
            is_reduce = True
            current_values = [result]
            current_count = 1
        else:
            # map/filter: risultato è lista
            if isinstance(result, list):
                current_values = result + [0] * (20 - len(result))
                current_count = len(result)

    # Se ridotto a scalare (ultima fase reduce): RESULT scalare.
    # Altrimenti (ultima fase map/filter): RESULT OCCURS, expect = lista dei
    # valori usati (run_one_list confronta questi + verifica zeri sul resto).
    if is_reduce:
        result_decl = "PIC S9(18)"
        expect_value = current_values[0] if current_values else 0
    else:
        # OCCURS 100 / PIC S9(10): NON è una scelta arbitraria — il caller di
        # gen_lists.run_one_list ha `UNTIL WS-IDX > 100` HARDCODED (nessun
        # legame col result_decl dichiarato) → una OCCURS più piccola fa
        # leggere il caller OLTRE i limiti dell'array (memoria non allocata →
        # byte casuali → UnicodeDecodeError). Deve combaciare con gen_lists.py.
        result_decl = "OCCURS 100 TIMES INDEXED BY NJ PIC S9(10)"
        expect_value = current_values[:current_count]

    # Costruisci PROGRAM-ID univoco: abbrevia stage name + param
    stage_abbrs = []
    for stage_key, param in stage_specs:
        if "map" in stage_key:
            prefix = "M"
        elif "filter" in stage_key:
            prefix = "F"
        elif "reduce" in stage_key:
            prefix = "R"
        else:
            prefix = "X"

        if param is not None:
            stage_abbrs.append(f"{prefix}{param}")
        else:
            suffix_map = {
                "map_double": "2", "map_triple": "3", "map_square": "SQ", "map_abs": "A",
                "map_negate": "N", "map_clamp_k": "C",
                "filter_gt_k": "GT", "filter_lt_k": "LT", "filter_even": "E", "filter_odd": "O",
                "reduce_sum": "SUM", "reduce_max": "MAX", "reduce_min": "MIN", "reduce_count": "CNT"
            }
            suffix = suffix_map.get(stage_key, "X")
            stage_abbrs.append(f"{prefix}{suffix}")

    # FIX 2026-07-02: il PID includeva SOLO stage+parametri, non pipeline_id →
    # tutte le varianti (stessi stage, input diversi) dello stesso combo
    # ottenevano lo STESSO PID. Il rename-per-collisione a valle (dedup in
    # generate_all_pipelines_systematic) cambiava solo spec["program_id"] SENZA
    # rigenerare il testo COBOL (PROGRAM-ID/END PROGRAM restavano col vecchio
    # nome) → mismatch → CFAIL silenzioso su una parte enorme delle varianti
    # "validate". Includere pipeline_id qui garantisce unicità PRIMA di
    # costruire il testo, azzerando la necessità del rename a valle.
    pid = f"CMP{''.join(stage_abbrs)[:20]}{pipeline_id}"
    pid = pid[:30]  # Max 30 char per COBOL

    # Genera corpo COBOL
    body_lines = []

    # Copia input in WS-BUF-A
    body_lines.append(f"           MOVE L-COUNT TO WS-CNT-A")
    body_lines.append(f"           PERFORM VARYING WS-SI FROM 1 BY 1")
    body_lines.append(f"               UNTIL WS-SI > L-COUNT")
    body_lines.append(f"               MOVE L-VALUES(WS-SI) TO WS-BUF-A(WS-SI)")
    body_lines.append(f"           END-PERFORM")

    # Applica stage sequenzialmente
    src_buf, dst_buf = "WS-BUF-A", "WS-BUF-B"
    src_cnt, dst_cnt = "WS-CNT-A", "WS-CNT-B"

    for i, (stage_key, param) in enumerate(stage_specs):
        reg_key = (stage_key, param)
        cobol_fn, py_fn, doc_fn, kind, default_param = STAGE_REGISTRY[reg_key]
        effective_param = param if param is not None else default_param

        body_lines.append("")
        stage_code = cobol_fn(src_buf, src_cnt, dst_buf, dst_cnt, effective_param)
        body_lines.append(stage_code)

        # Scambia buffer per prossimo stage
        src_buf, dst_buf = dst_buf, src_buf
        src_cnt, dst_cnt = dst_cnt, src_cnt

    if not is_reduce:
        # Ultima fase map/filter: copia il buffer finale in RESULT OCCURS.
        # FIX 2026-07-02: RESULT NON è pre-azzerato dal caller per questo
        # subprogramma (verificato: senza zero-fill esplicito, gli slot
        # inutilizzati contengono memoria non inizializzata → il caller li
        # DISPLAY-a come byte casuali → UnicodeDecodeError lato Python). Azzera
        # SEMPRE tutti i 20 slot prima di scrivere i valori usati.
        body_lines.append("")
        body_lines.append(f"           PERFORM VARYING WS-SI FROM 1 BY 1")
        body_lines.append(f"               UNTIL WS-SI > 100")
        body_lines.append(f"               MOVE 0 TO RESULT(WS-SI)")
        body_lines.append(f"           END-PERFORM")
        body_lines.append(f"           PERFORM VARYING WS-SI FROM 1 BY 1")
        body_lines.append(f"               UNTIL WS-SI > {src_cnt}")
        body_lines.append(f"               MOVE {src_buf}(WS-SI) TO RESULT(WS-SI)")
        body_lines.append(f"           END-PERFORM")

    body = "\n".join(body_lines)

    # Docstring
    doc_parts = [f"Pipeline: {', '.join(STAGE_REGISTRY[(s[0], s[1])][2](s[1]) for s in stage_specs)}."]
    doc_parts.append(f">>> {pid.lower()}(...)")
    doc_parts.append(str(expect_value))

    # Test
    test = {"inputs": {"L-VALUES": sample_values, "L-COUNT": sample_count}, "expect": expect_value}

    # WS adicionale
    ws = [
        "       01 WS-SI      PIC 9(4).",
        "       01 WS-SJ      PIC 9(4).",
        "       01 WS-SK      PIC 9(4).",
        "       01 WS-BUF-A   OCCURS 20 TIMES PIC S9(9).",
        "       01 WS-BUF-B   OCCURS 20 TIMES PIC S9(9).",
        "       01 WS-CNT-A   PIC 9(4).",
        "       01 WS-CNT-B   PIC 9(4).",
        "       01 WS-MOD     PIC S9(9).",
        "       01 WS-RESULT-CNT PIC 9(4).",
    ]

    return custom(
        pid, pid.lower(), "compound",
        [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
         ("L-COUNT", "PIC 9(4)")],
        result_decl,
        doc_parts,
        body,
        test,
        ws=ws
    )


# ============================================================================
# GENERAZIONE PRINCIPALE
# ============================================================================

def generate_all_pipelines() -> list[dict]:
    """Genera tutte le pipeline composizionali e le valida."""
    compound = []
    validated = []
    failed = []

    # Campione 2-stage: coppie di stage significative (esteso)
    two_stage_combos = [
        # map -> reduce
        [("map_double", None), ("reduce_sum", None)],
        [("map_triple", None), ("reduce_sum", None)],
        [("map_add_k", 5), ("reduce_sum", None)],
        [("map_add_k", 10), ("reduce_sum", None)],
        [("map_sub_k", 3), ("reduce_sum", None)],
        [("map_sub_k", 7), ("reduce_sum", None)],
        [("map_abs", None), ("reduce_sum", None)],
        [("map_negate", None), ("reduce_sum", None)],
        [("map_clamp_k", 20), ("reduce_sum", None)],
        [("map_clamp_k", 50), ("reduce_sum", None)],
        [("map_double", None), ("reduce_max", None)],
        [("map_double", None), ("reduce_min", None)],
        [("map_double", None), ("reduce_count", None)],
        [("map_triple", None), ("reduce_max", None)],
        [("map_triple", None), ("reduce_min", None)],
        [("map_add_k", 5), ("reduce_max", None)],
        [("map_add_k", 10), ("reduce_min", None)],
        [("map_sub_k", 3), ("reduce_max", None)],
        [("map_abs", None), ("reduce_max", None)],
        [("map_abs", None), ("reduce_min", None)],
        [("map_negate", None), ("reduce_max", None)],
        [("map_clamp_k", 20), ("reduce_max", None)],

        # filter -> reduce
        [("filter_gt_k", 0), ("reduce_sum", None)],
        [("filter_gt_k", 5), ("reduce_sum", None)],
        [("filter_lt_k", 10), ("reduce_sum", None)],
        [("filter_lt_k", 20), ("reduce_sum", None)],
        [("filter_even", None), ("reduce_sum", None)],
        [("filter_odd", None), ("reduce_sum", None)],
        [("filter_gt_k", 0), ("reduce_max", None)],
        [("filter_gt_k", 5), ("reduce_max", None)],
        [("filter_lt_k", 10), ("reduce_max", None)],
        [("filter_lt_k", 20), ("reduce_min", None)],
        [("filter_even", None), ("reduce_max", None)],
        [("filter_even", None), ("reduce_min", None)],
        [("filter_odd", None), ("reduce_max", None)],
        [("filter_odd", None), ("reduce_count", None)],
    ]

    # 3-stage: selezionate per diversità (esteso)
    three_stage_combos = [
        [("map_double", None), ("filter_gt_k", 5), ("reduce_sum", None)],
        [("map_double", None), ("filter_gt_k", 0), ("reduce_count", None)],
        [("map_add_k", 10), ("filter_even", None), ("reduce_sum", None)],
        [("map_add_k", 5), ("filter_odd", None), ("reduce_sum", None)],
        [("filter_gt_k", 0), ("map_double", None), ("reduce_sum", None)],
        [("filter_gt_k", 5), ("map_triple", None), ("reduce_sum", None)],
        [("filter_odd", None), ("map_triple", None), ("reduce_sum", None)],
        [("filter_even", None), ("map_double", None), ("reduce_sum", None)],
        [("map_abs", None), ("filter_gt_k", 0), ("reduce_max", None)],
        [("map_negate", None), ("filter_lt_k", 10), ("reduce_sum", None)],
        [("map_add_k", 5), ("filter_lt_k", 20), ("reduce_count", None)],
        [("map_double", None), ("filter_even", None), ("reduce_count", None)],
        [("filter_gt_k", 5), ("map_abs", None), ("reduce_min", None)],
        [("filter_lt_k", 20), ("map_add_k", 10), ("reduce_sum", None)],
        [("map_sub_k", 7), ("filter_odd", None), ("reduce_sum", None)],
        [("filter_odd", None), ("map_add_k", 5), ("reduce_max", None)],
        [("map_clamp_k", 20), ("filter_gt_k", 0), ("reduce_sum", None)],
        [("filter_even", None), ("map_sub_k", 3), ("reduce_sum", None)],
    ]

    all_combos = two_stage_combos + three_stage_combos

    for idx, combo in enumerate(all_combos):
        # Genera sample casuale ma deterministico
        random.seed(idx)
        sample_count = random.randint(6, 10)
        sample_values = [random.randint(-20, 40) for _ in range(sample_count)] + [0] * (20 - sample_count)

        # Costruisci pipeline
        spec = build_pipeline(combo, sample_values, sample_count, idx)
        if spec is None:
            failed.append((idx, combo, "build failed"))
            continue

        # Valida con run_one_list o run_one a seconda del tipo
        is_reduce = any(
            STAGE_REGISTRY.get((s[0], s[1]), (None, None, None, "map", None))[3] == "reduce"
            for s in combo
        )

        try:
            if is_reduce:
                ok, msg = run_one(spec)
            else:
                ok, msg = run_one_list(spec)

            if ok:
                validated.append(spec)
                print(f"  [{len(validated):3d}] {spec['program_id']:20s} OK")
            else:
                failed.append((idx, combo, msg[:100]))
                print(f"  [FAIL] {spec['program_id']:20s} {msg[:50]}")
        except Exception as e:
            failed.append((idx, combo, str(e)[:100]))
            print(f"  [ERR ] {spec['program_id']:20s} {str(e)[:50]}")

    return validated


# ============================================================================
# EXPORT
# ============================================================================

COMPOUND: list[dict] = []


def generate_all_pipelines_expanded() -> list[dict]:
    """Versione precedente (manuale, mantenuta per compatibilità)."""
    # Ora usa generate_all_pipelines_systematic()
    return generate_all_pipelines_systematic()


def _validate_task(task: tuple) -> dict | None:
    """Worker per multiprocessing.Pool: costruisce + valida UNA pipeline.
    Deve stare a livello di modulo (fork eredita STAGE_REGISTRY dal genitore,
    nessuna serializzazione della registry necessaria)."""
    combo, sample_values, sample_count, vid = task
    spec = build_pipeline(combo, sample_values, sample_count, vid)
    if spec is None:
        return None
    is_reduce = any(
        STAGE_REGISTRY.get((s[0], s[1]), (None, None, None, "map", None))[3] == "reduce"
        for s in combo
    )
    try:
        ok, _msg = run_one(spec) if is_reduce else run_one_list(spec)
    except Exception:
        ok = False
    return spec if ok else None


def generate_all_pipelines_systematic() -> list[dict]:
    """
    Generatore SISTEMATICO: enumera tutte le coppie reduce-terminali e genera
    ~500-1000 pipeline con varianti di input deterministico.

    Strategia semplificata (FUNZIONANTE):
      1. Enumera tutte le coppie 2-stage map→reduce e filter→reduce
      2. Per ogni coppia, genera 5-8 varianti di input (seed deterministico)
      3. Aggiunge 3-stage selezionati con riduzione finale (10 template × 8 varianti)
      4. Valida tutto in serie (ogni cobc ~1-2s)

    Pipeline ARRAY-TERMINALI (map→filter, filter→filter) non incluse (richiedono
    infrastruttura RESULT OCCURS più complessa). Futura work: integrarle.

    Output: 500-800 spec valide REDUCE-ONLY, breakdown finale.
    """
    import time

    # Raccolti di stage
    # Derivate DIRETTAMENTE da STAGE_REGISTRY (fix 2026-07-02): prima erano
    # liste hardcoded mantenute a mano in parallelo alla registry, e avevano
    # DIVERGITO (es. filter_gt_k=10, filter_lt_k=5, map_add_k=15/20,
    # map_sub_k=5 erano enumerati qui ma MAI registrati → build_pipeline
    # tornava sempre None per quelle combo, sprecando ~25% dei task generati
    # senza dirlo — causa principale del basso tasso di successo osservato).
    # Derivare dalla registry rende la divergenza strutturalmente impossibile.
    map_stages = [k for k in STAGE_REGISTRY if STAGE_REGISTRY[k][3] == "map"]
    filter_stages = [k for k in STAGE_REGISTRY if STAGE_REGISTRY[k][3] == "filter"]

    reduce_stages = [
        ("reduce_sum", None),
        ("reduce_max", None),
        ("reduce_min", None),
        ("reduce_count", None),
    ]

    print("  Stage disponibili:")
    print(f"    - Map: {len(map_stages)}")
    print(f"    - Filter: {len(filter_stages)}")
    print(f"    - Reduce: {len(reduce_stages)}")
    print()

    # Enumerazione 2-stage REDUCE-TERMINALI
    all_tasks = []
    variant_id = 0

    # map → reduce (14 × 4 × 12 varianti = 672 tasks)
    print("  Enumerando 2-stage: map→reduce...")
    for m in map_stages:
        for r in reduce_stages:
            combo = [m, r]
            for var_seed in range(12):  # Aumentato da 5 a 12
                random.seed(hash((m, r, var_seed)) % 2**31)
                sample_count = random.randint(5, 10)
                # Range limitato per evitare overflow
                sample_values = [random.randint(-15, 20) for _ in range(sample_count)] + [0] * (20 - sample_count)
                all_tasks.append((combo, sample_values, sample_count, variant_id))
                variant_id += 1
    print(f"    → {len(all_tasks)} map→reduce tasks")

    # filter → reduce (8 × 4 × 12 varianti = 384 tasks)
    print("  Enumerando 2-stage: filter→reduce...")
    old_len = len(all_tasks)
    for f in filter_stages:
        for r in reduce_stages:
            combo = [f, r]
            for var_seed in range(12):  # Aumentato da 5 a 12
                random.seed(hash((f, r, var_seed)) % 2**31)
                sample_count = random.randint(5, 10)
                sample_values = [random.randint(-15, 20) for _ in range(sample_count)] + [0] * (20 - sample_count)
                all_tasks.append((combo, sample_values, sample_count, variant_id))
                variant_id += 1
    print(f"    → {len(all_tasks) - old_len} filter→reduce tasks")

    # 3-stage selezionati (reduce-terminali)
    print("  Aggiungendo 3-stage combos (reduce-terminali)...")
    three_stage_templates = [
        [("map_double", None), ("filter_gt_k", 5), ("reduce_sum", None)],
        [("map_add_k", 10), ("filter_even", None), ("reduce_sum", None)],
        [("filter_gt_k", 0), ("map_double", None), ("reduce_sum", None)],
        [("filter_odd", None), ("map_triple", None), ("reduce_sum", None)],
        [("map_abs", None), ("filter_gt_k", 0), ("reduce_max", None)],
        [("map_negate", None), ("filter_lt_k", 10), ("reduce_sum", None)],
        [("map_add_k", 5), ("filter_lt_k", 20), ("reduce_count", None)],
        [("filter_lt_k", 20), ("map_add_k", 10), ("reduce_sum", None)],
        [("map_sub_k", 7), ("filter_odd", None), ("reduce_sum", None)],
        [("filter_even", None), ("map_sub_k", 3), ("reduce_sum", None)],
    ]

    old_len = len(all_tasks)
    for template in three_stage_templates:
        for var_seed in range(15):  # Aumentato da 8 a 15
            random.seed(hash(tuple(template) + (var_seed,)) % 2**31)
            sample_count = random.randint(5, 10)
            sample_values = [random.randint(-15, 20) for _ in range(sample_count)] + [0] * (20 - sample_count)
            all_tasks.append((template, sample_values, sample_count, variant_id))
            variant_id += 1
    print(f"    → {len(all_tasks) - old_len} 3-stage tasks")

    # 2-stage ARRAY-TERMINALI (map→filter, filter→map, map→map, filter→filter):
    # NON finiscono in reduce → RESULT OCCURS (build_pipeline gestisce il branch,
    # vedi fix 2026-07-02). Prima assente: gap rispetto alla spec originale.
    print("  Enumerando 2-stage ARRAY-TERMINALI (map/filter, no reduce)...")
    array_terminal_templates = [
        [("map_double", None), ("filter_gt_k", 0)],
        [("filter_gt_k", 5), ("map_double", None)],
        [("map_add_k", 10), ("filter_even", None)],
        [("filter_odd", None), ("map_triple", None)],
        [("map_abs", None), ("filter_gt_k", 0)],
        [("map_negate", None), ("filter_lt_k", 10)],
        [("filter_lt_k", 20), ("map_add_k", 5)],
        [("map_square", None), ("filter_lt_k", 20)],
        [("filter_even", None), ("map_sub_k", 3)],
        [("map_clamp_k", 20), ("filter_gt_k", 0)],
        [("map_double", None), ("map_add_k", 5)],
        [("filter_gt_k", 0), ("filter_lt_k", 20)],
    ]
    old_len = len(all_tasks)
    for template in array_terminal_templates:
        for var_seed in range(12):
            random.seed(hash(tuple(template) + (var_seed,)) % 2**31)
            sample_count = random.randint(5, 10)
            sample_values = [random.randint(-15, 20) for _ in range(sample_count)] + [0] * (20 - sample_count)
            all_tasks.append((template, sample_values, sample_count, variant_id))
            variant_id += 1
    print(f"    → {len(all_tasks) - old_len} array-terminal tasks")

    # 4-stage REDUCE-TERMINALI: (map/filter) → (map/filter) → (map/filter) → reduce
    print("  Enumerando 4-stage combos (reduce-terminali)...")
    four_stage_templates = [
        # Map → Filter → Map → Reduce
        [("map_add_k", 5), ("filter_gt_k", 0), ("map_double", None), ("reduce_sum", None)],
        [("map_double", None), ("filter_even", None), ("map_add_k", 10), ("reduce_sum", None)],
        [("map_triple", None), ("filter_gt_k", 5), ("map_abs", None), ("reduce_max", None)],
        [("map_abs", None), ("filter_gt_k", 0), ("map_double", None), ("reduce_sum", None)],
        [("map_add_k", 10), ("filter_lt_k", 20), ("map_sub_k", 3), ("reduce_sum", None)],
        [("map_negate", None), ("filter_lt_k", 10), ("map_abs", None), ("reduce_max", None)],
        [("map_clamp_k", 20), ("filter_gt_k", 0), ("map_double", None), ("reduce_count", None)],
        [("map_sub_k", 7), ("filter_odd", None), ("map_triple", None), ("reduce_sum", None)],

        # Filter → Map → Filter → Reduce
        [("filter_gt_k", 0), ("map_double", None), ("filter_even", None), ("reduce_sum", None)],
        [("filter_gt_k", 5), ("map_abs", None), ("filter_gt_k", 0), ("reduce_max", None)],
        [("filter_even", None), ("map_triple", None), ("filter_odd", None), ("reduce_sum", None)],
        [("filter_odd", None), ("map_add_k", 5), ("filter_lt_k", 20), ("reduce_sum", None)],
        [("filter_lt_k", 20), ("map_negate", None), ("filter_gt_k", -10), ("reduce_sum", None)],
        [("filter_even", None), ("map_sub_k", 3), ("filter_gt_k", 0), ("reduce_max", None)],

        # Map → Map → Filter → Reduce
        [("map_double", None), ("map_add_k", 5), ("filter_gt_k", 0), ("reduce_sum", None)],
        [("map_abs", None), ("map_double", None), ("filter_even", None), ("reduce_sum", None)],
        [("map_triple", None), ("map_sub_k", 7), ("filter_lt_k", 50), ("reduce_max", None)],
        [("map_add_k", 10), ("map_clamp_k", 50), ("filter_gt_k", 5), ("reduce_count", None)],

        # Filter → Filter → Map → Reduce
        [("filter_gt_k", 0), ("filter_even", None), ("map_double", None), ("reduce_sum", None)],
        [("filter_odd", None), ("filter_lt_k", 20), ("map_triple", None), ("reduce_sum", None)],
        [("filter_lt_k", 20), ("filter_gt_k", 0), ("map_abs", None), ("reduce_max", None)],
        [("filter_even", None), ("filter_gt_k", 0), ("map_add_k", 5), ("reduce_sum", None)],
    ]

    old_len = len(all_tasks)
    for template in four_stage_templates:
        for var_seed in range(18):  # 18 varianti per 4-stage per profondità media
            random.seed(hash(tuple(template) + (var_seed,)) % 2**31)
            sample_count = random.randint(8, 12)  # Più elementi per codice più lungo
            sample_values = [random.randint(-15, 20) for _ in range(sample_count)] + [0] * (20 - sample_count)
            all_tasks.append((template, sample_values, sample_count, variant_id))
            variant_id += 1
    print(f"    → {len(all_tasks) - old_len} 4-stage tasks")

    # 5-stage REDUCE-TERMINALI: (map/filter) → (map/filter) → (map/filter) → (map/filter) → reduce
    print("  Enumerando 5-stage combos (reduce-terminali)...")
    five_stage_templates = [
        # Deep pipelines: 2 map/filter + 2 filter/map + 1 reduce
        [("map_add_k", 5), ("filter_gt_k", 0), ("map_double", None), ("filter_even", None), ("reduce_sum", None)],
        [("filter_gt_k", 0), ("map_double", None), ("filter_even", None), ("map_add_k", 10), ("reduce_sum", None)],
        [("map_abs", None), ("filter_gt_k", 0), ("map_double", None), ("filter_lt_k", 100), ("reduce_max", None)],
        [("filter_even", None), ("map_triple", None), ("filter_odd", None), ("map_abs", None), ("reduce_sum", None)],
        [("map_double", None), ("filter_lt_k", 100), ("map_add_k", 10), ("filter_gt_k", 0), ("reduce_sum", None)],
        [("map_negate", None), ("filter_lt_k", 10), ("map_abs", None), ("filter_gt_k", -50), ("reduce_max", None)],
        [("filter_odd", None), ("map_add_k", 5), ("filter_even", None), ("map_double", None), ("reduce_sum", None)],
        [("map_sub_k", 3), ("filter_gt_k", 0), ("map_add_k", 5), ("filter_odd", None), ("reduce_count", None)],
        [("filter_lt_k", 20), ("map_negate", None), ("filter_gt_k", -10), ("map_abs", None), ("reduce_max", None)],
        [("map_clamp_k", 20), ("filter_gt_k", 0), ("map_double", None), ("filter_even", None), ("reduce_sum", None)],
        [("map_triple", None), ("filter_even", None), ("map_sub_k", 7), ("filter_lt_k", 100), ("reduce_sum", None)],
        [("filter_even", None), ("map_sub_k", 3), ("filter_gt_k", 0), ("map_add_k", 5), ("reduce_max", None)],
        [("map_abs", None), ("filter_even", None), ("map_double", None), ("filter_lt_k", 50), ("reduce_sum", None)],
        [("filter_gt_k", 5), ("map_abs", None), ("filter_gt_k", 0), ("map_add_k", 5), ("reduce_sum", None)],
        [("map_double", None), ("filter_gt_k", 0), ("map_add_k", 5), ("filter_even", None), ("reduce_count", None)],
        [("map_add_k", 10), ("filter_lt_k", 50), ("map_double", None), ("filter_odd", None), ("reduce_sum", None)],
        [("filter_odd", None), ("map_add_k", 5), ("filter_lt_k", 20), ("map_abs", None), ("reduce_max", None)],
        [("map_negate", None), ("filter_even", None), ("map_abs", None), ("filter_gt_k", 0), ("reduce_sum", None)],
        [("map_sub_k", 7), ("filter_gt_k", -5), ("map_add_k", 10), ("filter_even", None), ("reduce_sum", None)],
        [("filter_lt_k", 30), ("map_triple", None), ("filter_even", None), ("map_add_k", 3), ("reduce_max", None)],
        [("map_clamp_k", 50), ("filter_gt_k", 0), ("map_add_k", 5), ("filter_lt_k", 100), ("reduce_sum", None)],
        [("map_double", None), ("filter_even", None), ("map_add_k", 10), ("filter_lt_k", 50), ("reduce_count", None)],
    ]

    old_len = len(all_tasks)
    for template in five_stage_templates:
        for var_seed in range(20):  # 20 varianti per 5-stage (max profondità)
            random.seed(hash(tuple(template) + (var_seed,)) % 2**31)
            sample_count = random.randint(8, 12)  # Più elementi per codice più lungo
            sample_values = [random.randint(-15, 20) for _ in range(sample_count)] + [0] * (20 - sample_count)
            all_tasks.append((template, sample_values, sample_count, variant_id))
            variant_id += 1
    print(f"    → {len(all_tasks) - old_len} 5-stage tasks")

    # 6-stage REDUCE-TERMINALI: lunghissime pipeline per dataset diversity
    print("  Enumerando 6-stage combos (reduce-terminali, NUOVI)...")
    six_stage_templates = [
        # 6-stage: 5 map/filter + 1 reduce (lunghissime)
        [("map_add_k", 5), ("filter_gt_k", 0), ("map_double", None), ("filter_even", None), ("map_abs", None), ("reduce_sum", None)],
        [("filter_gt_k", 0), ("map_double", None), ("filter_even", None), ("map_add_k", 10), ("filter_lt_k", 50), ("reduce_sum", None)],
        [("map_abs", None), ("filter_gt_k", 0), ("map_double", None), ("filter_lt_k", 100), ("map_add_k", 5), ("reduce_max", None)],
        [("filter_even", None), ("map_triple", None), ("filter_odd", None), ("map_abs", None), ("filter_gt_k", 0), ("reduce_sum", None)],
        [("map_double", None), ("filter_lt_k", 100), ("map_add_k", 10), ("filter_gt_k", 0), ("map_sub_k", 3), ("reduce_sum", None)],
        [("map_negate", None), ("filter_lt_k", 10), ("map_abs", None), ("filter_gt_k", -50), ("map_double", None), ("reduce_max", None)],
        [("filter_odd", None), ("map_add_k", 5), ("filter_even", None), ("map_double", None), ("filter_lt_k", 50), ("reduce_sum", None)],
        [("map_sub_k", 3), ("filter_gt_k", 0), ("map_add_k", 5), ("filter_odd", None), ("map_triple", None), ("reduce_count", None)],
        [("filter_lt_k", 20), ("map_negate", None), ("filter_gt_k", -10), ("map_abs", None), ("filter_lt_k", 50), ("reduce_max", None)],
        [("map_clamp_k", 20), ("filter_gt_k", 0), ("map_double", None), ("filter_even", None), ("map_add_k", 5), ("reduce_sum", None)],
        [("map_triple", None), ("filter_even", None), ("map_sub_k", 7), ("filter_lt_k", 100), ("map_abs", None), ("reduce_sum", None)],
        [("filter_even", None), ("map_sub_k", 3), ("filter_gt_k", 0), ("map_add_k", 5), ("filter_lt_k", 50), ("reduce_max", None)],
        [("map_abs", None), ("filter_even", None), ("map_double", None), ("filter_lt_k", 50), ("map_add_k", 10), ("reduce_sum", None)],
        [("filter_gt_k", 5), ("map_abs", None), ("filter_gt_k", 0), ("map_add_k", 5), ("filter_even", None), ("reduce_sum", None)],
        [("map_double", None), ("filter_gt_k", 0), ("map_add_k", 5), ("filter_even", None), ("map_sub_k", 3), ("reduce_count", None)],
        [("map_add_k", 10), ("filter_lt_k", 50), ("map_double", None), ("filter_odd", None), ("map_abs", None), ("reduce_sum", None)],
        [("filter_odd", None), ("map_add_k", 5), ("filter_lt_k", 20), ("map_abs", None), ("map_double", None), ("reduce_max", None)],
        [("map_negate", None), ("filter_even", None), ("map_abs", None), ("filter_gt_k", 0), ("map_add_k", 5), ("reduce_sum", None)],
        [("map_sub_k", 7), ("filter_gt_k", -5), ("map_add_k", 10), ("filter_even", None), ("filter_lt_k", 100), ("reduce_sum", None)],
        [("filter_lt_k", 30), ("map_triple", None), ("filter_even", None), ("map_add_k", 3), ("filter_gt_k", 0), ("reduce_max", None)],
        [("map_clamp_k", 50), ("filter_gt_k", 0), ("map_add_k", 5), ("filter_lt_k", 100), ("map_double", None), ("reduce_sum", None)],
        [("map_double", None), ("filter_even", None), ("map_add_k", 10), ("filter_lt_k", 50), ("map_triple", None), ("reduce_count", None)],
        [("filter_gt_k", 0), ("map_abs", None), ("filter_even", None), ("map_add_k", 5), ("filter_lt_k", 50), ("reduce_sum", None)],
        [("map_add_k", 5), ("filter_even", None), ("map_double", None), ("filter_gt_k", 0), ("map_abs", None), ("reduce_max", None)],
        [("filter_odd", None), ("map_triple", None), ("filter_lt_k", 100), ("map_add_k", 10), ("filter_even", None), ("reduce_sum", None)],
        [("map_abs", None), ("filter_lt_k", 50), ("map_double", None), ("filter_even", None), ("map_add_k", 5), ("reduce_count", None)],
        [("map_sub_k", 3), ("filter_gt_k", 0), ("map_triple", None), ("filter_odd", None), ("map_abs", None), ("reduce_sum", None)],
        [("filter_even", None), ("map_add_k", 5), ("filter_gt_k", 0), ("map_double", None), ("filter_lt_k", 50), ("reduce_max", None)],
        [("map_clamp_k", 20), ("filter_gt_k", 5), ("map_double", None), ("filter_even", None), ("map_sub_k", 3), ("reduce_sum", None)],
        [("filter_lt_k", 20), ("map_abs", None), ("filter_gt_k", -10), ("map_double", None), ("filter_even", None), ("reduce_sum", None)],
    ]

    old_len = len(all_tasks)
    for template in six_stage_templates:
        for var_seed in range(22):  # 22 varianti per 6-stage (massima profondità)
            random.seed(hash(tuple(template) + (var_seed,)) % 2**31)
            sample_count = random.randint(10, 15)  # Campioni lunghi per loop estesi
            sample_values = [random.randint(-15, 20) for _ in range(sample_count)] + [0] * (20 - sample_count)
            all_tasks.append((template, sample_values, sample_count, variant_id))
            variant_id += 1
    print(f"    → {len(all_tasks) - old_len} 6-stage tasks")

    # Estensione 2026-07-03: varianti aggiuntive 6-stage per chiudere l'ultimo
    # deficit di caratteri verso il target 25% (pipeline più lunghe = massimo
    # char/esempio a parità di rischio, file già verificato/pulito).
    print("  Aumentando varianti 6-stage (chiusura deficit char)...")
    old_len = len(all_tasks)
    for template in six_stage_templates:
        for var_seed in range(22, 42):  # 20 varianti aggiuntive
            random.seed(hash(tuple(template) + (var_seed,)) % 2**31)
            sample_count = random.randint(10, 15)
            sample_values = [random.randint(-15, 20) for _ in range(sample_count)] + [0] * (20 - sample_count)
            all_tasks.append((template, sample_values, sample_count, variant_id))
            variant_id += 1
    print(f"    → {len(all_tasks) - old_len} 6-stage extra tasks")

    # Raddoppia varianti di 4-stage e 5-stage per più lunghezza
    print("  Aumentando varianti 4-stage (raddoppiate)...")
    old_len = len(all_tasks)
    for template in four_stage_templates:
        for var_seed in range(18, 36):  # Varianti aggiuntive 18-35
            random.seed(hash(tuple(template) + (var_seed,)) % 2**31)
            sample_count = random.randint(8, 14)
            sample_values = [random.randint(-15, 20) for _ in range(sample_count)] + [0] * (20 - sample_count)
            all_tasks.append((template, sample_values, sample_count, variant_id))
            variant_id += 1
    print(f"    → {len(all_tasks) - old_len} 4-stage extra tasks")

    print("  Aumentando varianti 5-stage (raddoppiate)...")
    old_len = len(all_tasks)
    for template in five_stage_templates:
        for var_seed in range(20, 40):  # Varianti aggiuntive 20-39
            random.seed(hash(tuple(template) + (var_seed,)) % 2**31)
            sample_count = random.randint(10, 15)
            sample_values = [random.randint(-15, 20) for _ in range(sample_count)] + [0] * (20 - sample_count)
            all_tasks.append((template, sample_values, sample_count, variant_id))
            variant_id += 1
    print(f"    → {len(all_tasks) - old_len} 5-stage extra tasks")

    print()
    print(f"  TOTALE TASK DA VALIDARE: {len(all_tasks)}")
    print()

    # Validazione PARALLELA con thread (NON multiprocessing.Pool): il lavoro
    # reale è spawnare `cobc`/eseguibile via subprocess e aspettare (I/O-bound),
    # subprocess.run() rilascia il GIL → i thread parallelizzano bene. Scartato
    # multiprocessing.Pool: con fork() su un processo che ha già importato
    # subprocess/tempfile/librerie con stato interno, il rischio di deadlock nei
    # worker (0% CPU per sempre, mai osservato in log) è concreto — successo
    # proprio qui (30+ min a 0% CPU su tutti i worker, nessun progresso).
    import concurrent.futures as cf
    workers = 8
    print(f"  Avviando validazione PARALLELA (ThreadPoolExecutor, {workers} thread)...")
    start_time = time.time()
    with cf.ThreadPoolExecutor(max_workers=workers) as ex:
        results = list(ex.map(_validate_task, all_tasks))
    elapsed = time.time() - start_time

    validated = []
    prog_id_set = set()
    for i, spec in enumerate(results):
        if spec is None:
            continue
        pid = spec["program_id"]
        if pid in prog_id_set:
            pid = f"{pid}_{i}"
            spec["program_id"] = pid
        prog_id_set.add(pid)
        validated.append(spec)

    failed = len(all_tasks) - len(validated)
    print()
    print("  Validazione completata")
    print(f"    Tempo: {elapsed:.1f}s ({workers} worker)")
    print(f"    Spec valide: {len(validated)}")
    print(f"    Spec fallite: {failed}")
    print(f"    Tasso successo: {100 * len(validated) / len(all_tasks):.1f}%")
    print()

    return validated


_CACHE_PATH = Path(__file__).resolve().parent / "gen_compound_cache.json"


def _init_compound() -> list[dict]:
    """Inizializza COMPOUND al caricamento del modulo, con cache su disco.

    BUG CORRETTO 2026-07-02: prima chiamava generate_all_pipelines_expanded()
    INCONDIZIONATAMENTE a ogni import (anche solo `from gen_compound import
    COMPOUND`), rifacendo ~1200 compilazioni cobc seriali (20-40 min) ogni
    volta — inclusi gli import di verifica e ogni run di build_dataset.py.
    Ora: carica da cache se presente; altrimenti genera (validazione ora
    parallela, ~8x più veloce) e salva la cache per i run successivi.
    """
    import json
    if _CACHE_PATH.exists():
        try:
            data = json.loads(_CACHE_PATH.read_text())
            print(f"gen_compound: {len(data)} pipeline caricate da cache ({_CACHE_PATH.name})")
            return data
        except Exception as e:
            print(f"gen_compound: cache illeggibile ({e}), rigenero")
    specs = generate_all_pipelines_expanded()
    try:
        _CACHE_PATH.write_text(json.dumps(specs))
        print(f"gen_compound: cache salvata ({len(specs)} pipeline) → {_CACHE_PATH.name}")
    except Exception as e:
        print(f"gen_compound: impossibile salvare cache (non critico): {e}")
    return specs


COMPOUND = _init_compound()

if __name__ == "__main__":
    print("=" * 70)
    print("Generatore Composizionale COBOLEval - Archetipi Array Interi")
    print("=" * 70)
    print()

    print()
    print("=" * 70)
    print(f"RISULTATI: {len(COMPOUND)} pipeline composizionali validate")
    print("=" * 70)

    reduce_count = sum(
        1 for spec in COMPOUND
        if "OCCURS" not in spec.get("result", {}).get("decl", "").upper()
    )
    array_count = len(COMPOUND) - reduce_count

    print(f"\nTipi RESULT:")
    print(f"  - Scalare (reduce): {reduce_count}")
    print(f"  - Array (OCCURS): {array_count}")
    print()

    # Esempi
    if COMPOUND:
        print("Esempi di PROGRAM-ID generati:")
        for i, spec in enumerate(COMPOUND[:3]):
            print(f"  {i+1}. {spec['program_id']}")
            doc_lines = spec.get("doc", [])
            if doc_lines and isinstance(doc_lines, list):
                print(f"     Descrizione: {doc_lines[0][:60]}")
        print()

    print("Ultima validazione: COMPLETATA")
    print(f"Output: COMPOUND list con {len(COMPOUND)} spec")
