"""Corregge le generazioni grezze con GnuCOBOL in un ambiente Linux isolato."""

import argparse
import hashlib
import signal
from decimal import Decimal, InvalidOperation
import json
from pathlib import Path
import re
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]

CHECKS = ("suffix_only", "procedure_signature", "return_instruction", "end_program_id")
# Rimuove letterali con escape COBOL e commenti inline prima di cercare istruzioni.
LEX = re.compile(r"""(?:"(?:[^"]|"")*"|'(?:[^']|'')*')|(\*>.*)""")


def rubrica(answer, task):
    lines = answer.splitlines()
    fixed = bool(answer.strip()) and "```" not in answer
    code = []
    for line in lines:
        if not line.strip():
            continue
        fixed &= (not line[:6].strip() or line[:6].strip().isdigit()) and line[6:7] in (
            " ",
            "-",
            "*",
            "/",
        )
        if line[6:7] in ("*", "/"):
            continue
        fixed &= not line[72:].strip() and "\t" not in line
        code.append(
            LEX.sub(lambda m: "" if m.group(1) else " LITERAL ", line[7:72]).upper()
        )
    body = " ".join(" ".join(code).split())
    proc = re.split(r"(?<![\w-])PROCEDURE DIVISION\b", body)
    signature = len(proc) == 2 and bool(re.match(r" USING LINKED-ITEMS\s*\.", proc[1]))
    returns = len(proc) >= 2 and bool(re.search(r"(?<![\w-])GOBACK(?![\w-])", proc[-1]))
    closing = bool(
        re.search(r"(?<![\w-])END PROGRAM " + re.escape(task) + r"\s*\.$", body)
    )
    repeated = re.search(
        r"(?<![\w-])(?:PROGRAM-ID\s*\.|(?:IDENTIFICATION DIVISION|DATA DIVISION|ENVIRONMENT DIVISION|(?:LINKAGE|INPUT-OUTPUT|WORKING-STORAGE) SECTION)(?![\w-]))",
        body,
    )
    # Nel campo sorgente un suffisso inizia con una dichiarazione o con la procedura.
    starts_as_cobol = re.match(
        r"(?:[0-9]{1,2}|PROCEDURE|LOCAL-STORAGE|COPY|REPLACE|EXEC|FD|SD)\b", body
    )
    return dict(
        zip(
            CHECKS,
            (
                bool(fixed and starts_as_cobol and not repeated),
                signature,
                returns,
                closing,
            ),
        )
    )


def assemble(skeleton, answer):
    # Il prefisso congelato fornisce i due blocchi da scambiare. La procedura
    # può avere numeri di sequenza o continuare con DIVISION sulla riga seguente.
    header, linkage = skeleton.split("       LINKAGE SECTION.\n", 1)
    layout, work = linkage.rsplit("       WORKING-STORAGE SECTION.", 1)
    lines = answer.splitlines(keepends=True)
    for index, line in enumerate(lines):
        if line[6:7] == " " and re.match(r"\s*PROCEDURE(?:\s|$)", line[7:72], re.I):
            return (
                header
                + "       WORKING-STORAGE SECTION."
                + work
                + "\n"
                + "".join(lines[:index])
                + "       LINKAGE SECTION.\n"
                + layout
                + "".join(lines[index:])
                + "\n"
            )
    raise ValueError("Inizio della PROCEDURE DIVISION assente")


def sandbox(work, command, timeout):
    # Il processo vede toolchain, configurazione GnuCOBOL e la sola directory temporanea.
    args = [
        "bwrap",
        "--unshare-all",
        "--die-with-parent",
        "--new-session",
        "--clearenv",
        "--setenv",
        "PATH",
        "/usr/bin:/bin",
        "--setenv",
        "LC_ALL",
        "C",
        "--ro-bind",
        "/usr",
        "/usr",
        "--symlink",
        "usr/bin",
        "/bin",
        "--symlink",
        "usr/lib",
        "/lib",
        "--symlink",
        "usr/lib64",
        "/lib64",
        "--ro-bind-try",
        "/etc/gnucobol",
        "/etc/gnucobol",
        "--dev",
        "/dev",
        "--proc",
        "/proc",
        "--size",
        "67108864",
        "--tmpfs",
        "/tmp",
        "--bind" if command[0] == "cobc" else "--ro-bind",
        str(work),
        "/work",
        "--chdir",
        "/work",
        "prlimit",
        "--cpu=" + str(timeout),
        "--as=536870912",
        "--fsize=8388608",
        "--nofile=64",
        "--nproc=64",
        "--",
        *command,
    ]
    with tempfile.TemporaryFile() as stdout, tempfile.TemporaryFile() as stderr:
        try:
            result = subprocess.run(
                args,
                stdin=subprocess.DEVNULL,
                stdout=stdout,
                stderr=stderr,
                timeout=timeout + 2,
            )
        except subprocess.TimeoutExpired:
            return "timeout", ""
        stdout.seek(0)
        stderr.seek(0)
        error = stderr.read(4096).decode(errors="replace")
        if error.startswith(("bwrap:", "prlimit:")):
            raise RuntimeError(error)
        if result.returncode in (-signal.SIGXCPU, 128 + signal.SIGXCPU):
            return "timeout", error[:500]
        if result.returncode:
            return "error", error[:500]
        data = stdout.read(65537)
        if len(data) > 65536:
            return "error", "Output oltre il limite"
        return "ok", data.decode(errors="replace")


def caller(task, layout, cases, count):
    lines = [
        "       identification division.",
        "       program-id. evalcaller.",
        "       data division.",
        "       working-storage section.",
        *layout.splitlines(),
        "       01 idx pic 9(4).",
        "       01 scenario pic 9(4).",
        "       procedure division.",
        "           accept scenario from argument-value",
        "           initialize LINKED-ITEMS",
        "           evaluate scenario",
    ]
    for number, case in enumerate(cases, 1):
        lines.append(f"             when {number}")
        for field, value in case["inputs"].items():
            for i, v in enumerate(value if isinstance(value, list) else [value], 1):
                dest = f"{field}({i})" if isinstance(value, list) else field
                literal = (
                    ('"' + v.replace('"', '""') + '"') if isinstance(v, str) else str(v)
                )
                lines.append(
                    f"               move {literal}"
                    if literal != '""'
                    else "               move spaces"
                )
                lines.append(f"                 to {dest}")
    lines += ["           end-evaluate", f'           call "{task}" using LINKED-ITEMS']
    if count:
        lines += [
            "           perform varying idx from 1 by 1",
            f"             until idx > {count}",
            "               display RESULT(idx)",
            "           end-perform",
        ]
    else:
        lines.append("           display RESULT")
    lines.append("           stop run.")
    if any(len(line) > 72 for line in lines):
        raise ValueError(f"Chiamante oltre colonna 72 per {task}")
    return "\n".join(lines) + "\n"


def matches(output, expected, decl, count):
    lines = output.splitlines()
    try:
        if count:
            return [int(v) for v in lines] == expected + [0] * (count - len(expected))
        if len(lines) != 1:
            return False
        if "PIC X" in decl:
            return lines[0].rstrip(" ") == str(expected).rstrip(" ")
        delta = abs(Decimal(lines[0].strip()) - Decimal(str(expected)))
        return delta < Decimal("0.001") if "COMP-2" in decl else delta == 0
    except (InvalidOperation, ValueError):
        return False


def score(task, prompt, fixtures, answer):
    checks = rubrica(answer or "", task)
    result = dict(task_id=task, checks=checks, compiled=False, passed=False, cases=[])
    if not answer:
        return {**result, "state": "missing"}
    skeleton = prompt.split("```cobol\n", 1)[1].rsplit("\n```", 1)[0]
    layout = (
        "       01 LINKED-ITEMS.\n"
        + skeleton.split("       01 LINKED-ITEMS.\n", 1)[1].split("\n\n", 1)[0]
    )
    decl = layout.upper().rsplit("05 RESULT ", 1)[1]
    occurs = re.search(r"OCCURS (\d+) TIMES", decl)
    count = int(occurs[1]) if occurs else 0
    try:
        program = assemble(skeleton, answer)
    except ValueError as error:
        return {**result, "state": "assembly_error", "message": str(error)}
    with tempfile.TemporaryDirectory() as directory:
        work = Path(directory)
        (work / "caller.cob").write_text(caller(task, layout, fixtures, count))
        (work / "sub.cob").write_text(program)
        status, message = sandbox(
            work,
            [
                "cobc",
                "-w",
                "-fixed",
                "-debug",
                "-x",
                "-o",
                "runner",
                "caller.cob",
                "sub.cob",
            ],
            30,
        )
        if status != "ok":
            if "syntax error" in message.lower() and "sub.cob:" in message:
                result["checks"]["suffix_only"] = False
            return {**result, "state": "compile_" + status, "message": message}
        result["compiled"] = True
        for number, case in enumerate(fixtures, 1):
            status, output = sandbox(work, ["./runner", str(number)], 5)
            if status == "ok":
                status = (
                    "pass"
                    if matches(output, case["expected"], decl, count)
                    else "mismatch"
                )
            result["cases"].append({"case_id": case["case_id"], "state": status})
    result["passed"] = all(case["state"] == "pass" for case in result["cases"])
    result["state"] = "pass" if result["passed"] else "failed_cases"
    return result


def rows(path):
    with path.open(encoding="utf-8") as file:
        return [json.loads(line) for line in file]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--split", required=True, choices=["dev", "finale"])
    parser.add_argument("--generazioni", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists():
        parser.error("Il file di uscita esiste già")
    if args.split == "dev":
        data = ROOT / "dati/preparazione"
        prompts = [
            (r["task_id"], r["messages"][0]["content"])
            for r in rows(data / "v2/dev.jsonl")
        ]
        fixtures = rows(data / "casi-sviluppo-v2.jsonl")
    else:
        data = ROOT / "dati/test-finale/v2"
        prompts = [(r["task_id"], r["prompt"]) for r in rows(data / "prompt.jsonl")]
        fixtures = rows(data / "casi-nascosti.jsonl")
    outputs = rows(args.generazioni)
    answers = {r["task_id"]: r["completion"] for r in outputs}
    ids = {task for task, _ in prompts}
    if (
        len(answers) != len(outputs)
        or answers.keys() - ids
        or any(not isinstance(s, str) for s in answers.values())
    ):
        parser.error("Generazioni duplicate, estranee allo split o di formato errato")
    results = []
    for (task, prompt), fixture in zip(prompts, fixtures, strict=True):
        if task != fixture["task_id"]:
            raise ValueError("Ordine dei casi disallineato")
        results.append(score(task, prompt, fixture["cases"], answers.get(task)))
    report = dict(
        split=args.split,
        scorer_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        generations_sha256=hashlib.sha256(args.generazioni.read_bytes()).hexdigest(),
        received=len(answers),
        compiler=subprocess.check_output(["cobc", "-V"], text=True).splitlines()[0],
        total=len(results),
        passed=sum(r["passed"] for r in results),
        compiled=sum(r["compiled"] for r in results),
        prompts_all_checks=sum(all(r["checks"].values()) for r in results),
        checks_passed=sum(sum(r["checks"].values()) for r in results),
        checks_total=len(CHECKS) * len(results),
        exercises=results,
    )
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("x", encoding="utf-8") as file:
        print(json.dumps(report, indent=2), file=file)
    print(json.dumps({k: v for k, v in report.items() if k != "exercises"}))


if __name__ == "__main__":
    main()
