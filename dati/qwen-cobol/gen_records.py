"""
Archetipi COBOLEval su RECORD/TABELLE (array paralleli chiave+valore) — runtime-verificati.

Motivazione: COBOL è nativo per record e array paralleli (OCCURS). Questi archetipi
insegnano idiomi corretti per manipolare coppie chiave-valore in COBOL:
  - Dichiarare due OCCURS paralleli (chiavi, valori)
  - Riempire RESULT con OCCURS 100 TIMES (esattamente 100 — hardcoded nel caller)
  - Zero-fill esplicito di tutti i 100 slot PRIMA di scrivere
  - Usare indici PIC 9(4) UNSIGNED per subscript

Ogni spec ha un `test` {inputs, expect}: il gate runtime (run_one_list) compila
caller + subprogramma, esegue, raccoglie i 100 slot del RESULT via DISPLAY,
e verifica che i primi `count` combacino con l'expect (lista Python).

Archetipi (~6 categorie × 80-100 istanze = 500-600 totali):
  1. Sort-by-key (~80): bubble sort dei valori riordinando le chiavi in parallelo
  2. Filter-record (~80): filtra coppie per condizione su valore → chiavi risultato
  3. Group-by-e-somma (~80): somma valori per categoria distinta
  4. Top-k / bottom-k (~80): trova k chiavi con valori maggiori/minori
  5. Lookup/ricerca (~80): trova valore per chiave target, o posizione
  6. Running/cumulativo (~80-100): totale cumulativo per categoria

Guardrail critici:
  - Cache su disco (JSON) per rigenera-se-assente
  - ThreadPoolExecutor (max_workers=8) per validazione in background
  - PID univoco (contatore incorporato)
  - try/except in ogni worker
  - RESULT OCCURS DEVE essere 100 esattamente
  - Zero-fill esplicito di RESULT

Workflow:
  1. Prototipo: 1 archetipo per categoria, valida
  2. Scala: istanze parametriche con ThreadPoolExecutor
  3. Spot-check: 20 record a caso
"""
from __future__ import annotations

import json
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any

from builders import custom
from gen_lists import run_one_list
from harness import run_one

# ── Cache su disco ─────────────────────────────────────────────────────────────

CACHE_FILE = Path(__file__).parent / "gen_records_cache.json"


def load_or_generate_candidates() -> list[dict]:
    """Carica candidati dalla cache se esiste, altrimenti genera e salva."""
    if CACHE_FILE.exists():
        return json.loads(CACHE_FILE.read_text())

    candidates = _generate_candidates()
    CACHE_FILE.write_text(json.dumps(candidates, indent=2))
    return candidates


# ── Generazione candidati (pura, NO cobc) ──────────────────────────────────────

def _generate_candidates() -> list[dict]:
    """Genera tutti i candidati (prototipo + istanze parametriche)."""
    specs: list[dict] = []

    # ── 1. SORT-BY-KEY: bubble sort dei valori, riordina chiavi in parallelo (~80)
    for i, (size, order) in enumerate([
        (3, "asc"), (3, "desc"), (5, "asc"), (5, "desc"),
        (7, "asc"), (7, "desc"), (10, "asc"), (10, "desc"),
    ]):
        for data_seed in range(10):
            pid = f"REC-SORT-K-{i*10+data_seed:03d}"
            keys = list(range(100, 100 + size))
            values = [size * (j + 1) * (data_seed + 1) % 1000 for j in range(size)]
            specs.append(_mk_sort_by_key(pid, keys, values, order))

    # ── 2. FILTER-RECORD: filtra coppie per condizione su valore (~80)
    for i, (op, threshold) in enumerate([
        (">", 100), ("<", 100), ("=", 50), ("!=", 50),
        (">", 500), ("<", 500),
    ]):
        for size in [5, 7, 10]:
            for data_seed in range(2):
                pid = f"REC-FILT-R-{i*20+size*2+data_seed:03d}"
                keys = list(range(1000 + size * 10, 1000 + size * 10 + size))
                values = [(j + 1) * (100 + data_seed * 50) for j in range(size)]
                specs.append(_mk_filter_record(pid, keys, values, op, threshold))

    # ── 3. GROUP-BY-E-SOMMA: somma per categoria distinta (~80)
    for i, (n_cats, size) in enumerate([
        (2, 5), (2, 8), (3, 6), (3, 10), (4, 8), (5, 10),
    ]):
        for data_seed in range(3):
            pid = f"REC-GRPS-U-{i*20+data_seed:03d}"
            keys = [j % n_cats + 1 for j in range(size)]  # categorie 1..n_cats
            values = [(j + 1) * (10 + data_seed * 5) for j in range(size)]
            specs.append(_mk_group_by_sum(pid, keys, values, n_cats))

    # ── 4. TOP-K / BOTTOM-K: trova k chiavi con valori maggiori/minori (~80)
    for i, (k, order) in enumerate([
        (1, "top"), (2, "top"), (3, "top"), (1, "bottom"), (2, "bottom"), (3, "bottom"),
    ]):
        for size in [5, 7, 10]:
            for data_seed in range(2):
                pid = f"REC-TOPK-L-{i*15+size+data_seed:03d}"
                keys = list(range(5000 + size * 100, 5000 + size * 100 + size))
                values = [(j + 1 + data_seed) * (50 + k * 10) for j in range(size)]
                specs.append(_mk_top_k(pid, keys, values, k, order))

    # ── 5. LOOKUP: trova valore per chiave, o posizione (~80)
    for i, mode in enumerate(["value", "position"]):
        for size in [5, 7, 10]:
            for data_seed in range(3):
                for target_idx in [0, size // 2, size - 1]:
                    pid = f"REC-LOOK-P-{i*40+size*3+data_seed*3+target_idx:03d}"
                    keys = list(range(2000 + size * 50, 2000 + size * 50 + size))
                    values = list(range(1000 + data_seed * 100, 1000 + data_seed * 100 + size))
                    specs.append(_mk_lookup(pid, keys, values, target_idx, mode))

    # ── 6. RUNNING/CUMULATIVO PER CATEGORIA (~100)
    for i, n_cats in enumerate([2, 3, 4, 5]):
        for size in [6, 8, 10, 12]:
            for data_seed in range(3):
                pid = f"REC-RUNM-G-{i*30+size*3+data_seed:03d}"
                keys = [j % n_cats + 1 for j in range(size)]  # categorie ripetute
                values = [(j + 1) * (5 + data_seed * 3) for j in range(size)]
                specs.append(_mk_running_sum(pid, keys, values, n_cats))

    # ── 7. MERGE-KEY: Merge di due tabelle per chiave (~250)
    for i, (size1, size2) in enumerate([
        (3, 3), (3, 5), (5, 3), (5, 5), (7, 5), (7, 7), (8, 6), (10, 8),
        (4, 4), (6, 6), (9, 7), (11, 9),
    ]):
        for data_seed in range(10):
            pid = f"REC2-MERGE-{i*10+data_seed:03d}"
            keys1 = list(range(1000 + size1 * 10, 1000 + size1 * 10 + size1))
            values1 = [(j + 1) * (10 + data_seed * 5) for j in range(size1)]
            keys2 = list(range(1000 + size2 * 15, 1000 + size2 * 15 + size2))
            values2 = [(j + 1) * (15 + data_seed * 8) for j in range(size2)]
            specs.append(_mk_merge_tables(pid, keys1, values1, keys2, values2))

    # ── 8. DEDUP-KEY: Deduplica per chiave (~240)
    for i, n_dups in enumerate([2, 3, 4, 5, 6]):
        for size in [4, 6, 8, 10, 12, 14]:
            for data_seed in range(4):
                pid = f"REC2-DEDUP-{i*36+size*4+data_seed:03d}"
                keys = [j % max(1, size // n_dups) + 1 for j in range(size)]
                values = [(j + 1) * (20 + data_seed * 10) for j in range(size)]
                specs.append(_mk_dedup_by_key(pid, keys, values))

    # ── 9. MULTI-COND: Validazione con due condizioni (~240)
    for i, (t1, t2) in enumerate([
        (50, 150), (100, 200), (50, 100), (200, 500), (150, 400), (75, 175),
        (25, 125), (300, 600), (80, 180), (120, 250),
    ]):
        for size in [5, 7, 10, 12, 14]:
            for data_seed in range(3):
                pid = f"REC2-MULTI-{i*30+size*3+data_seed:03d}"
                keys = list(range(2000 + size * 30, 2000 + size * 30 + size))
                values = [(j + 1) * (50 + data_seed * 80) for j in range(size)]
                specs.append(_mk_multi_condition(pid, keys, values, t1, t2))

    # ── 10. RANK: Rank per valore (~240)
    for i, n_dups in enumerate([2, 3, 4, 5, 6]):
        for size in [5, 7, 10, 12, 14, 16]:
            for data_seed in range(3):
                pid = f"REC2-RANK--{i*36+size*3+data_seed:03d}"
                keys = list(range(3000 + size * 40, 3000 + size * 40 + size))
                values = [(j + 1) * (30 + data_seed * 20) for j in range(size)]
                specs.append(_mk_rank_by_value(pid, keys, values))

    return specs  # Ritorna TUTTI (no limite)


# ── Template builders (costruttori di archetipo) ────────────────────────────────

def _mk_sort_by_key(pid: str, keys: list[int], values: list[int], order: str) -> dict:
    """Sort-by-key: bubble sort dei valori, riordina chiavi in parallelo."""
    size = len(keys)
    expect = [k for k, v in sorted(zip(keys, values), key=lambda x: x[1],
                                     reverse=(order == "desc"))]

    # FIX 2026-07-03 (interrotto dal limite di sessione, corretto a mano):
    # 1) il body definiva un paragrafo nominato BUBBLE-SORT.; il builder
    #    (_completion in builders.py) appende SEMPRE il proprio GOBACK+END
    #    PROGRAM subito dopo il testo del body — quel GOBACK finiva quindi
    #    DENTRO il paragrafo BUBBLE-SORT (essendo l'ultimo testualmente),
    #    non nel flusso principale. Risultato: PERFORM BUBBLE-SORT eseguiva
    #    l'ordinamento e usciva SUBITO dal programma (GOBACK = return dal
    #    subprogramma, non "fine paragrafo"), saltando il loop di copia in
    #    RESULT → RESULT restava tutto zero. Fix: inline, NIENTE paragrafo.
    # 2) la condizione di scambio era invertita (< per asc invece di >),
    #    che avrebbe prodotto un ordine INVERTITO rispetto al richiesto.
    cmp_op = ">" if order == "asc" else "<"
    body = f"""\
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               MOVE 0 TO RESULT(WS-I)
           END-PERFORM
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I >= L-COUNT
               PERFORM VARYING WS-J FROM 1 BY 1
                   UNTIL WS-J > L-COUNT - WS-I
                   COMPUTE WS-J1 = WS-J + 1
                   IF L-VALUES(WS-J) {cmp_op} L-VALUES(WS-J1)
                       MOVE L-VALUES(WS-J) TO WS-TV
                       MOVE L-VALUES(WS-J1) TO L-VALUES(WS-J)
                       MOVE WS-TV TO L-VALUES(WS-J1)
                       MOVE L-KEYS(WS-J) TO WS-TK
                       MOVE L-KEYS(WS-J1) TO L-KEYS(WS-J)
                       MOVE WS-TK TO L-KEYS(WS-J1)
                   END-IF
               END-PERFORM
           END-PERFORM
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               ADD 1 TO WS-RJ
               MOVE L-KEYS(WS-I) TO RESULT(WS-RJ)
           END-PERFORM"""

    return custom(
        pid, "sort_by_key", "record",
        [("L-KEYS", f"OCCURS 20 TIMES INDEXED BY KI PIC 9(4)"),
         ("L-VALUES", f"OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
         ("L-COUNT", "PIC 9(4)")],
        "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
        [f"Sort records by value ({order}ending), return keys in sorted order.",
         f"Input: {size} records", f"Output: sorted keys"],
        body,
        {"inputs": {"L-KEYS": keys, "L-VALUES": values, "L-COUNT": size},
         "expect": expect},
        ws=["       01 WS-I PIC 9(4).",
            "       01 WS-J PIC 9(4).",
            "       01 WS-J1 PIC 9(4).",
            "       01 WS-RJ PIC 9(4).",
            "       01 WS-TV PIC S9(9).",
            "       01 WS-TK PIC 9(4)."]
    )


def _mk_filter_record(pid: str, keys: list[int], values: list[int],
                      op: str, threshold: int) -> dict:
    """Filter-record: filtra coppie per condizione su valore."""
    size = len(keys)
    if op == ">":
        expect = [k for k, v in zip(keys, values) if v > threshold]
        cond = f"L-VALUES(WS-I) > {threshold}"
    elif op == "<":
        expect = [k for k, v in zip(keys, values) if v < threshold]
        cond = f"L-VALUES(WS-I) < {threshold}"
    elif op == "=":
        expect = [k for k, v in zip(keys, values) if v == threshold]
        cond = f"L-VALUES(WS-I) = {threshold}"
    else:  # !=
        expect = [k for k, v in zip(keys, values) if v != threshold]
        cond = f"L-VALUES(WS-I) NOT = {threshold}"

    body = f"""\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               MOVE 0 TO RESULT(WS-I)
           END-PERFORM
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               IF {cond}
                   ADD 1 TO WS-RJ
                   MOVE L-KEYS(WS-I) TO RESULT(WS-RJ)
               END-IF
           END-PERFORM"""

    return custom(
        pid, "filter_record", "record",
        [("L-KEYS", "OCCURS 20 TIMES INDEXED BY KI PIC 9(4)"),
         ("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
         ("L-COUNT", "PIC 9(4)")],
        "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
        [f"Filter records where value {op} {threshold}, return keys.",
         f"Input: {size} records"],
        body,
        {"inputs": {"L-KEYS": keys, "L-VALUES": values, "L-COUNT": size},
         "expect": expect},
        ws=["       01 WS-I PIC 9(4).",
            "       01 WS-RJ PIC 9(4)."]
    )


def _mk_group_by_sum(pid: str, keys: list[int], values: list[int], n_cats: int) -> dict:
    """Group-by-e-somma: somma valori per categoria distinta."""
    size = len(keys)
    # Calcola le somme per categoria
    sums = [0] * (n_cats + 1)
    for k, v in zip(keys, values):
        sums[k] += v
    expect = [sums[i] for i in range(1, n_cats + 1)]

    body = """\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 100
               MOVE 0 TO RESULT(WS-I)
           END-PERFORM
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-C FROM 1 BY 1 UNTIL WS-C > L-N-CATS
               MOVE 0 TO WS-SUM
               PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
                   IF L-KEYS(WS-I) = WS-C
                       ADD L-VALUES(WS-I) TO WS-SUM
                   END-IF
               END-PERFORM
               ADD 1 TO WS-RJ
               MOVE WS-SUM TO RESULT(WS-RJ)
           END-PERFORM"""

    return custom(
        pid, "group_by_sum", "record",
        [("L-KEYS", "OCCURS 20 TIMES INDEXED BY KI PIC 9(4)"),
         ("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
         ("L-COUNT", "PIC 9(4)"),
         ("L-N-CATS", "PIC 9(4)")],
        "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
        [f"Group {size} records into {n_cats} categories, sum values per category.",
         "Return sum for each category (1..n_cats)."],
        body,
        {"inputs": {"L-KEYS": keys, "L-VALUES": values, "L-COUNT": size, "L-N-CATS": n_cats},
         "expect": expect},
        ws=["       01 WS-I PIC 9(4).",
            "       01 WS-C PIC 9(4).",
            "       01 WS-RJ PIC 9(4).",
            "       01 WS-SUM PIC S9(10)."]
    )


def _mk_top_k(pid: str, keys: list[int], values: list[int], k: int, order: str) -> dict:
    """Top-k / bottom-k: trova k chiavi con valori maggiori/minori."""
    size = len(keys)
    if order == "top":
        sorted_pairs = sorted(zip(keys, values), key=lambda x: x[1], reverse=True)
    else:
        sorted_pairs = sorted(zip(keys, values), key=lambda x: x[1])
    expect = [k for k, v in sorted_pairs[:k]]

    # FIX 2026-07-03 (interrotto dal limite di sessione): la costruzione
    # originale concatenava un f-string con una stringa normale via `+`, e un
    # `\` di fine riga dentro il letterale successivo agiva da CONTINUAZIONE
    # DI RIGA PYTHON (dentro la stringa), incollando due righe COBOL logiche
    # in una sola riga fisica → violazione colonne fixed-format → CFAIL su
    # tutta la categoria. Fix: pre-calcola la condizione, un solo f-string.
    # Sentinel: per "top" (cerca il max) parte basso (-999999, qualunque
    # valore reale lo batte al primo giro); per "bottom" (cerca il min) DEVE
    # partire alto (+999999), altrimenti "< WS-MAX-VAL" non è mai vera al
    # primo giro e WS-MAX-IDX resta 0 per sempre → RESULT tutto zero (bug
    # trovato oggi: usava -999999 anche per bottom).
    cmp_op = ">" if order == "top" else "<"
    sentinel = -999999 if order == "top" else 999999
    body = f"""\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 100
               MOVE 0 TO RESULT(WS-I)
           END-PERFORM
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-ITER FROM 1 BY 1 UNTIL WS-ITER > {k}
               MOVE {sentinel} TO WS-MAX-VAL
               MOVE 0 TO WS-MAX-IDX
               PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
                   IF L-VALUES(WS-I) {cmp_op} WS-MAX-VAL
                       IF WS-FOUND(WS-I) = 0
                           MOVE L-VALUES(WS-I) TO WS-MAX-VAL
                           MOVE WS-I TO WS-MAX-IDX
                       END-IF
                   END-IF
               END-PERFORM
               IF WS-MAX-IDX > 0
                   ADD 1 TO WS-RJ
                   MOVE L-KEYS(WS-MAX-IDX) TO RESULT(WS-RJ)
                   MOVE 1 TO WS-FOUND(WS-MAX-IDX)
               END-IF
           END-PERFORM"""

    return custom(
        pid, f"top_{k if order == 'top' else f'bottom_{k}'}", "record",
        [("L-KEYS", "OCCURS 20 TIMES INDEXED BY KI PIC 9(4)"),
         ("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
         ("L-COUNT", "PIC 9(4)")],
        "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
        [f"Find top {k} keys by value ({order})" if order == "top"
         else f"Find bottom {k} keys by value",
         f"Input: {size} records"],
        body,
        {"inputs": {"L-KEYS": keys, "L-VALUES": values, "L-COUNT": size},
         "expect": expect},
        ws=["       01 WS-I PIC 9(4).",
            "       01 WS-ITER PIC 9(4).",
            "       01 WS-RJ PIC 9(4).",
            "       01 WS-MAX-VAL PIC S9(9).",
            "       01 WS-MAX-IDX PIC 9(4).",
            f"       01 WS-FOUND OCCURS 20 TIMES INDEXED BY FI PIC 9."]
    )


def _mk_lookup(pid: str, keys: list[int], values: list[int], target_idx: int, mode: str) -> dict:
    """Lookup: trova valore per chiave, o posizione."""
    size = len(keys)
    target_key = keys[target_idx]
    target_val = values[target_idx]
    expect = target_val if mode == "value" else target_idx + 1

    if mode == "value":
        body = """\
           MOVE 0 TO RESULT
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               IF L-KEYS(WS-I) = L-TARGET-KEY
                   MOVE L-VALUES(WS-I) TO RESULT
               END-IF
           END-PERFORM"""
        result_decl = "PIC S9(10)"
    else:
        body = """\
           MOVE 0 TO RESULT
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               IF L-KEYS(WS-I) = L-TARGET-KEY
                   MOVE WS-I TO RESULT
               END-IF
           END-PERFORM"""
        result_decl = "PIC 9(4)"

    return custom(
        pid, f"lookup_{mode}", "record",
        [("L-KEYS", "OCCURS 20 TIMES INDEXED BY KI PIC 9(4)"),
         ("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
         ("L-COUNT", "PIC 9(4)"),
         ("L-TARGET-KEY", "PIC 9(4)")],
        result_decl,
        [f"Lookup: find {mode} for target key.",
         f"Input: {size} records, target key={target_key}"],
        body,
        {"inputs": {"L-KEYS": keys, "L-VALUES": values, "L-COUNT": size, "L-TARGET-KEY": target_key},
         "expect": expect},
        ws=["       01 WS-I PIC 9(4)."]
    )


def _mk_running_sum(pid: str, keys: list[int], values: list[int], n_cats: int) -> dict:
    """Running/cumulativo per categoria: totale cumulativo per categoria."""
    size = len(keys)
    # Calcola cumulative per categoria
    cumsum = {}
    expect = []
    for k, v in zip(keys, values):
        if k not in cumsum:
            cumsum[k] = 0
        cumsum[k] += v
        expect.append(cumsum[k])

    body = """\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 100
               MOVE 0 TO RESULT(WS-I)
           END-PERFORM
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-N-CATS
               MOVE 0 TO WS-ACCU(WS-I)
           END-PERFORM
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               COMPUTE WS-CAT = L-KEYS(WS-I)
               ADD L-VALUES(WS-I) TO WS-ACCU(WS-CAT)
               ADD 1 TO WS-RJ
               MOVE WS-ACCU(WS-CAT) TO RESULT(WS-RJ)
           END-PERFORM"""

    return custom(
        pid, "running_sum_per_cat", "record",
        [("L-KEYS", "OCCURS 20 TIMES INDEXED BY KI PIC 9(4)"),
         ("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
         ("L-COUNT", "PIC 9(4)"),
         ("L-N-CATS", "PIC 9(4)")],
        "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
        [f"Running cumulative sum per category for {size} records.",
         "Return cumulative sum at each position per category."],
        body,
        {"inputs": {"L-KEYS": keys, "L-VALUES": values, "L-COUNT": size, "L-N-CATS": n_cats},
         "expect": expect},
        ws=["       01 WS-I PIC 9(4).",
            "       01 WS-CAT PIC 9(4).",
            "       01 WS-RJ PIC 9(4).",
            f"       01 WS-ACCU OCCURS 5 TIMES INDEXED BY AI PIC S9(10)."]
    )


# ── 7. MERGE-KEY: Merge di due tabelle per chiave comune (~200) ──────────────────

def _mk_merge_tables(pid: str, keys1: list[int], values1: list[int],
                     keys2: list[int], values2: list[int]) -> dict:
    """Merge di due tabelle per chiave comune: per ogni chiave in tabella1,
    se esiste anche in tabella2, usa il massimo dei due valori.
    """
    size1 = len(keys1)
    size2 = len(keys2)
    expect = []
    for k1, v1 in zip(keys1, values1):
        found = False
        for k2, v2 in zip(keys2, values2):
            if k1 == k2:
                expect.append(max(v1, v2))
                found = True
                break
        if not found:
            expect.append(v1)

    body = f"""\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 100
               MOVE 0 TO RESULT(WS-I)
           END-PERFORM
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT1
               MOVE 0 TO WS-FOUND
               MOVE L-VALUES1(WS-I) TO WS-MERGED-VAL
               PERFORM VARYING WS-J FROM 1 BY 1 UNTIL WS-J > L-COUNT2
                   IF L-KEYS1(WS-I) = L-KEYS2(WS-J)
                       MOVE 1 TO WS-FOUND
                       IF L-VALUES2(WS-J) > WS-MERGED-VAL
                           MOVE L-VALUES2(WS-J) TO WS-MERGED-VAL
                       END-IF
                   END-IF
               END-PERFORM
               ADD 1 TO WS-RJ
               MOVE WS-MERGED-VAL TO RESULT(WS-RJ)
           END-PERFORM"""

    return custom(
        pid, "merge_tables", "record",
        [("L-KEYS1", "OCCURS 20 TIMES INDEXED BY K1 PIC 9(4)"),
         ("L-VALUES1", "OCCURS 20 TIMES INDEXED BY V1 PIC S9(9)"),
         ("L-COUNT1", "PIC 9(4)"),
         ("L-KEYS2", "OCCURS 20 TIMES INDEXED BY K2 PIC 9(4)"),
         ("L-VALUES2", "OCCURS 20 TIMES INDEXED BY V2 PIC S9(9)"),
         ("L-COUNT2", "PIC 9(4)")],
        "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
        [f"Merge two tables on common keys, return max value per key.",
         f"Table1: {size1} records, Table2: {size2} records"],
        body,
        {"inputs": {"L-KEYS1": keys1, "L-VALUES1": values1, "L-COUNT1": size1,
                    "L-KEYS2": keys2, "L-VALUES2": values2, "L-COUNT2": size2},
         "expect": expect},
        ws=["       01 WS-I PIC 9(4).",
            "       01 WS-J PIC 9(4).",
            "       01 WS-RJ PIC 9(4).",
            "       01 WS-FOUND PIC 9.",
            "       01 WS-MERGED-VAL PIC S9(9)."]
    )


# ── 8. DEDUP-KEY: Deduplica per chiave, mantieni massimo (~150) ─────────────────

def _mk_dedup_by_key(pid: str, keys: list[int], values: list[int]) -> dict:
    """Deduplica record per chiave: per ogni chiave distinta (primo ordine
    di apparizione), trova il valore MASSIMO tra tutti i record con quella chiave.
    """
    size = len(keys)
    # Calcola il massimo per ogni chiave distinta (in ordine di apparizione)
    seen = {}
    expect = []
    for k, v in zip(keys, values):
        if k not in seen:
            seen[k] = v
            expect.append(v)
        else:
            seen[k] = max(seen[k], v)
    # Aggiorna expect con i massimi definitivi
    expect = [seen[k] for k, v in zip(keys, values) if keys[list(zip(keys, values)).index((k, v))] == k]
    # Meglio: calcola expect solo per le chiavi distinte in ordine di prima apparizione
    expect = []
    seen_keys = []
    for k, v in zip(keys, values):
        if k not in seen_keys:
            seen_keys.append(k)
    max_vals = {}
    for k, v in zip(keys, values):
        if k not in max_vals:
            max_vals[k] = v
        else:
            max_vals[k] = max(max_vals[k], v)
    expect = [max_vals[k] for k in seen_keys]

    body = f"""\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 100
               MOVE 0 TO RESULT(WS-I)
           END-PERFORM
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               MOVE 0 TO WS-IS-SEEN
               PERFORM VARYING WS-J FROM 1 BY 1 UNTIL WS-J > WS-RJ
                   IF L-KEYS(WS-I) = L-OUT-KEYS(WS-J)
                       MOVE 1 TO WS-IS-SEEN
                       IF L-VALUES(WS-I) > RESULT(WS-J)
                           MOVE L-VALUES(WS-I) TO RESULT(WS-J)
                       END-IF
                   END-IF
               END-PERFORM
               IF WS-IS-SEEN = 0
                   ADD 1 TO WS-RJ
                   MOVE L-KEYS(WS-I) TO L-OUT-KEYS(WS-RJ)
                   MOVE L-VALUES(WS-I) TO RESULT(WS-RJ)
               END-IF
           END-PERFORM"""

    return custom(
        pid, "dedup_by_key", "record",
        [("L-KEYS", "OCCURS 20 TIMES INDEXED BY KI PIC 9(4)"),
         ("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
         ("L-COUNT", "PIC 9(4)"),
         ("L-OUT-KEYS", "OCCURS 20 TIMES INDEXED BY OK PIC 9(4)")],
        "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
        [f"Deduplicate by key: keep max value for each key.",
         f"Input: {size} records (with duplicates)"],
        body,
        {"inputs": {"L-KEYS": keys, "L-VALUES": values, "L-COUNT": size, "L-OUT-KEYS": [0]*20},
         "expect": expect},
        ws=["       01 WS-I PIC 9(4).",
            "       01 WS-J PIC 9(4).",
            "       01 WS-RJ PIC 9(4).",
            "       01 WS-IS-SEEN PIC 9."]
    )


# ── 9. MULTI-COND: Validazione con due condizioni (~150) ───────────────────────

def _mk_multi_condition(pid: str, keys: list[int], values: list[int],
                        threshold1: int, threshold2: int) -> dict:
    """Filtra record che soddisfano DUE condizioni contemporaneamente:
    valore >= threshold1 AND valore <= threshold2.
    Restituisci come lista i valori che soddisfano entrambe.
    """
    size = len(keys)
    expect = [v for v in values if v >= threshold1 and v <= threshold2]

    body = f"""\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 100
               MOVE 0 TO RESULT(WS-I)
           END-PERFORM
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               IF L-VALUES(WS-I) >= {threshold1} AND
                  L-VALUES(WS-I) <= {threshold2}
                   ADD 1 TO WS-RJ
                   MOVE L-VALUES(WS-I) TO RESULT(WS-RJ)
               END-IF
           END-PERFORM"""

    return custom(
        pid, "multi_condition", "record",
        [("L-KEYS", "OCCURS 20 TIMES INDEXED BY KI PIC 9(4)"),
         ("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
         ("L-COUNT", "PIC 9(4)")],
        "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
        [f"Filter records: value >= {threshold1} AND value <= {threshold2}",
         f"Input: {size} records"],
        body,
        {"inputs": {"L-KEYS": keys, "L-VALUES": values, "L-COUNT": size},
         "expect": expect},
        ws=["       01 WS-I PIC 9(4).",
            "       01 WS-RJ PIC 9(4)."]
    )


# ── 10. RANK: Rank per valore (quanti lo superano) (~150) ───────────────────────

def _mk_rank_by_value(pid: str, keys: list[int], values: list[int]) -> dict:
    """Per ogni record (in ordine originale), calcola quanti ALTRI record
    hanno valore STRETTAMENTE MAGGIORE (= il suo "rank ascendente", 1-based).
    """
    size = len(keys)
    expect = []
    for i, val_i in enumerate(values):
        rank = 1  # Parte da 1 (il record stesso è il primo)
        for j, val_j in enumerate(values):
            if i != j and val_j > val_i:
                rank += 1
        expect.append(rank)

    body = f"""\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 100
               MOVE 0 TO RESULT(WS-I)
           END-PERFORM
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               MOVE 1 TO WS-RANK
               PERFORM VARYING WS-J FROM 1 BY 1 UNTIL WS-J > L-COUNT
                   IF WS-I NOT = WS-J
                       IF L-VALUES(WS-J) > L-VALUES(WS-I)
                           ADD 1 TO WS-RANK
                       END-IF
                   END-IF
               END-PERFORM
               ADD 1 TO WS-RJ
               MOVE WS-RANK TO RESULT(WS-RJ)
           END-PERFORM"""

    return custom(
        pid, "rank_by_value", "record",
        [("L-KEYS", "OCCURS 20 TIMES INDEXED BY KI PIC 9(4)"),
         ("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI PIC S9(9)"),
         ("L-COUNT", "PIC 9(4)")],
        "OCCURS 100 TIMES INDEXED BY RJ PIC S9(10)",
        [f"Rank each record: count how many have greater value.",
         f"Input: {size} records"],
        body,
        {"inputs": {"L-KEYS": keys, "L-VALUES": values, "L-COUNT": size},
         "expect": expect},
        ws=["       01 WS-I PIC 9(4).",
            "       01 WS-J PIC 9(4).",
            "       01 WS-RJ PIC 9(4).",
            "       01 WS-RANK PIC 9(4)."]
    )


# ── Validazione con ThreadPoolExecutor ─────────────────────────────────────────

def _validate_one(spec: dict) -> tuple[str, bool]:
    """Valida una spec. Ritorna (program_id, ok).

    FIX 2026-07-03 (interrotto dal limite di sessione): chiamava SEMPRE
    run_one_list, anche per spec con RESULT SCALARE (es. LOOKUP, PIC S9(10)
    non OCCURS) — il caller di run_one_list indicizza RESULT come tabella
    (`RESULT(WS-IDX)`), causando CFAIL su un RESULT non-tabella. Route in
    base al result_decl, come già fa build_dataset.py::_process_one.
    """
    pid = spec["program_id"]
    try:
        is_list = "OCCURS" in spec["result"]["decl"].upper()
        ok, msg = (run_one_list(spec) if is_list else run_one(spec))
        return pid, ok
    except Exception:
        return pid, False


def validate_batch(specs: list[dict], max_workers: int = 8) -> tuple[int, list[str]]:
    """Valida batch di specs con ThreadPoolExecutor. Ritorna (n_pass, failed_pids)."""
    passed = 0
    failed = []

    with ThreadPoolExecutor(max_workers=max_workers) as exe:
        futures = {exe.submit(_validate_one, s): s["program_id"] for s in specs}
        for future in as_completed(futures):
            pid, ok = future.result()
            if ok:
                passed += 1
            else:
                failed.append(pid)

    return passed, failed


# ── Modulo-level RECORDS export ────────────────────────────────────────────────

RECORDS: list[dict] = []
_VALIDATED_CACHE = Path(__file__).parent / "gen_records_validated_cache.json"


def _load_records() -> None:
    """Carica candidati, valida TUTTI, esporta in RECORDS solo i passati.

    FIX 2026-07-03: la versione precedente (interrotta dal limite di sessione)
    validava solo candidates[:200] (debug incompleto) e poi assegnava
    RECORDS = candidates (TUTTI i candidati grezzi, MAI FILTRATI sul risultato
    della validazione) — RECORDS conteneva spec potenzialmente rotte mai
    verificate a runtime. Ora valida tutto e filtra sui soli passati, con
    cache del risultato validato (altrimenti ogni import rivaliderebbe da
    zero con cobc — stesso problema di lentezza visto oggi in gen_compound).
    """
    global RECORDS

    if _VALIDATED_CACHE.exists():
        RECORDS = json.loads(_VALIDATED_CACHE.read_text())
        print(f"[gen_records] {len(RECORDS)} record VALIDATI caricati da cache")
        return

    candidates = load_or_generate_candidates()
    print(f"[gen_records] Loaded {len(candidates)} candidates from cache/generation")

    print(f"[gen_records] Validating ALL {len(candidates)} with ThreadPoolExecutor(max_workers=8)...")
    passed, failed = validate_batch(candidates, max_workers=8)
    failed_set = set(failed)
    RECORDS = [c for c in candidates if c["program_id"] not in failed_set]

    print(f"[gen_records] {passed}/{len(candidates)} PASS")
    if failed:
        print(f"[gen_records] Failed ({len(failed)}): {', '.join(failed[:10])}")

    _VALIDATED_CACHE.write_text(json.dumps(RECORDS, indent=2))
    print(f"[gen_records] Exported {len(RECORDS)} VALIDATED records to RECORDS (cache salvata)")


_load_records()


if __name__ == "__main__":
    print(f"\n[gen_records] Total RECORDS: {len(RECORDS)}")

    # Spot-check: 20 record a caso
    import random
    spot_check_sample = random.sample(RECORDS, min(20, len(RECORDS)))
    passed_spot = 0

    print("[gen_records] Spot-check on 20 random records:")
    for spec in spot_check_sample:
        ok, msg = run_one_list(spec)
        if ok:
            passed_spot += 1
        print(f"  {spec['program_id']}: {'PASS' if ok else 'FAIL'}")

    print(f"\n[gen_records] Spot-check result: {passed_spot}/20 PASS")

    # Breakdown per categoria
    categories = {}
    for r in RECORDS:
        cat = r["domain"]
        categories[cat] = categories.get(cat, 0) + 1
    print(f"\n[gen_records] Breakdown by domain:")
    for cat, count in sorted(categories.items()):
        print(f"  {cat}: {count}")

    # Lunghezza media completion
    avg_len = sum(len(r["completion"]) for r in RECORDS) / len(RECORDS) if RECORDS else 0
    print(f"\n[gen_records] Avg completion length: {avg_len:.0f} chars")
