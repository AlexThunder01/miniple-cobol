"""
Builder per autorare subprogrammi COBOLEval in modo compatto.

Riducono SOLO il boilerplate ripetuto (header PROCEDURE DIVISION, GOBACK,
END PROGRAM, indice di loop): la *logica* di ogni funzione resta scritta a mano
e distinta — quindi diversità reale, non mode collapse. Ogni builder ritorna una
spec completa di `test` per il gate runtime.

Convenzioni di indentazione (fixed format):
  - WS: righe `01`/`05` a colonna 8  → 7 spazi di prefisso
  - corpo PROCEDURE: statement a colonna 12 → 11 spazi
  - corpo dentro PERFORM/IF: a colonna 16 → 15 spazi
"""
from __future__ import annotations


def _params(pairs) -> list[dict]:
    return [{"name": n, "decl": d} for n, d in pairs]


def _completion(pid: str, ws_lines: list[str], body: str) -> str:
    parts: list[str] = list(ws_lines)
    if ws_lines:
        parts.append("")
    parts.append("       PROCEDURE DIVISION USING LINKED-ITEMS.")
    parts.append(body.rstrip("\n"))
    parts.append("           GOBACK.")
    parts.append("")
    parts.append(f"       END PROGRAM {pid}.")
    parts.append("")
    return "\n".join(parts)


def spec(pid, ep, domain, params, result_decl, doc, completion, test) -> dict:
    return {
        "program_id": pid.upper(),
        "entry_point": ep,
        "domain": domain,
        "params": _params(params),
        "result": {"name": "RESULT", "decl": result_decl},
        "docstring": doc,
        "completion": completion,
        "test": test,
    }


def compute(pid, ep, domain, params, result_decl, doc, expr, test, *, ws=None) -> dict:
    """Subprogramma il cui corpo è un solo `COMPUTE RESULT = <expr>`."""
    body = f"           COMPUTE RESULT = {expr}"
    return spec(pid, ep, domain, params, result_decl, doc, _completion(pid, ws or [], body), test)


def custom(pid, ep, domain, params, result_decl, doc, body, test, *, ws=None) -> dict:
    """Subprogramma con WS e corpo PROCEDURE arbitrari (già indentati)."""
    return spec(pid, ep, domain, params, result_decl, doc, _completion(pid, ws or [], body), test)


def reduce_arr(pid, ep, domain, doc, elem_decl, result_decl, init, step, test,
               *, size=20, init_first=False, extra_ws=None) -> dict:
    """Riduzione su `L-VALUES(1..L-COUNT)`.

    init_first=False : MOVE init TO RESULT, poi loop da 1.
    init_first=True  : MOVE L-VALUES(1) TO RESULT, poi loop da 2 (per max/min).
    `step` sono gli statement nel loop (indent 15), che usano L-VALUES(WS-I)/RESULT.
    """
    params = [
        ("L-VALUES", f"OCCURS {size} TIMES INDEXED BY VI {elem_decl}"),
        ("L-COUNT", "PIC 9(4)"),
    ]
    ws = ["       01 WS-I   PIC 9(4)."] + (extra_ws or [])
    if init_first:
        body = (
            "           MOVE L-VALUES(1) TO RESULT\n"
            "           PERFORM VARYING WS-I FROM 2 BY 1 UNTIL WS-I > L-COUNT\n"
            f"{step}\n"
            "           END-PERFORM"
        )
    else:
        body = (
            f"           MOVE {init} TO RESULT\n"
            "           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT\n"
            f"{step}\n"
            "           END-PERFORM"
        )
    return spec(pid, ep, domain, params, result_decl, doc, _completion(pid, ws, body), test)


def scan_str(pid, ep, domain, doc, result_decl, init, step, test,
             *, text_len=100, extra_ws=None) -> dict:
    """Scansione carattere per carattere di `L-TEXT` (PIC X(text_len)).

    `step` usa L-TEXT(WS-I:1) e RESULT (indent 15). Loop 1..text_len.
    """
    params = [("L-TEXT", f"PIC X({text_len})")]
    ws = ["       01 WS-I   PIC 9(4)."] + (extra_ws or [])
    body = (
        f"           MOVE {init} TO RESULT\n"
        f"           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > {text_len}\n"
        f"{step}\n"
        "           END-PERFORM"
    )
    return spec(pid, ep, domain, params, result_decl, doc, _completion(pid, ws, body), test)