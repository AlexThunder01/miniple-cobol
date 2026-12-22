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

from verifica_progetto import DEV, DEV_CASES, ROOT, TEST, TEST_V3

CHECKS = ("suffix_only", "procedure_signature", "return_instruction", "end_program_id")
STEPS = ("format", "compiles", "runs", "reacts_to_input", "beats_trivial", "passed")
# Fields of the label file that group the results.
VIEWS = {
    "logic_category": ("logic_category",),
    "level": ("level",),
    "logic_group": ("logic_group",),
    "level_and_logic_group": ("level", "logic_group"),
    "family_id": ("family_id",),
}
# Settings recorded with each answer. Compared models must share them.
GENERATION_FIELDS = (
    "prompts_sha256",
    "device",
    "torch",
    "max_new_tokens",
    "decoding",
    "dtype",
    "generator_sha256",
    "chat_sha256",
    "miniple_revision",
    "stopping",
    "few_shot",
    "few_shot_format",
)
LABELS = ROOT / "dati/preparazione/etichette-valutazione.jsonl"
# Prompts, cases, label file, and the split name that the labels use.
SPLITS = {
    "dev": (DEV / "dev.jsonl", DEV / "casi.jsonl", LABELS, "dev"),
    "dev-v2.2": (DEV / "dev.jsonl", DEV_CASES / "casi.jsonl", LABELS, "dev"),
    "finale": (TEST / "prompt.jsonl", TEST / "casi-nascosti.jsonl", LABELS, "finale"),
    "finale-v3": (
        TEST_V3 / "prompt.jsonl",
        TEST_V3 / "casi-nascosti.jsonl",
        TEST_V3 / "etichette.jsonl",
        "finale-v3",
    ),
}
SAVED_OUTPUT = 2000
# Largest accepted error for floating-point results.
TOLERANCE = Decimal("0.001")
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


def normalized(output, decl, count):
    """Return the output in the form the scorer compares, or None if invalid."""
    lines = output.splitlines()
    try:
        if count:
            values = tuple(int(v) for v in lines)
            return values if len(values) == count else None
        if len(lines) != 1:
            return None
        if "PIC X" in decl:
            return lines[0].rstrip(" ")
        value = Decimal(lines[0].strip())
        return value if value.is_finite() else None
    except (InvalidOperation, ValueError):
        return None


def matches(output, expected, decl, count):
    value = normalized(output, decl, count)
    if value is None:
        return False
    if count:
        return list(value) == expected + [0] * (count - len(expected))
    if "PIC X" in decl:
        return value == str(expected).rstrip(" ")
    delta = abs(value - Decimal(str(expected)))
    return delta < TOLERANCE if "COMP-2" in decl else delta == 0


def varies(outputs, decl, count):
    """Tell whether at least two valid outputs differ under the scoring rules."""
    values = {normalized(output, decl, count) for output in outputs} - {None}
    if "COMP-2" in decl and values:
        return max(values) - min(values) >= TOLERANCE
    return len(values) > 1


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


def measure(result, trivial, total, decl, count):
    """Derive the steps and the adjusted pass rate from the outcome of one task.

    The baseline-adjusted pass rate is the share of the gap between the best
    trivial program and a perfect solution that the answer closes. It is None,
    for every model, when a trivial program already passes all cases.
    """
    states = [case["state"] for case in result["cases"]]
    # Compare complete outputs. A case that crashed or timed out has none.
    outputs = [case["output"] for case in result["cases"] if "output" in case]
    passed = states.count("pass")
    return dict(
        steps=dict(
            zip(
                STEPS,
                (
                    all(result["checks"].values()),
                    result["compiled"],
                    result["compiled"] and set(states) <= {"pass", "mismatch"},
                    varies(outputs, decl, count),
                    passed > trivial,
                    result["passed"],
                ),
            )
        ),
        cases_passed=passed,
        cases_total=total,
        trivial_passed=trivial,
        adjusted_pass_rate=max(0, passed - trivial) / (total - trivial)
        if total > trivial
        else None,
    )


def mean(values):
    return sum(values) / len(values) if values else None


def summary(results):
    adjusted = [
        r["adjusted_pass_rate"]
        for r in results
        if r["adjusted_pass_rate"] is not None
    ]
    return dict(
        total=len(results),
        steps={step: sum(r["steps"][step] for r in results) for step in STEPS},
        pass_rate=sum(r["passed"] for r in results) / len(results),
        adjusted_pass_rate=mean(adjusted),
        adjusted_tasks=len(adjusted),
        adjusted_excluded=len(results) - len(adjusted),
    )


def grouped_by_label(results, labels):
    """Group the results by each view whose labels cover every task."""
    report = {}
    for view, fields in VIEWS.items():
        groups = defaultdict(list)
        for result in results:
            label = labels.get(result["task_id"], {})
            values = [label.get(field) for field in fields]
            groups[None if None in values else " / ".join(values)].append(result)
        if None not in groups:
            report[view] = {name: groups[name] for name in sorted(groups)}
    return report


def views(results, labels):
    return {
        view: {name: summary(group) for name, group in groups.items()}
        for view, groups in grouped_by_label(results, labels).items()
    }


def score(task, prompt, fixtures, answer):
    _, _, decl, count = interface(prompt)
    result = execute(task, prompt, fixtures, answer)
    trivial = trivial_passes(decl, count, fixtures)
    result.update(measure(result, trivial, len(fixtures), decl, count))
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


def split_labels(split, path):
    return {r["task_id"]: r for r in rows(path) if r["split"] == SPLITS[split][3]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--split", required=True, choices=SPLITS)
    parser.add_argument("--generazioni", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--etichette", type=Path, help="Default: the split's labels")
    args = parser.parse_args()
    if args.out.exists():
        parser.error("The output file already exists")
    prompt_file, case_file, label_file, _ = SPLITS[args.split]
    label_file = args.etichette or label_file
    prompts = [
        (r["task_id"], r["prompt"] if "prompt" in r else r["messages"][0]["content"])
        for r in rows(prompt_file)
    ]
    fixtures = rows(case_file)
    outputs = rows(args.generazioni)
    answers = {r["task_id"]: r["completion"] for r in outputs}
    ids = {task for task, _ in prompts}
    if (
        len(answers) != len(outputs)
        or answers.keys() - ids
        or any(not isinstance(s, str) for s in answers.values())
    ):
        parser.error("Duplicate, out-of-split, or malformed generations")
    # Normally one entry. Several mean that the file mixes settings or checkpoints.
    settings = []
    for row in outputs:
        entry = {k: row.get(k) for k in ("checkpoint_sha256", *GENERATION_FIELDS)}
        if entry not in settings:
            settings.append(entry)
    results = []
    for (task, prompt), fixture in zip(prompts, fixtures, strict=True):
        if task != fixture["task_id"]:
            raise ValueError("Case order does not match prompt order")
        results.append(score(task, prompt, fixture["cases"], answers.get(task)))
    grouped = views(results, split_labels(args.split, label_file))
    overall = summary(results)
    families = grouped.get("family_id")
    if families:
        # Each family counts once, whatever its number of tasks. A family without
        # eligible tasks has no adjusted pass rate and is left out of that mean.
        for metric in ("pass_rate", "adjusted_pass_rate"):
            overall["family_" + metric] = mean(
                [f[metric] for f in families.values() if f[metric] is not None]
            )
    report = dict(
        split=args.split,
        scorer_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        labels_sha256=hashlib.sha256(label_file.read_bytes()).hexdigest(),
        cases_sha256=hashlib.sha256(case_file.read_bytes()).hexdigest(),
        generations_sha256=hashlib.sha256(args.generazioni.read_bytes()).hexdigest(),
        generation=settings,
        received=len(answers),
        compiler=subprocess.check_output(["cobc", "-V"], text=True).splitlines()[0],
        total=len(results),
        passed=sum(r["passed"] for r in results),
        compiled=sum(r["compiled"] for r in results),
        prompts_all_checks=sum(all(r["checks"].values()) for r in results),
        checks_passed=sum(sum(r["checks"].values()) for r in results),
        checks_total=len(CHECKS) * len(results),
        metrics=overall,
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
