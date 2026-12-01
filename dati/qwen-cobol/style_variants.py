"""
Varianti di STILE degli archetipi runtime-verificati — anti-monocultura.

Problema: tutti gli archetipi autorati escono dallo stesso builder con gli stessi
nomi (WS-I/WS-J/WS-LEN/WS-PTR, L-TEXT/L-VALUES) e lo stesso PROGRAM-ID style.
A quota alta nel training il modello rischia di imparare lo *stile dell'autore*
invece della competenza. Fix: per ogni task genero UNA variante con nomi diversi
(WS, parametri, PROGRAM-ID) → prompt e completion superficialmente diversi,
stessa semantica, stesso `expect` → ri-validata a runtime per costruzione.

Cap: 1 variante per task (totale ≤2 sample/task, lezione mode-collapse di giugno).

Uso:
  python3 style_variants.py          # genera + valida le varianti, stampa il tally
  from style_variants import build_variants   # per build_dataset.py
"""
from __future__ import annotations

import copy
import re

# Pool di rename deterministici (seed = indice del task) — niente randomness
WS_POOLS = [
    {"WS-I": "WS-IDX", "WS-J": "WS-POS", "WS-LEN": "WS-SIZE", "WS-PTR": "WS-P",
     "WS-C": "WS-CH", "WS-K": "WS-KK", "WS-T": "WS-TMP", "WS-A": "WS-X1",
     "WS-B": "WS-X2", "WS-START": "WS-BEGIN", "WS-EDIT": "WS-FMT",
     "WS-U": "WS-UC", "WS-D": "WS-DUMMY", "WS-RJ": "WS-OUTIDX"},
    {"WS-I": "WS-CNT", "WS-J": "WS-OUT", "WS-LEN": "WS-NCHARS", "WS-PTR": "WS-CURSOR",
     "WS-C": "WS-CUR", "WS-K": "WS-LIM", "WS-T": "WS-SWAP", "WS-A": "WS-LEFT",
     "WS-B": "WS-RIGHT", "WS-START": "WS-FROM", "WS-EDIT": "WS-DISP",
     "WS-U": "WS-UPPER", "WS-D": "WS-UNUSED", "WS-RJ": "WS-WPOS"},
]
PARAM_POOLS = [
    {"L-TEXT": "L-INPUT", "L-VALUES": "L-ITEMS", "L-COUNT": "L-SIZE",
     "L-N": "L-NUM", "L-A": "L-FIRST", "L-B": "L-SECOND", "L-CH": "L-CHAR",
     "L-K": "L-LIMIT", "L-SEP": "L-DELIM", "L-FROM": "L-OLD", "L-TO": "L-NEW",
     "L-STRING": "L-SRC", "L-SUB": "L-PART", "L-X": "L-VAL", "L-Y": "L-VAL2"},
    {"L-TEXT": "L-STR", "L-VALUES": "L-ARR", "L-COUNT": "L-LEN",
     "L-N": "L-TARGET", "L-A": "L-LHS", "L-B": "L-RHS", "L-CH": "L-C",
     "L-K": "L-THRESH", "L-SEP": "L-SPLIT", "L-FROM": "L-SRC-CH", "L-TO": "L-DST-CH",
     "L-STRING": "L-DATA", "L-SUB": "L-NEEDLE", "L-X": "L-P", "L-Y": "L-Q"},
]


def _rename_tokens(text: str, mapping: dict[str, str]) -> str:
    """Rename con confini di parola COBOL (evita che WS-I catturi WS-IDX)."""
    # ordina per lunghezza decrescente: prima i nomi più lunghi
    for old in sorted(mapping, key=len, reverse=True):
        text = re.sub(rf"(?<![A-Z0-9-]){re.escape(old)}(?![A-Z0-9-])",
                      mapping[old], text)
    return text


def make_variant(spec: dict, idx: int) -> dict | None:
    """Variante deterministica del task `spec` (pool scelto da idx pari/dispari)."""
    ws_map = WS_POOLS[idx % len(WS_POOLS)]
    pr_map = PARAM_POOLS[idx % len(PARAM_POOLS)]
    # Guardia anti-collisione: se il nome TARGET esiste già da qualche parte nello
    # spec (es. il task ha già un campo L-SIZE e la mappa fa L-COUNT→L-SIZE),
    # quel rename produrrebbe un nome ambiguo per cobc → salta quel singolo rename.
    spec_text = spec["completion"] + " " + " ".join(
        p["name"] + " " + p["decl"] for p in spec["params"])
    ws_map = {k: t for k, t in ws_map.items()
              if not re.search(rf"(?<![A-Z0-9-]){re.escape(t)}(?![A-Z0-9-])", spec_text)}
    pr_map = {k: t for k, t in pr_map.items()
              if not re.search(rf"(?<![A-Z0-9-]){re.escape(t)}(?![A-Z0-9-])", spec_text)}
    v = copy.deepcopy(spec)

    new_pid = ("V-" + spec["program_id"].upper())[:30]
    full_map = {**ws_map, **pr_map, spec["program_id"].upper(): new_pid}

    v["program_id"] = new_pid
    v["params"] = [{"name": _rename_tokens(p["name"], pr_map),
                    "decl": _rename_tokens(p["decl"], full_map)}
                   for p in spec["params"]]
    v["completion"] = _rename_tokens(spec["completion"], full_map)
    v["result"] = {"name": spec["result"]["name"],
                   "decl": _rename_tokens(spec["result"]["decl"], full_map)}
    # test: rinomina le chiavi degli inputs coerentemente coi nuovi parametri
    t = copy.deepcopy(spec["test"])
    t["inputs"] = {_rename_tokens(k, pr_map): val for k, val in t["inputs"].items()}
    v["test"] = t
    # docstring invariato (il task è lo stesso) — la diversità sta in nomi/PID
    return v


def build_variants(specs: list[dict]) -> list[dict]:
    return [mv for i, s in enumerate(specs) if (mv := make_variant(s, i))]


if __name__ == "__main__":
    import sys
    sys.path.insert(0, ".")
    from harness import run_one
    from gen_strings import STRINGS
    from gen_numeric_extra import NUMERIC
    from gen_lists import LISTS, run_one_list
    from gen_mirrors import MIRRORS

    base = STRINGS + NUMERIC + LISTS + MIRRORS
    variants = build_variants(base)
    ok = fail = 0
    for v in variants:
        is_list = "OCCURS" in v["result"]["decl"].upper()
        r, msg = (run_one_list(v) if is_list else run_one(v))
        if r:
            ok += 1
        else:
            fail += 1
            print(f"FAIL {v['program_id']:22} {msg[:90]}")
    print(f"\n{ok}/{len(variants)} varianti di stile validate ({fail} FAIL)")
