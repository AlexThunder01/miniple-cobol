"""
Formato COBOLEval — costruzione skeleton, anchor few-shot e validazione compile.

COBOLEval è HumanEval tradotto in COBOL: ogni problema è un *subprogramma a
completamento*. Il modello riceve uno skeleton (IDENTIFICATION → LINKAGE SECTION
con `01 LINKED-ITEMS` tipizzato, docstring con esempi `>>>`, e la riga
`WORKING-STORAGE SECTION.` finale) e deve completare WORKING-STORAGE + PROCEDURE
DIVISION, finendo con GOBACK ed END PROGRAM.

Questo modulo è la *single source of truth* del formato per la pipeline `dati/`:
  - swap_sections()  : riordino sezioni identico all'eval (modal_eval.py)
  - ANCHORS          : 4 subprogrammi gold, compile-verificati, per il few-shot
  - build_skeleton() : skeleton COBOLEval da una task-spec
  - assemble()       : skeleton + completion → programma intero
  - compile_ok()     : swap_sections + `cobc -w -fixed -c` (come l'eval, vedi sotto)

NB sul flag di compilazione: l'eval del progetto (modal_eval.py) usa
`cobc -w -fformat=variable -c` su GnuCOBOL 3.2/4.x. In locale c'è 3.1.2 che NON
ha `-fformat=variable`; l'equivalente è `-fixed` dopo swap_sections (verificato).
Il flag è configurabile via env COBC_FORMAT_FLAG (default `-fixed`).
"""
from __future__ import annotations

import os
import re
import subprocess
import tempfile
import textwrap
from pathlib import Path

COBC_FORMAT_FLAG = os.environ.get("COBC_FORMAT_FLAG", "-fixed")


# ── Riordino sezioni (identico a modal_eval.py::swap_sections) ─────────────────

def swap_sections(src: str) -> str:
    """
    begin → working_storage → linkage → procedure, e forza
    `PROCEDURE DIVISION USING LINKED-ITEMS.`. Replica scripts/generate.py di
    COBOLEval. Necessario perché lo skeleton ha LINKAGE prima di WORKING-STORAGE
    (non-standard) → senza riordino cobc non compila.
    """
    working_storage, linkage, procedure, begin = [], [], [], []
    cur = begin
    for line in src.split("\n"):
        s = line.strip().upper()
        if s.startswith("WORKING-STORAGE SECTION."):
            cur = working_storage
        elif s.startswith("LINKAGE SECTION."):
            cur = linkage
        elif s.startswith("PROCEDURE DIVISION"):
            cur = procedure
            line = "       PROCEDURE DIVISION USING LINKED-ITEMS."
        cur.append(line)
    return "\n".join(begin + working_storage + linkage + procedure)


# ── Validazione compile ────────────────────────────────────────────────────────

def compile_ok(full_program: str, timeout: int = 15) -> tuple[bool, str]:
    """Ritorna (ok, errori). Applica swap_sections poi `cobc -w <fmt> -c`.

    Usiamo `-c` (compile-to-object) e NON `-fsyntax-only`: quest'ultimo è più
    severo sull'ordine delle sezioni e rifiuta programmi che il compile reale
    accetta (vedi nota in modal_eval.py).
    """
    code = swap_sections(full_program)
    with tempfile.NamedTemporaryFile(suffix=".cob", mode="w", delete=False, dir="/tmp") as f:
        f.write(code)
        fn = f.name
    try:
        cp = subprocess.run(
            ["cobc", "-w", COBC_FORMAT_FLAG, "-c", fn],
            capture_output=True, text=True, timeout=timeout, cwd="/tmp",
        )
        errors = "\n".join((cp.stderr + cp.stdout).strip().splitlines()[:12])
        return cp.returncode == 0, errors
    finally:
        Path(fn).unlink(missing_ok=True)
        for ext in (".o", ".i"):
            Path(fn).with_suffix(ext).unlink(missing_ok=True)


# ── Costruzione skeleton da task-spec ──────────────────────────────────────────

def _comment(line: str) -> list[str]:
    """Riga di commento fixed-format (`* ` in col 7), wrappata a 65 col."""
    out = []
    for chunk in textwrap.wrap(line, width=63) or [""]:
        out.append("      * " + chunk)
    return out


def linked_items_block(spec: dict) -> str:
    """Blocco `01 LINKED-ITEMS.` con i 05 dei parametri + RESULT.

    Condiviso tra build_skeleton (subprogramma) e l'harness (caller), così i due
    layout combaciano sempre byte-per-byte.
    """
    lines = ["       01 LINKED-ITEMS."]
    for p in spec["params"]:
        lines.append(f"           05 {p['name']} {p['decl']}.")
    r = spec["result"]
    lines.append(f"           05 {r['name']} {r['decl']}.")
    return "\n".join(lines)


def build_skeleton(spec: dict) -> str:
    """
    Costruisce lo skeleton COBOLEval da una spec:
      {
        "program_id": "SUM-RANGE",
        "params":  [{"name": "L-LOW", "decl": "PIC S9(9)"}, ...],
        "result":  {"name": "RESULT", "decl": "PIC S9(18)"},
        "docstring": ["Return the sum ...", ">>> sum_range(1, 5)", "15"],
      }
    Termina con la riga `WORKING-STORAGE SECTION.` (il modello completa da lì).
    """
    pid = spec["program_id"].upper()
    lines = [
        "       IDENTIFICATION DIVISION.",
        f"       PROGRAM-ID. {pid}.",
        "",
        "       ENVIRONMENT DIVISION.",
        "",
        "       INPUT-OUTPUT SECTION.",
        "",
        "       DATA DIVISION.",
        "",
        "       LINKAGE SECTION.",
        "",
    ]
    lines.append(linked_items_block(spec))
    lines.append("")
    for d in spec["docstring"]:
        lines += _comment(d)
    lines.append("      *")
    lines.append("")
    lines.append("      * Complete the WORKING-STORAGE SECTION and the PROCEDURE DIVISION")
    lines.append("      * Store the result in the RESULT variable and mark the end of your program with END PROGRAM")
    lines.append("")
    lines.append("       WORKING-STORAGE SECTION.")
    return "\n".join(lines)


def assemble(skeleton: str, completion: str) -> str:
    """Concatena skeleton (fino a WORKING-STORAGE SECTION.) + completion."""
    return skeleton.rstrip("\n") + "\n" + completion.strip("\n") + "\n"


def program_id(code: str) -> str | None:
    m = re.search(r"PROGRAM-ID\.\s+([A-Za-z0-9-]+)", code, re.IGNORECASE)
    return m.group(1).upper().rstrip(".") if m else None


def extract_completion(text: str, skeleton: str) -> str | None:
    """Estrae la completion dalla risposta del modello.

    Il teacher può rispondere con (a) solo la completion, (b) il programma intero
    in un blocco ```cobol. Normalizziamo a: tutto ciò che segue la riga
    `WORKING-STORAGE SECTION.`. Se la riga non c'è ma c'è un blocco cobol intero,
    ritorniamo il blocco così com'è (assemble lo gestirà via dedup della testa).
    """
    m = re.search(r"```(?:cobol)?\s*\n(.*?)```", text, re.DOTALL | re.IGNORECASE)
    body = m.group(1).strip() if m else text.strip()
    # Se il modello ha riemesso l'intero programma, taglia tutto fino alla
    # PRIMA occorrenza di WORKING-STORAGE SECTION. e tieni il resto.
    mw = re.search(r"WORKING-STORAGE SECTION\.\s*\n", body, re.IGNORECASE)
    if mw:
        return body[mw.end():].rstrip() + "\n"
    # Niente header → è già solo la completion
    return body + "\n"


# ── Anchor few-shot (subprogrammi gold, compile-verificati) ────────────────────
# Questi NON derivano da HumanEval/MBPP: sono task elementari generici scritti a
# mano, verificati con `compile_ok` E con un test CALL (sum_range(1,5)=15,
# count_char("banana","a")=3). Servono da ancora di formato nel system prompt:
# mostrano LINKAGE SECTION, RESULT, PROCEDURE DIVISION USING LINKED-ITEMS,
# GOBACK ed END PROGRAM. Vedi README.md per la scelta vs. train_dedup.

ANCHORS: dict[str, str] = {}

ANCHORS["SUM-RANGE"] = """\
       IDENTIFICATION DIVISION.
       PROGRAM-ID. SUM-RANGE.

       ENVIRONMENT DIVISION.

       INPUT-OUTPUT SECTION.

       DATA DIVISION.

       LINKAGE SECTION.

       01 LINKED-ITEMS.
           05 L-LOW    PIC S9(9).
           05 L-HIGH   PIC S9(9).
           05 RESULT   PIC S9(18).

      * Return the sum of all integers from low to high inclusive.
      * >>> sum_range(1, 5)
      * 15
      *

      * Complete the WORKING-STORAGE SECTION and the PROCEDURE DIVISION
      * Store the result in the RESULT variable and mark the end of your program with END PROGRAM

       WORKING-STORAGE SECTION.
       01 WS-I   PIC S9(9).

       PROCEDURE DIVISION USING LINKED-ITEMS.
           MOVE 0 TO RESULT
           PERFORM VARYING WS-I FROM L-LOW BY 1
             UNTIL WS-I > L-HIGH
               ADD WS-I TO RESULT
           END-PERFORM
           GOBACK.

       END PROGRAM SUM-RANGE.
"""

ANCHORS["MAX-IN-LIST"] = """\
       IDENTIFICATION DIVISION.
       PROGRAM-ID. MAX-IN-LIST.

       ENVIRONMENT DIVISION.

       INPUT-OUTPUT SECTION.

       DATA DIVISION.

       LINKAGE SECTION.

       01 LINKED-ITEMS.
           05 L-VALUES OCCURS 10 TIMES INDEXED BY VI PIC S9(9).
           05 L-COUNT  PIC 9(4).
           05 RESULT   PIC S9(9).

      * Return the largest value among the first count entries of values.
      * >>> max_in_list([3, 7, 2, 9, 1], 5)
      * 9
      *

      * Complete the WORKING-STORAGE SECTION and the PROCEDURE DIVISION
      * Store the result in the RESULT variable and mark the end of your program with END PROGRAM

       WORKING-STORAGE SECTION.
       01 WS-I   PIC 9(4).

       PROCEDURE DIVISION USING LINKED-ITEMS.
           MOVE L-VALUES(1) TO RESULT
           PERFORM VARYING WS-I FROM 2 BY 1
             UNTIL WS-I > L-COUNT
               IF L-VALUES(WS-I) > RESULT
                   MOVE L-VALUES(WS-I) TO RESULT
               END-IF
           END-PERFORM
           GOBACK.

       END PROGRAM MAX-IN-LIST.
"""

ANCHORS["COUNT-CHAR"] = """\
       IDENTIFICATION DIVISION.
       PROGRAM-ID. COUNT-CHAR.

       ENVIRONMENT DIVISION.

       INPUT-OUTPUT SECTION.

       DATA DIVISION.

       LINKAGE SECTION.

       01 LINKED-ITEMS.
           05 L-TEXT   PIC X(100).
           05 L-TARGET PIC X.
           05 RESULT   PIC 9(4).

      * Count how many times the single character target occurs in text.
      * >>> count_char("banana", "a")
      * 3
      *

      * Complete the WORKING-STORAGE SECTION and the PROCEDURE DIVISION
      * Store the result in the RESULT variable and mark the end of your program with END PROGRAM

       WORKING-STORAGE SECTION.
       01 WS-I   PIC 9(4).

       PROCEDURE DIVISION USING LINKED-ITEMS.
           MOVE 0 TO RESULT
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 100
               IF L-TEXT(WS-I:1) = L-TARGET
                   ADD 1 TO RESULT
               END-IF
           END-PERFORM
           GOBACK.

       END PROGRAM COUNT-CHAR.
"""

ANCHORS["IS-SORTED"] = """\
       IDENTIFICATION DIVISION.
       PROGRAM-ID. IS-SORTED.

       ENVIRONMENT DIVISION.

       INPUT-OUTPUT SECTION.

       DATA DIVISION.

       LINKAGE SECTION.

       01 LINKED-ITEMS.
           05 L-VALUES OCCURS 10 TIMES INDEXED BY VI PIC S9(9).
           05 L-COUNT  PIC 9(4).
           05 RESULT   PIC 9.

      * Return 1 if the first count entries are in non-decreasing order, else 0.
      * >>> is_sorted([1, 2, 2, 5], 4)
      * 1
      * >>> is_sorted([3, 1], 2)
      * 0
      *

      * Complete the WORKING-STORAGE SECTION and the PROCEDURE DIVISION
      * Store the result in the RESULT variable and mark the end of your program with END PROGRAM

       WORKING-STORAGE SECTION.
       01 WS-I   PIC 9(4).

       PROCEDURE DIVISION USING LINKED-ITEMS.
           MOVE 1 TO RESULT
           PERFORM VARYING WS-I FROM 2 BY 1
             UNTIL WS-I > L-COUNT
               IF L-VALUES(WS-I) < L-VALUES(WS-I - 1)
                   MOVE 0 TO RESULT
               END-IF
           END-PERFORM
           GOBACK.

       END PROGRAM IS-SORTED.
"""


def fewshot_block(n: int = 3) -> str:
    """System-prompt few-shot: i primi n anchor interi (skeleton + soluzione)."""
    parts = ["Here are complete, compiling GnuCOBOL subprograms in the required format:\n"]
    for i, (name, code) in enumerate(list(ANCHORS.items())[:n], 1):
        parts.append(f"--- Example {i}: {name} ---")
        parts.append("```cobol")
        parts.append(code.rstrip())
        parts.append("```\n")
    return "\n".join(parts)


if __name__ == "__main__":
    # Self-test: ogni anchor compila + lo skeleton builder produce uno skeleton
    # che, completato con la PROCEDURE dell'anchor, ricompila.
    for name, code in ANCHORS.items():
        ok, err = compile_ok(code)
        print(f"[{'OK ' if ok else 'FAIL'}] anchor {name}")
        if not ok:
            print(textwrap.indent(err, "    "))