"""Audit CPU del JSONL Qwen-COBOL verificato. Uso: python3 verifica_preliminare.py file.jsonl"""
import argparse
import calendar
import hashlib
import json
import platform
import random
import re
import subprocess
import tempfile
from collections import Counter
from decimal import Decimal
from pathlib import Path

DATA_SHA = "3b493c51cade24b8e9940d1bd5b939ef237be0f13156a051b38e313f0007d634"
SEED = 1337


def fingerprint(row):
    """Elimina solo commenti fixed-format, righe vuote, spazi finali e ID di chiusura."""
    lines = []
    end = re.compile(r"(\bEND PROGRAM\s+)" + re.escape(row["task_id"]) + r"(?=\.)", re.I)
    for line in row["completion"].splitlines():
        if line.strip() and line[6:7] not in {"*", "/"}:
            lines.append(end.sub(r"\1<ID>", line.rstrip()))
    return hashlib.sha256("\n".join(lines).encode()).hexdigest()


def split_probe(rows):
    ordered = sorted(rows, key=lambda row: row["task_id"])
    random.Random(SEED).shuffle(ordered)
    n = len(ordered)
    train, dev, test = ordered[:8*n//10], ordered[8*n//10:9*n//10], ordered[9*n//10:]
    known = {fingerprint(row) for row in train}
    return {
        "rows": n, "distinct_bodies": len({fingerprint(row) for row in rows}),
        "train": len(train), "dev": len(dev), "test": len(test),
        "dev_body_in_train": sum(fingerprint(row) in known for row in dev),
        "test_body_in_train": sum(fingerprint(row) in known for row in test),
    }


def sections(code):
    # Il JSONL usa un unico scheletro LINKAGE -> WORKING-STORAGE -> PROCEDURE.
    # Spostiamo blocchi interi, senza cambiare nessuna riga della firma.
    lines = code.splitlines(keepends=True)
    def locate(prefix):
        found = [i for i, line in enumerate(lines) if line[6:7] == " " and
                 line[7:].strip().upper().startswith(prefix)]
        if len(found) != 1:
            raise ValueError(f"Sezione ambigua o assente: {prefix}")
        return found[0]
    link, work, proc = map(locate, ("LINKAGE SECTION.", "WORKING-STORAGE SECTION.", "PROCEDURE DIVISION"))
    if not link < work < proc:
        raise ValueError("Ordine inatteso")
    return "".join(lines[:link]+lines[work:proc]+lines[link:work]+lines[proc:])


def cases():
    # Gli attesi derivano dalle specifiche, indipendentemente dalla risposta COBOL.
    return {
        "IS-LEAP-YEAR": [({"L-YEAR": y}, int(calendar.isleap(y))) for y in range(1800, 2200)],
        "NET-PAY": [({"L-GROSS": g, "L-TAX-PCT": t}, Decimal(g)*(100-t)/100)
                    for g in (0, 1, 250, 2000) for t in (0, 1, 25, 50, 99, 100)],
        "NEEDS-REORDER": [({"L-ONHAND": a, "L-MIN": b}, int(a < b))
                          for a in range(6) for b in range(6)],
        "TOTAL-MINUTES": [({"L-HOURS": h, "L-MINS": m}, 60*h+m)
                          for h in (0, 1, 12, 23, 48) for m in (0, 1, 30, 59)],
    }


def execute(row, samples, raw):
    # Esegue solo i riferimenti del file con hash fissato e le quattro mutazioni locali.
    layout = row["full_program"].split("       01 LINKED-ITEMS.\n", 1)[1].split("\n\n", 1)[0]
    caller = ["       identification division.", "       program-id. caller.",
              "       data division.", "       working-storage section.",
              "       01 LINKED-ITEMS.", layout, "       procedure division."]
    for args, _ in samples:
        caller.append("           initialize LINKED-ITEMS")
        for name, value in args.items():
            caller.append(f"           move {value} to {name}")
        caller.extend([f'           call "{row["task_id"]}" using LINKED-ITEMS',
                       "           display RESULT"])
    caller.append("           stop run.")
    with tempfile.TemporaryDirectory() as temp:
        work = Path(temp)
        (work/"caller.cob").write_text("\n".join(caller)+"\n")
        (work/"program.cob").write_text(sections(raw))
        compiled = subprocess.run(["cobc","-w","-fixed","-x","-o","runner","caller.cob","program.cob"],
                                  cwd=work, capture_output=True, text=True, timeout=30)
        if compiled.returncode:
            return {"state":"compile_error", "diagnostic":next((line.strip() for line in compiled.stderr.splitlines() if "error:" in line.lower()), compiled.stderr.strip()[:300])}
        ran = subprocess.run(["./runner"], cwd=work, capture_output=True, text=True, timeout=15)
        values = ran.stdout.splitlines()
        if ran.returncode or len(values) != len(samples):
            return {"state":"execution_error", "exit":ran.returncode, "lines":len(values)}
    tolerance = Decimal("0.000001") if row["task_id"] == "NET-PAY" else Decimal(0)
    passed = sum(abs(Decimal(actual.strip())-expected) <= tolerance
                 for actual, (_, expected) in zip(values, samples))
    return {"state":"executed", "passed":passed, "cases":len(samples)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", type=Path)
    args = parser.parse_args()
    data = args.dataset.read_bytes()
    if hashlib.sha256(data).hexdigest() != DATA_SHA:
        parser.error("Impronta diversa dal corpus verificato")
    rows = [json.loads(line) for line in data.splitlines()]
    by_id = {row["task_id"]:row for row in rows}
    if len(by_id) != len(rows):
        raise ValueError("ID duplicati")
    probes = cases()
    results = {key: execute(by_id[key], samples, by_id[key]["full_program"]) for key,samples in probes.items()}
    golden_ok = all(res["state"] == "executed" and res["passed"] == res["cases"] for res in results.values())
    changes = [
        ("firma", "NET-PAY", "PROCEDURE DIVISION USING LINKED-ITEMS.", "PROCEDURE DIVISION USING BAD-ARG.", "compile_error"),
        ("sintassi", "NET-PAY", "COMPUTE RESULT =", "COMPUTE RESULT ? =", "compile_error"),
        ("risposta_costante", "NET-PAY", "L-GROSS - (L-GROSS * L-TAX-PCT / 100)", "1500", "wrong_result"),
        ("soglia_inclusiva", "NEEDS-REORDER", "IF L-ONHAND < L-MIN", "IF L-ONHAND <= L-MIN", "wrong_result"),
    ]
    mutants = {}
    for label, key, before, after, expected in changes:
        row = by_id[key]
        if row["full_program"].count(before) != 1:
            raise ValueError(f"Mutazione non univoca: {label}")
        outcome = execute(row, probes[key], row["full_program"].replace(before,after))
        observed = outcome["state"]
        if observed == "executed" and outcome["passed"] < outcome["cases"]:
            observed = "wrong_result"
        mutants[label] = {**outcome, "rejected_as_expected": observed == expected}
    ok = golden_ok and all(r["rejected_as_expected"] for r in mutants.values())
    report = {"dataset_sha256":DATA_SHA, "seed":SEED, "python":platform.python_version(),
              "compiler":subprocess.check_output(["cobc","-V"],text=True).splitlines()[0],
              "domains":len(Counter(r["domain"] for r in rows)), "row_split_probe":split_probe(rows),
              "reference_cases":results, "mutations":mutants, "checks_passed":ok}
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
