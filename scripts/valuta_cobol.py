"""Score raw GnuCOBOL completions in an isolated Linux environment.

Pass@1 is the main metric. The other steps in STEPS show where an answer stops.
Each step is counted on its own, so an answer can compile and still fail the
format checks.
"""

import argparse
import hashlib
import signal
from collections import defaultdict
from decimal import Decimal, InvalidOperation
import json
from pathlib import Path
import re
import subprocess
import tempfile

from verifica_progetto import DEV, ROOT

CHECKS = ("suffix_only", "procedure_signature", "return_instruction", "end_program_id")
STEPS = ("format", "compiles", "runs", "reacts_to_input", "shows_logic", "passed")
# Fields of the label file that group the results.
VIEWS = ("logic_category", "level", "logic_group", "family_id")
LABELS = ROOT / "dati/preparazione/etichette-valutazione.jsonl"
SAVED_OUTPUT = 2000
# Remove escaped COBOL literals and inline comments before matching statements.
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
    # A completion starts with a declaration or the procedure division.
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
    # Reorder the two sections in the frozen prefix. The procedure can have
    # sequence numbers or continue with DIVISION on the next line.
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
    raise ValueError("Missing start of PROCEDURE DIVISION")


def sandbox(work, command, timeout):
    # Expose the toolchain, GnuCOBOL configuration, and the temporary directory.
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
            return "error", error
        data = stdout.read(65537)
        if len(data) > 65536:
            return "error", "Output exceeds the size limit"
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
        raise ValueError(f"Caller exceeds column 72 for {task}")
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


def interface(prompt):
    """Return the skeleton, the record layout, the RESULT declaration and size."""
    skeleton = prompt.split("```cobol\n", 1)[1].rsplit("\n```", 1)[0]
    layout = (
        "       01 LINKED-ITEMS.\n"
        + skeleton.split("       01 LINKED-ITEMS.\n", 1)[1].split("\n\n", 1)[0]
    )
    decl = layout.upper().rsplit("05 RESULT ", 1)[1]
    occurs = re.search(r"OCCURS (\d+) TIMES", decl)
    return skeleton, layout, decl, int(occurs[1]) if occurs else 0


def displayed(value, decl, count):
    """Format a value as the caller would display it from RESULT."""
    if count:
        return "\n".join(str(v) for v in (value + [0] * count)[:count])
    size = re.search(r"PIC X\((\d+)\)", decl)
    # A blank text field still displays one line of spaces.
    return str(value)[: int(size[1])] or " " if size else str(value)


def trivial_passes(decl, count, fixtures):
    """Count the cases passed by the best program without logic.

    Such a program returns one fixed answer or copies one input to RESULT. Only
    whole inputs count: arrays to arrays and single values to single values.
    """
    fixed = [[case["expected"]] * len(fixtures) for case in fixtures]
    copies = [
        [case["inputs"][field] for case in fixtures]
        for field, value in fixtures[0]["inputs"].items()
        if isinstance(value, list) == bool(count)
        and all(field in case["inputs"] for case in fixtures)
    ]
    return max(
        sum(
            matches(displayed(value, decl, count), case["expected"], decl, count)
            for value, case in zip(values, fixtures)
        )
        for values in fixed + copies
    )


def measure(result, trivial, total):
    """Derive the steps and the logic score from the outcome of one task."""
    states = [case["state"] for case in result["cases"]]
    # Compare complete outputs. A case that crashed or timed out has none.
    outputs = {case["output"] for case in result["cases"] if "output" in case}
    passed = states.count("pass")
    return dict(
        steps=dict(
            zip(
                STEPS,
                (
                    all(result["checks"].values()),
                    result["compiled"],
                    result["compiled"] and set(states) <= {"pass", "mismatch"},
                    len(outputs) > 1,
                    passed > trivial,
                    result["passed"],
                ),
            )
        ),
        cases_passed=passed,
        cases_total=total,
        trivial_passed=trivial,
        # A task that a trivial program solves completely cannot show logic.
        logic_score=max(0, passed - trivial) / (total - trivial)
        if total > trivial
        else 0.0,
    )


def summary(results):
    return dict(
        total=len(results),
        steps={step: sum(r["steps"][step] for r in results) for step in STEPS},
        pass_rate=sum(r["passed"] for r in results) / len(results),
        logic_score=sum(r["logic_score"] for r in results) / len(results),
    )


def views(results, labels):
    """Group the results by each label that covers every task."""
    report = {}
    for field in VIEWS:
        groups = defaultdict(list)
        for result in results:
            groups[labels.get(result["task_id"], {}).get(field)].append(result)
        if None not in groups:
            report[field] = {name: summary(groups[name]) for name in sorted(groups)}
    return report


def score(task, prompt, fixtures, answer):
    _, _, decl, count = interface(prompt)
    result = execute(task, prompt, fixtures, answer)
    result.update(measure(result, trivial_passes(decl, count, fixtures), len(fixtures)))
    for case in result["cases"]:
        if len(case.get("output", "")) > SAVED_OUTPUT:
            case.update(output=case["output"][:SAVED_OUTPUT], output_truncated=True)
    return result


def execute(task, prompt, fixtures, answer):
    checks = rubrica(answer or "", task)
    result = dict(task_id=task, checks=checks, compiled=False, passed=False, cases=[])
    if not answer:
        return {**result, "state": "missing"}
    skeleton, layout, decl, count = interface(prompt)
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
            return {**result, "state": "compile_" + status, "message": message[:500]}
        result["compiled"] = True
        for number, case in enumerate(fixtures, 1):
            status, output = sandbox(work, ["./runner", str(number)], 5)
            record = {"case_id": case["case_id"], "state": status}
            if status == "ok":
                record["state"] = (
                    "pass"
                    if matches(output, case["expected"], decl, count)
                    else "mismatch"
                )
                record["output"] = output
            elif output:
                record["message"] = output[:500]
            result["cases"].append(record)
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
    parser.add_argument("--etichette", type=Path, default=LABELS)
    args = parser.parse_args()
    if args.out.exists():
        parser.error("The output file already exists")
    if args.split == "dev":
        data = DEV
        prompts = [
            (r["task_id"], r["messages"][0]["content"])
            for r in rows(data / "dev.jsonl")
        ]
        fixtures = rows(data / "casi.jsonl")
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
        parser.error("Duplicate, out-of-split, or malformed generations")
    results = []
    for (task, prompt), fixture in zip(prompts, fixtures, strict=True):
        if task != fixture["task_id"]:
            raise ValueError("Case order does not match prompt order")
        results.append(score(task, prompt, fixture["cases"], answers.get(task)))
    labels = {r["task_id"]: r for r in rows(args.etichette) if r["split"] == args.split}
    grouped = views(results, labels)
    overall = summary(results)
    families = grouped.get("family_id")
    if families:
        # Each family counts once, whatever its number of tasks.
        for metric in ("pass_rate", "logic_score"):
            overall["family_" + metric] = sum(
                family[metric] for family in families.values()
            ) / len(families)
    report = dict(
        split=args.split,
        scorer_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        labels_sha256=hashlib.sha256(args.etichette.read_bytes()).hexdigest(),
        generations_sha256=hashlib.sha256(args.generazioni.read_bytes()).hexdigest(),
        received=len(answers),
        compiler=subprocess.check_output(["cobc", "-V"], text=True).splitlines()[0],
        total=len(results),
        passed=sum(r["passed"] for r in results),
        compiled=sum(r["compiled"] for r in results),
        prompts_all_checks=sum(all(r["checks"].values()) for r in results),
        checks_passed=sum(sum(r["checks"].values()) for r in results),
        checks_total=len(CHECKS) * len(results),
        metrics=overall,
        trivial_solves_all=sum(r["trivial_passed"] == r["cases_total"] for r in results),
        views=grouped,
        exercises=results,
    )
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("x", encoding="utf-8") as file:
        print(json.dumps(report, indent=2), file=file)
    print(
        json.dumps({k: v for k, v in report.items() if k not in ("exercises", "views")})
    )


if __name__ == "__main__":
    main()
