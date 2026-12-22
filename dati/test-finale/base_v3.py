"""Task builder for final test V3.

Each task states its rules once in English, once in COBOL and once in Python.
Hidden cases start from hand-picked edge cases. Seeded random inputs fill the
rest, and their expected results come from the Python function only. The review
of the draft replaced some of these cases with those in casi_revisione_v3.jsonl.
"""

import json
import random
import re
from collections import Counter
from pathlib import Path
from textwrap import dedent, indent

from coboleval_format import build_skeleton
from valuta_cobol import interface, trivial_passes

CASES = 12
# Extra random cases compare the COBOL solution with the Python function. They
# are not part of the test.
EXTRA = 60
# At most 40% of the cases of a task may be passed by a trivial program.
TRIVIAL_LIMIT = 4
INTRO = (
    "Complete the following GnuCOBOL subprogram. Fill in the WORKING-STORAGE "
    "SECTION and the PROCEDURE DIVISION, store the answer in RESULT, and end with "
    "GOBACK and END PROGRAM. Return only the missing COBOL lines."
)
# Kinds of logic in training V3.3. Every other kind counts as new.
TRAINED = {
    "straight-line", "conditional", "single loop", "nested loops",
    "multiple loops", "binary search", "window aggregation", "two pointers",
    "sorting and selection", "state machine", "stack or queue",
    "dynamic programming", "simulation", "grid traversal", "greedy allocation",
}
SHORT = {
    "A": "OCCURS 12 TIMES PIC S9(6)",
    "n": "PIC 9(2)",
    "i": "PIC S9(6)",
    "t": "PIC X(24)",
}
NUMBER = "PIC S9(9)"
TABLE = "OCCURS 12 TIMES PIC S9(9)"
TEXT = "PIC X(24)"
TASKS = []
# Cases chosen by the reviewer, removed from here as the tasks use them.
REVIEWED = {
    row["replace_case_id"]: row
    for row in map(
        json.loads,
        (Path(__file__).parent / "casi_revisione_v3.jsonl").read_text("utf-8").splitlines(),
    )
}


class Source(random.Random):
    """Random inputs. With tail on, tables and text continue past COUNT."""

    tail = True

    def table(self, size, low, high, room=12):
        extra = self.randint(0, min(2, room - size)) if self.tail else 0
        return [self.randint(low, high) for _ in range(size + extra)]

    def text(self, size, alphabet, room=24):
        extra = self.randint(0, min(3, room - size)) if self.tail else 0
        return "".join(self.choice(alphabet) for _ in range(size + extra))


def storage(spec):
    """Turn "I,J:99 T*12:S9(9)" into WORKING-STORAGE lines."""
    lines = []
    for entry in spec.split():
        names, picture = entry.split(":")
        for name in names.split(","):
            name, _, size = name.partition("*")
            if size:
                lines += [
                    f"       01 WS-{name}-TABLE.",
                    f"           05 WS-{name} PIC {picture} OCCURS {size} TIMES.",
                ]
            else:
                lines.append(f"       01 WS-{name} PIC {picture}.")
    return lines


def shown(value, decl):
    """Quote text only: decimal results are stored as strings."""
    return f'"{value}"' if "PIC X" in decl else str(value)


def select(oracle, make, edges, names, decl, count, rng):
    """Choose distinct cases that no trivial program passes too often."""
    chosen, seen, frequency = [], set(), Counter()

    def offer(values, limit):
        expected = oracle(*values)
        key, answer = repr(values), repr(expected)
        if key in seen or frequency[answer] >= limit:
            return False
        cases = [
            {"inputs": dict(zip(names, v, strict=True)), "expected": e}
            for v, e in [*chosen, (values, expected)]
        ]
        if trivial_passes(decl, count, cases) > TRIVIAL_LIMIT:
            return False
        seen.add(key)
        frequency[answer] += 1
        chosen.append((values, expected))
        return True

    for values in edges:
        if not offer(tuple(values), TRIVIAL_LIMIT):
            raise ValueError(f"Repeated edge case or answer: {values}")
    for limit in (2, 3, TRIVIAL_LIMIT):
        for _ in range(3000):
            if len(chosen) >= CASES:
                return chosen, seen
            offer(tuple(make(rng)), limit)
    raise ValueError(f"Only {len(chosen)} cases")


def task(level, name, kind, text, params, result, ws, code, oracle, make, edges=()):
    task_id = "FT3-" + name
    params = [
        {"name": "L-" + key, "decl": SHORT.get(decl, "PIC " + decl)}
        for key, decl in (entry.split(":") for entry in params.split())
    ]
    text = " ".join(text.split())
    spec = {
        "program_id": task_id,
        "entry_point": name.lower().replace("-", "_"),
        "params": params,
        "docstring": [text],
        "result": {"name": "RESULT", "decl": result},
    }
    completion = "\n".join(
        [
            *storage(ws),
            "",
            "       PROCEDURE DIVISION USING LINKED-ITEMS.",
            indent(dedent(code).strip("\n"), " " * 11),
            "           GOBACK.",
            "",
            f"       END PROGRAM {task_id}.",
            "",
        ]
    ).lstrip("\n")
    if any(len(line) > 72 for line in completion.splitlines()):
        raise ValueError(f"Column 72 exceeded: {task_id}")

    rng = Source(task_id)
    decl = result.upper() + "."
    occurs = re.search(r"OCCURS (\d+) TIMES", decl)
    count = int(occurs[1]) if occurs else 0
    try:
        names = [p["name"] for p in params]
        chosen, seen = select(oracle, make, edges, names, decl, count, rng)
    except ValueError as error:
        raise ValueError(f"{task_id}: {error}") from error
    for number in range(1, CASES + 1):
        row = REVIEWED.pop(f"{task_id}-{number:02d}", None)
        if row:
            values = tuple(row["inputs"][name] for name in names)
            if repr(values) in seen or oracle(*values) != row["expected"]:
                raise ValueError(f"Wrong or repeated replacement case: {row}")
            seen.add(repr(values))
            chosen[number - 1] = (values, row["expected"])
    cases = [
        {
            "case_id": f"{task_id}-{number:02d}",
            "inputs": {p["name"]: v for p, v in zip(params, values, strict=True)},
            "expected": expected,
        }
        for number, (values, expected) in enumerate(chosen, 1)
    ]

    more = Source(task_id + "-EXTRA")
    extra = []
    for _ in range(3000):
        values = tuple(make(more))
        if repr(values) not in seen:
            seen.add(repr(values))
            extra.append(
                {
                    "case_id": f"{task_id}-X{len(extra) + 1:02d}",
                    "inputs": dict(zip(names, values, strict=True)),
                    "expected": oracle(*values),
                }
            )
        if len(extra) == EXTRA:
            break

    # Every second task of a level and group gets a worked example.
    group = "trained" if kind in TRAINED else "new"
    position = sum(t["level"] == level and t["logic_group"] == group for t in TASKS)
    if position % 2 == 0:
        rng.tail = False
        while True:
            values = tuple(make(rng))
            answer = oracle(*values)
            empty = answer in (0, "", -1) or (isinstance(answer, list) and not any(answer))
            if repr(values) not in seen and not empty:
                break
        call = ", ".join(repr(v) for v in values)
        spec["docstring"] += [f">>> {spec['entry_point']}({call})", shown(answer, decl)]

    skeleton = build_skeleton(spec)
    prompt = f"{INTRO}\n\n```cobol\n{skeleton}\n```"
    if interface(prompt)[2:] != (decl, count) and count:
        raise ValueError(f"Unexpected RESULT declaration: {task_id}")
    trivial = trivial_passes(decl, count, cases)
    if trivial > TRIVIAL_LIMIT:
        raise ValueError(f"{task_id}: a trivial program passes {trivial} cases")
    TASKS.append(
        {
            "task_id": task_id,
            "level": level,
            "logic_category": kind,
            "logic_group": group,
            "worked_example": len(spec["docstring"]) > 1,
            "entry_point": spec["entry_point"],
            "description": text,
            "prompt": prompt,
            "skeleton": skeleton,
            "params": params,
            "result": spec["result"],
            "completion": completion,
            "cases": cases,
            "extra_cases": extra,
            "trivial_passed": trivial,
        }
    )
