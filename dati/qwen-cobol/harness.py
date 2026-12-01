"""
Harness di esecuzione automatico: da una spec + caso di test costruisce un
CALLER COBOL, fa CALL al subprogramma (riordinato come l'eval) e confronta
RESULT col valore atteso. È il gate di *correttezza runtime* della pipeline.

Ogni voce di programs.PROGRAMS deve avere:
    "test": {"inputs": {"L-NOME": valore_o_lista, ...}, "expect": "..."}
I valori scalari sono numeri o stringhe Python; per i parametri OCCURS si passa
una lista (un MOVE per elemento). Il confronto è tollerante: numerico→float con
epsilon, altrimenti stringa.
"""
from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path

from coboleval_format import assemble, build_skeleton, linked_items_block, swap_sections


def _fmt(v) -> str:
    if isinstance(v, str):
        return '"' + v.replace('"', '') + '"'
    return str(v)


def build_caller(spec: dict) -> str:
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
    pid = spec["program_id"].upper()
    res = spec["result"]["name"]
    return (
        "       IDENTIFICATION DIVISION.\n"
        "       PROGRAM-ID. CALLER.\n"
        "       DATA DIVISION.\n"
        "       WORKING-STORAGE SECTION.\n"
        f"{li}\n"
        "       PROCEDURE DIVISION.\n"
        + "\n".join(moves) + "\n"
        f'           CALL "{pid}" USING LINKED-ITEMS\n'
        f'           DISPLAY "[" {res} "]"\n'
        "           STOP RUN.\n"
    )


def _match(got: str, expect) -> bool:
    g, e = got.strip(), str(expect).strip()
    try:
        return abs(float(g) - float(e)) < 1e-3
    except ValueError:
        return g == e


def run_one(spec: dict, workdir: Path | None = None) -> tuple[bool, str]:
    """Ritorna (ok, messaggio). ok=True se RESULT combacia con expect."""
    own = workdir is None
    d = Path(tempfile.mkdtemp(prefix="cobol_rt_")) if own else workdir
    pid = spec["program_id"].upper()
    full = swap_sections(assemble(build_skeleton(spec), spec["completion"]))
    (d / f"{pid}.cob").write_text(full)
    (d / f"CALL-{pid}.cob").write_text(build_caller(spec))
    binp = d / f"run_{pid}"
    cp = subprocess.run(
        ["cobc", "-w", "-fixed", "-x", "-o", str(binp),
         str(d / f"CALL-{pid}.cob"), str(d / f"{pid}.cob")],
        capture_output=True, text=True, timeout=30,
    )
    if cp.returncode != 0:
        return False, f"caller build fail: {cp.stderr.strip()[:200]}"
    r = subprocess.run([str(binp)], capture_output=True, text=True, cwd=str(d), timeout=30)
    out = r.stdout.strip()
    if "[" not in out:
        return False, f"no output (stderr: {r.stderr.strip()[:150]})"
    got = out[out.find("[") + 1:out.rfind("]")].strip()
    expect = spec["test"]["expect"]
    return _match(got, expect), f"got [{got}] expect [{expect}]"