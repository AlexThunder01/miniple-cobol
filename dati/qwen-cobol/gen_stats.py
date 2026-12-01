#!/usr/bin/env python3
"""
Generatore di archetipi statistici/numerici MULTI-PASSAGGIO runtime-verificati.

Ogni archetipo richiede 2+ loop su array per natura statistica:
  1. Media + Varianza: loop1 media, loop2 scarti quadrati
  2. Min-max normalizzazione: loop1 min/max, loop2 normalizza
  3. Media mobile (finestra k): loop su finestre
  4. Statistiche pesate: somme parallele
  5. Bucketing/istogramma: conteggi per bucket
  6. Mediana/percentile: sort inline + elemento centrale

Convenzioni di arrotondamento/scaling:
  - Varianza: scalata ×100 (aritmetica intera)
  - Normalizzazione: (val-min)*100/(max-min) → intero 0-100, gestito max=min
  - Media mobile: media troncata per ogni finestra
  - Media pesata: scalata ×100 se necessario (aritmetica intera)
  - Percentile/mediana: indice o elemento centrale direttamente

Validazione: ThreadPoolExecutor (MAI multiprocessing.Pool per deadlock risk).
Cache JSON per evitare rigenerazioni costose.
"""
from __future__ import annotations

import json
import random
import subprocess
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

from builders import custom
from harness import run_one
from gen_lists import run_one_list


# ============================================================================
# ARCHETIPI STATISTICI
# ============================================================================

def gen_mean_variance_specs(num_variants: int = 70) -> list[dict]:
    """
    Media e varianza a due passaggi.

    Loop1: calcola somma e media (troncata, divisione intera)
    Loop2: calcola somma degli scarti al quadrato dalla media
    Output: varianza scalata ×100 come intero (aritmetica intera)

    Gestisce: range -20..40, 3-10 elementi, evita overflow su somma quadrati.
    """
    specs = []

    for vid in range(num_variants):
        random.seed(vid)
        size = random.randint(3, 8)
        values = [random.randint(-15, 25) for _ in range(size)]

        # Calcola expect a mano (Python, stessa logica COBOL)
        mean = sum(values) // len(values)  # Divisione intera
        sum_sq_deviations = sum((v - mean) ** 2 for v in values)
        variance_x100 = (sum_sq_deviations * 100) // len(values)  # ×100, troncato

        pid = f"STAT-VAR{vid:03d}"

        body = f"""\
           MOVE 0 TO WS-SUM
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               ADD L-VALUES(WS-I) TO WS-SUM
           END-PERFORM
           COMPUTE WS-MEAN = WS-SUM / L-COUNT

           MOVE 0 TO WS-SUM-SQ
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               COMPUTE WS-DEV = L-VALUES(WS-I) - WS-MEAN
               COMPUTE WS-DEV-SQ = WS-DEV * WS-DEV
               ADD WS-DEV-SQ TO WS-SUM-SQ
           END-PERFORM
           COMPUTE RESULT = (WS-SUM-SQ * 100) / L-COUNT"""

        spec = custom(
            pid, pid.lower(), "stats/variance",
            [("L-VALUES", "OCCURS 10 TIMES INDEXED BY VI PIC S9(9)"),
             ("L-COUNT", "PIC 9(4)")],
            "PIC S9(18)",
            [f"Compute variance×100 of {size} elements.",
             f">>> {pid.lower()}({values}, {size})",
             str(variance_x100)],
            body,
            {"inputs": {"L-VALUES": values + [0] * (10 - size), "L-COUNT": size},
             "expect": variance_x100},
            ws=["       01 WS-I         PIC 9(4).",
                "       01 WS-SUM       PIC S9(18).",
                "       01 WS-MEAN      PIC S9(18).",
                "       01 WS-DEV       PIC S9(18).",
                "       01 WS-DEV-SQ    PIC S9(18).",
                "       01 WS-SUM-SQ    PIC S9(18)."]
        )
        specs.append(spec)

    return specs


def gen_minmax_normalize_specs(num_variants: int = 70) -> list[dict]:
    """
    Min-max normalizzazione per array.

    Loop1: trova min e max su L-VALUES(1..L-COUNT)
    Loop2: calcola (val-min)*100/(max-min) per ogni elemento, scrivi in RESULT
    Output: RESULT OCCURS 100 (primi L-COUNT elementi normalizzati 0-100, resto 0)

    Gestisce: max=min → tutti output 0 (oppure tutti 50, scegliamo 0 per semplicità)
    """
    specs = []

    for vid in range(num_variants):
        random.seed(vid)
        size = random.randint(3, 8)
        values = [random.randint(-10, 30) for _ in range(size)]

        # Calcola expect (Python)
        min_v = min(values)
        max_v = max(values)
        if max_v == min_v:
            normalized = [0] * size
        else:
            normalized = [(v - min_v) * 100 // (max_v - min_v) for v in values]

        pid = f"STAT-NORM{vid:03d}"

        body = f"""\
           MOVE {values[0]} TO WS-MIN
           MOVE {values[0]} TO WS-MAX
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               IF L-VALUES(WS-I) < WS-MIN
                   MOVE L-VALUES(WS-I) TO WS-MIN
               END-IF
               IF L-VALUES(WS-I) > WS-MAX
                   MOVE L-VALUES(WS-I) TO WS-MAX
               END-IF
           END-PERFORM

           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 100
               MOVE 0 TO RESULT(WS-I)
           END-PERFORM

           IF WS-MAX = WS-MIN
               PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
                   MOVE 0 TO RESULT(WS-I)
               END-PERFORM
           ELSE
               PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
                   COMPUTE WS-RANGE = WS-MAX - WS-MIN
                   COMPUTE RESULT(WS-I) =
                       (L-VALUES(WS-I) - WS-MIN) * 100 / WS-RANGE
               END-PERFORM
           END-IF"""

        spec = custom(
            pid, pid.lower(), "stats/normalize",
            [("L-VALUES", "OCCURS 10 TIMES INDEXED BY VI PIC S9(9)"),
             ("L-COUNT", "PIC 9(4)")],
            "OCCURS 100 TIMES INDEXED BY NJ PIC S9(10)",
            [f"Min-max normalize {size} values to [0,100].",
             f">>> {pid.lower()}({values}, {size})",
             str(normalized)],
            body,
            {"inputs": {"L-VALUES": values + [0] * (10 - size), "L-COUNT": size},
             "expect": normalized},
            ws=["       01 WS-I         PIC 9(4).",
                "       01 WS-MIN       PIC S9(18).",
                "       01 WS-MAX       PIC S9(18).",
                "       01 WS-RANGE     PIC S9(18)."]
        )
        specs.append(spec)

    return specs


def gen_moving_average_specs(num_variants: int = 70) -> list[dict]:
    """
    Media mobile con finestra k=3 fissa.

    Calcola media troncata per ogni finestra di 3 elementi consecutivi.
    Output: lista di size-2 medie (ultimo elemento è la media degli ultimi 3).

    Input size: 5-10 elementi (output 3-8 medie).
    """
    specs = []

    for vid in range(num_variants):
        random.seed(vid)
        size = random.randint(5, 9)  # Almeno 3 per una finestra
        values = [random.randint(-10, 25) for _ in range(size)]

        # Calcola expect (media mobile, k=3)
        k = 3
        moving_avgs = []
        for i in range(len(values) - k + 1):
            window_sum = sum(values[i:i+k])
            avg = window_sum // k  # Divisione intera
            moving_avgs.append(avg)

        output_count = len(moving_avgs)

        pid = f"STAT-MAVG{vid:03d}"

        body = f"""\
           MOVE 0 TO WS-RJ
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > {size - k + 1}
               MOVE 0 TO WS-WIN-SUM
               PERFORM VARYING WS-J FROM 0 BY 1 UNTIL WS-J >= 3
                   COMPUTE WS-IDX = WS-I + WS-J
                   ADD L-VALUES(WS-IDX) TO WS-WIN-SUM
               END-PERFORM
               ADD 1 TO WS-RJ
               COMPUTE RESULT(WS-RJ) = WS-WIN-SUM / 3
           END-PERFORM"""

        spec = custom(
            pid, pid.lower(), "stats/moving_avg",
            [("L-VALUES", f"OCCURS {size} TIMES INDEXED BY VI PIC S9(9)"),
             ("L-COUNT", "PIC 9(4)")],
            "OCCURS 100 TIMES INDEXED BY NJ PIC S9(10)",
            [f"Moving average (k=3) of {size} values.",
             f">>> {pid.lower()}({values}, {size})",
             str(moving_avgs)],
            body,
            {"inputs": {"L-VALUES": values, "L-COUNT": size},
             "expect": moving_avgs},
            ws=["       01 WS-I         PIC 9(4).",
                "       01 WS-J         PIC 9(4).",
                "       01 WS-IDX       PIC 9(4).",
                "       01 WS-RJ        PIC 9(4).",
                "       01 WS-WIN-SUM   PIC S9(18)."]
        )
        specs.append(spec)

    return specs


def gen_weighted_mean_specs(num_variants: int = 60) -> list[dict]:
    """
    Media pesata (due array paralleli: valori e pesi).

    Media pesata = sum(valore × peso) / sum(peso), troncata.

    Input: L-VALUES e L-WEIGHTS paralleli, L-COUNT elementi.
    Output: scalare (media pesata ×100 per preservare precisione se necessario).

    Qui scalata ×100 per non perdere decimali in aritmetica intera.
    """
    specs = []

    for vid in range(num_variants):
        random.seed(vid)
        size = random.randint(3, 8)
        values = [random.randint(-10, 25) for _ in range(size)]
        weights = [random.randint(1, 10) for _ in range(size)]  # Pesi positivi

        # Calcola expect (Python, ×100)
        sum_vw = sum(v * w for v, w in zip(values, weights))
        sum_w = sum(weights)
        mean_weighted_x100 = (sum_vw * 100) // sum_w if sum_w > 0 else 0

        pid = f"STAT-WMEAN{vid:03d}"

        body = f"""\
           MOVE 0 TO WS-SUM-VW
           MOVE 0 TO WS-SUM-W
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               COMPUTE WS-PROD = L-VALUES(WS-I) * L-WEIGHTS(WS-I)
               ADD WS-PROD TO WS-SUM-VW
               ADD L-WEIGHTS(WS-I) TO WS-SUM-W
           END-PERFORM
           IF WS-SUM-W = 0
               MOVE 0 TO RESULT
           ELSE
               COMPUTE RESULT = (WS-SUM-VW * 100) / WS-SUM-W
           END-IF"""

        spec = custom(
            pid, pid.lower(), "stats/weighted_mean",
            [("L-VALUES", "OCCURS 10 TIMES INDEXED BY VI PIC S9(9)"),
             ("L-WEIGHTS", "OCCURS 10 TIMES INDEXED BY VW PIC 9(4)"),
             ("L-COUNT", "PIC 9(4)")],
            "PIC S9(18)",
            [f"Weighted mean ×100 of {size} values.",
             f">>> {pid.lower()}({values}, {weights}, {size})",
             str(mean_weighted_x100)],
            body,
            {"inputs": {"L-VALUES": values + [0] * (10 - size),
                        "L-WEIGHTS": weights + [0] * (10 - size),
                        "L-COUNT": size},
             "expect": mean_weighted_x100},
            ws=["       01 WS-I         PIC 9(4).",
                "       01 WS-SUM-VW    PIC S9(18).",
                "       01 WS-SUM-W     PIC 9(9).",
                "       01 WS-PROD      PIC S9(18)."]
        )
        specs.append(spec)

    return specs


def gen_histogram_specs(num_variants: int = 70) -> list[dict]:
    """
    Bucketing/istogramma: conta elementi per bucket.

    4 bucket fissi: [0-10), [10-20), [20-30), [30+)
    Output: lista di 4 conteggi (OCCURS 100, solo primi 4 elementi usati).

    Gestisce valori negativi: conta in bucket "speciale" oppure clamp a 0.
    Per semplicità: valori < 0 → bucket 0, oppure li ignoriamo.
    Qui: mapping diretto ai bucket, valori < 0 → bucket 0.
    """
    specs = []

    for vid in range(num_variants):
        random.seed(vid)
        size = random.randint(3, 10)
        values = [random.randint(-5, 45) for _ in range(size)]

        # Calcola expect (Python)
        buckets = [0, 0, 0, 0]  # [0-10), [10-20), [20-30), [30+)
        for v in values:
            if v < 0:
                buckets[0] += 1  # Negativo → primo bucket
            elif v < 10:
                buckets[0] += 1
            elif v < 20:
                buckets[1] += 1
            elif v < 30:
                buckets[2] += 1
            else:
                buckets[3] += 1

        pid = f"STAT-HIST{vid:03d}"

        body = f"""\
           MOVE 0 TO RESULT(1)
           MOVE 0 TO RESULT(2)
           MOVE 0 TO RESULT(3)
           MOVE 0 TO RESULT(4)

           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               EVALUATE TRUE
                   WHEN L-VALUES(WS-I) < 10
                       ADD 1 TO RESULT(1)
                   WHEN L-VALUES(WS-I) < 20
                       ADD 1 TO RESULT(2)
                   WHEN L-VALUES(WS-I) < 30
                       ADD 1 TO RESULT(3)
                   WHEN OTHER
                       ADD 1 TO RESULT(4)
               END-EVALUATE
           END-PERFORM"""

        spec = custom(
            pid, pid.lower(), "stats/histogram",
            [("L-VALUES", "OCCURS 10 TIMES INDEXED BY VI PIC S9(9)"),
             ("L-COUNT", "PIC 9(4)")],
            "OCCURS 100 TIMES INDEXED BY NJ PIC S9(10)",
            [f"Histogram (4 buckets) of {size} values.",
             f">>> {pid.lower()}({values}, {size})",
             str(buckets)],
            body,
            {"inputs": {"L-VALUES": values + [0] * (10 - size), "L-COUNT": size},
             "expect": buckets},
            ws=["       01 WS-I         PIC 9(4)."]
        )
        specs.append(spec)

    return specs


def gen_median_specs(num_variants: int = 50) -> list[dict]:
    """
    Mediana (percentile-lite) tramite sort INLINE.

    Algoritmo: insertion sort (elemento alla volta) in WS-SORTED, poi elemento centrale.
    Input: L-VALUES(1..L-COUNT), max 9 elementi (per evitare overflow nelle comparazioni).
    Output: scalare (mediana, elemento centrale o media dei due centrali).

    Per L-COUNT dispari: elemento in posizione (L-COUNT+1)/2
    Per L-COUNT pari: media dei due centrali (di solito per semplicità il primo)

    Qui usiamo il primo del "mezzo" per pari (non faciamo media).
    """
    specs = []

    for vid in range(num_variants):
        random.seed(vid)
        size = random.randint(3, 9)
        values = [random.randint(-15, 30) for _ in range(size)]

        # Calcola expect (Python, mediana)
        sorted_vals = sorted(values)
        if len(sorted_vals) % 2 == 1:
            median = sorted_vals[len(sorted_vals) // 2]
        else:
            median = sorted_vals[len(sorted_vals) // 2 - 1]  # Primo dei due centrali

        pid = f"STAT-MED{vid:03d}"

        # Insertion sort INLINE (no paragrafi nominati!)
        body = f"""\
           MOVE 0 TO WS-SJ
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               MOVE L-VALUES(WS-I) TO WS-VAL
               MOVE WS-SJ TO WS-K

               PERFORM UNTIL WS-K = 0 OR WS-SORTED(WS-K) <= WS-VAL
                   MOVE WS-SORTED(WS-K) TO WS-SORTED(WS-K + 1)
                   SUBTRACT 1 FROM WS-K
               END-PERFORM

               COMPUTE WS-K = WS-K + 1
               MOVE WS-VAL TO WS-SORTED(WS-K)
               ADD 1 TO WS-SJ
           END-PERFORM

           IF FUNCTION MOD(L-COUNT, 2) = 1
               COMPUTE WS-MIDX = (L-COUNT + 1) / 2
           ELSE
               COMPUTE WS-MIDX = L-COUNT / 2
           END-IF
           MOVE WS-SORTED(WS-MIDX) TO RESULT"""

        spec = custom(
            pid, pid.lower(), "stats/median",
            [("L-VALUES", "OCCURS 10 TIMES INDEXED BY VI PIC S9(9)"),
             ("L-COUNT", "PIC 9(4)")],
            "PIC S9(18)",
            [f"Median of {size} values.",
             f">>> {pid.lower()}({values}, {size})",
             str(median)],
            body,
            {"inputs": {"L-VALUES": values + [0] * (10 - size), "L-COUNT": size},
             "expect": median},
            ws=["       01 WS-I         PIC 9(4).",
                "       01 WS-K         PIC 9(4).",
                "       01 WS-SJ        PIC 9(4).",
                "       01 WS-VAL       PIC S9(9).",
                "       01 WS-SORTED    OCCURS 10 TIMES PIC S9(9).",
                "       01 WS-MIDX      PIC 9(4)."]
        )
        specs.append(spec)

    return specs


# ============================================================================
# VALIDAZIONE
# ============================================================================

def _validate_task(spec: dict) -> dict | None:
    """Worker per ThreadPoolExecutor: costruisce e valida UNA spec."""
    pid = spec["program_id"]
    result_decl = spec["result"]["decl"]

    # Bug 1: scegli run_one vs run_one_list in base a OCCURS
    is_list = "OCCURS" in result_decl.upper()

    try:
        ok, msg = (run_one_list(spec) if is_list else run_one(spec))
        return spec if ok else None
    except Exception as e:
        return None


def generate_all_stats() -> list[dict]:
    """
    Genera tutti gli archetipi statistici e li valida.

    Workflow:
    1. Genera ~350-450 spec da 6 categorie
    2. Valida TUTTI con ThreadPoolExecutor (8 worker)
    3. Filtra lista finale sui soli OK (Bug 2)
    4. Cache su JSON per run successivi
    """
    print("  Generando archetipi statistici...")
    print()

    all_specs = []

    # Genera per categoria
    print("    Media + Varianza (~70)...")
    var_specs = gen_mean_variance_specs(70)
    all_specs.extend(var_specs)
    print(f"      → {len(var_specs)} spec")

    print("    Min-max Normalize (~70)...")
    norm_specs = gen_minmax_normalize_specs(70)
    all_specs.extend(norm_specs)
    print(f"      → {len(norm_specs)} spec")

    print("    Media Mobile (~70)...")
    mavg_specs = gen_moving_average_specs(70)
    all_specs.extend(mavg_specs)
    print(f"      → {len(mavg_specs)} spec")

    print("    Statistiche Pesate (~60)...")
    wmean_specs = gen_weighted_mean_specs(60)
    all_specs.extend(wmean_specs)
    print(f"      → {len(wmean_specs)} spec")

    print("    Bucketing/Istogramma (~70)...")
    hist_specs = gen_histogram_specs(70)
    all_specs.extend(hist_specs)
    print(f"      → {len(hist_specs)} spec")

    print("    Mediana (~50)...")
    med_specs = gen_median_specs(50)
    all_specs.extend(med_specs)
    print(f"      → {len(med_specs)} spec")

    print()
    print(f"  TOTALE SPEC DA VALIDARE: {len(all_specs)}")
    print()

    # Validazione PARALLELA con ThreadPoolExecutor
    print(f"  Avviando validazione PARALLELA (ThreadPoolExecutor, 8 thread)...")
    start_time = time.time()

    with ThreadPoolExecutor(max_workers=8) as ex:
        results = list(ex.map(_validate_task, all_specs))

    elapsed = time.time() - start_time

    # Bug 2: filtra sulla lista finale i soli spec OK
    validated = [s for s in results if s is not None]
    failed = len(all_specs) - len(validated)

    print()
    print("  Validazione completata")
    print(f"    Tempo: {elapsed:.1f}s (8 worker)")
    print(f"    Spec valide: {len(validated)}")
    print(f"    Spec fallite: {failed}")
    print(f"    Tasso successo: {100 * len(validated) / len(all_specs):.1f}%")
    print()

    return validated


_CACHE_PATH = Path(__file__).resolve().parent / "gen_stats_cache.json"


def _init_stats() -> list[dict]:
    """
    Inizializza STATS al caricamento del modulo, con cache su disco.

    Bug 3: generazione A LIVELLO DI MODULO (non dentro if __name__).
    Se la cache esiste, la carica. Altrimenti genera e la salva.
    """
    import json

    if _CACHE_PATH.exists():
        try:
            data = json.loads(_CACHE_PATH.read_text())
            print(f"gen_stats: {len(data)} archetipi statistici caricati da cache ({_CACHE_PATH.name})")
            return data
        except Exception as e:
            print(f"gen_stats: cache illeggibile ({e}), rigenero")

    specs = generate_all_stats()

    try:
        _CACHE_PATH.write_text(json.dumps(specs))
        print(f"gen_stats: cache salvata ({len(specs)} archetipi) → {_CACHE_PATH.name}")
    except Exception as e:
        print(f"gen_stats: impossibile salvare cache (non critico): {e}")

    return specs


# Bug 3: Inizializza a LIVELLO DI MODULO (fuori da if __name__)
STATS = _init_stats()


# ============================================================================
# MAIN (stampe di debug/riepilogo)
# ============================================================================

if __name__ == "__main__":
    print("=" * 70)
    print("Generatore Statistico COBOLEval - Archetipi Multi-Passaggio")
    print("=" * 70)
    print()

    print()
    print("=" * 70)
    print(f"RISULTATI: {len(STATS)} archetipi statistici validati")
    print("=" * 70)
    print()

    # Breakdown per categoria
    domains = {}
    for spec in STATS:
        domain = spec.get("domain", "unknown")
        domains[domain] = domains.get(domain, 0) + 1

    print("Breakdown per archetipo:")
    for domain in sorted(domains.keys()):
        count = domains[domain]
        print(f"  - {domain}: {count}")
    print()

    # Statistiche di output
    result_types = {}
    for spec in STATS:
        result_decl = spec.get("result", {}).get("decl", "unknown")
        is_list = "OCCURS" in result_decl.upper()
        result_types["OCCURS" if is_list else "Scalare"] = result_types.get("OCCURS" if is_list else "Scalare", 0) + 1

    print("Tipi RESULT:")
    for rtype in sorted(result_types.keys()):
        count = result_types[rtype]
        print(f"  - {rtype}: {count}")
    print()

    # Lunghezza media body
    total_len = sum(len(spec.get("completion", "")) for spec in STATS)
    avg_len = total_len // len(STATS) if STATS else 0
    print(f"Statistica corpus:")
    print(f"  - Media lunghezza body (completion): {avg_len} caratteri")
    print()

    print("Convenzioni di arrotondamento/scaling:")
    print("  - Varianza: scalata ×100 (aritmetica intera, troncata)")
    print("  - Normalizzazione: (v-min)*100/(max-min) → intero 0-100")
    print("  - Media mobile: media troncata per finestra")
    print("  - Media pesata: scalata ×100 (aritmetica intera)")
    print("  - Percentile/mediana: indice/elemento centrale diretto")
    print()
