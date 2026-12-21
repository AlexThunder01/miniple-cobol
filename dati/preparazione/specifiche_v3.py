"""COBOL specifications and independent fixture oracles for the V3 expansion."""

import random
from dataclasses import dataclass
from itertools import groupby


@dataclass
class Exercise:
    family: str
    domain: str
    rule: str
    fields: list
    result: str
    storage: list
    code: list
    cases: list


def cases_for(samples, oracle):
    return [(inputs, oracle(inputs)) for inputs in samples]


SCALAR = "PIC S9(6)"
INDEX = "PIC 9(2)"
CAP = 12
ARRAY = f"OCCURS {CAP} TIMES {SCALAR}"


def scalar_exercises(rng):
    # All operations share the same interface, so the prompt selects the rule.
    fields = [(f"L-{name}", SCALAR) for name in ("A", "B", "C", "EDGE")]
    measures = [
        ("net", "A minus B minus C", "L-A - L-B - L-C", lambda a, b, c: a - b - c),
        (
            "adjusted-product",
            "A times B plus C",
            "L-A * L-B + L-C",
            lambda a, b, c: a * b + c,
        ),
        (
            "spread",
            "the largest of A, B and C minus the smallest",
            "FUNCTION MAX(L-A L-B L-C)\n               - FUNCTION MIN(L-A L-B L-C)",
            lambda a, b, c: max(a, b, c) - min(a, b, c),
        ),
        (
            "deviation",
            "the sum of the distances from A to B and from A to C",
            "FUNCTION ABS(L-A - L-B)\n               + FUNCTION ABS(L-A - L-C)",
            lambda a, b, c: abs(a - b) + abs(a - c),
        ),
        (
            "middle",
            "the middle value of A, B and C (retain ties)",
            "L-A + L-B + L-C\n               - FUNCTION MAX(L-A L-B L-C)\n               - FUNCTION MIN(L-A L-B L-C)",
            lambda a, b, c: sorted((a, b, c))[1],
        ),
    ]
    outputs = [
        ("flag", "1", 1, "Return 1 if it qualifies and 0 otherwise."),
        (
            "value",
            "WS-M",
            None,
            "Return the measurement if it qualifies and 0 otherwise.",
        ),
        ("edge", "L-EDGE", "edge", "Return the edge if it qualifies and 0 otherwise."),
        (
            "sign",
            "FUNCTION SIGN(WS-M)",
            "sign",
            "Return the sign of the measurement if it qualifies and 0 otherwise.",
        ),
    ]
    comparisons = [
        (">", "above"),
        (">=", "at or above"),
        ("<", "below"),
        ("<=", "at or below"),
    ]
    for name, description, expr, measure in measures:
        for output, value, kind, output_doc in outputs:
            for op, direction in comparisons:
                samples = []
                for a, b, c in [
                    (-8, -8, 4),
                    (0, 0, 0),
                    (12, -1, 21),
                    (9, 3, 5),
                    (1, 7, 42),
                ]:
                    m = measure(a, b, c)
                    for edge in (m - 1, m, m + 1):
                        samples.append(
                            dict(zip(("L-A", "L-B", "L-C", "L-EDGE"), (a, b, c, edge)))
                        )

                def expected(row, measure=measure, op=op, kind=kind):
                    a, b, c, edge = row.values()
                    m = measure(a, b, c)
                    qualified = compare(m, edge, op)
                    result = {1: 1, None: m, "edge": edge, "sign": (m > 0) - (m < 0)}[
                        kind
                    ]
                    return result if qualified else 0

                yield Exercise(
                    f"scalar-{name}-{output}",
                    "conditional arithmetic",
                    f"The measurement is {description}. It qualifies when it is {direction} EDGE. {output_doc} "
                    "A, B and C are signed integers in -50..50 and EDGE is in -3000..3000.",
                    fields,
                    SCALAR,
                    [f"01 WS-M {SCALAR}."],
                    [
                        f"COMPUTE WS-M = {expr}",
                        "MOVE 0 TO RESULT",
                        f"IF WS-M {op} L-EDGE",
                        f"    COMPUTE RESULT = {value}",
                        "END-IF",
                    ],
                    cases_for(samples, expected),
                )


def streams(rng):
    # Two measurements per position give independent variation within a case.
    count = "L-COUNT"
    fields = [
        ("L-READINGS", ARRAY),
        ("L-BASELINES", ARRAY),
        (count, INDEX),
        ("L-LIMIT", SCALAR),
    ]
    docs = (
        "Use the first COUNT entries (0..12) of each table. Readings and baselines are "
        "integers in -50..50. LIMIT is in 1..50."
    )
    metrics = [
        (
            "excess",
            "reading minus baseline",
            "L-READINGS(WS-I) - L-BASELINES(WS-I)",
            lambda r, b: r - b,
        ),
        (
            "gap",
            "absolute difference between reading and baseline",
            "FUNCTION ABS(L-READINGS(WS-I) - L-BASELINES(WS-I))",
            lambda r, b: abs(r - b),
        ),
        (
            "sum",
            "sum of reading and baseline",
            "L-READINGS(WS-I) + L-BASELINES(WS-I)",
            lambda r, b: r + b,
        ),
        (
            "larger",
            "larger of reading and baseline",
            "FUNCTION MAX(L-READINGS(WS-I) L-BASELINES(WS-I))",
            max,
        ),
        (
            "smaller",
            "smaller of reading and baseline",
            "FUNCTION MIN(L-READINGS(WS-I) L-BASELINES(WS-I))",
            min,
        ),
    ]
    stats = [
        (
            "transitions",
            "the number of times qualification changes between adjacent entries",
            [
                "IF WS-I > 1 AND WS-OK NOT = WS-PREV",
                "    ADD 1 TO RESULT",
                "END-IF",
                "MOVE WS-OK TO WS-PREV",
            ],
            lambda keep, a: sum(x != y for x, y in zip(keep, keep[1:])),
        ),
        (
            "runs",
            "the number of nonempty runs of neighboring qualifying entries",
            [
                "IF WS-OK = 1 AND WS-PREV = 0",
                "    ADD 1 TO RESULT",
                "END-IF",
                "MOVE WS-OK TO WS-PREV",
            ],
            lambda keep, a: sum(flag for flag, _ in groupby(keep)),
        ),
        (
            "signed-total",
            "the sum of the original readings at qualifying entries",
            ["IF WS-OK = 1", "    ADD L-READINGS(WS-I) TO RESULT", "END-IF"],
            lambda keep, a: sum(r for r, k in zip(a, keep) if k),
        ),
        (
            "first-end",
            "the last position of the first qualifying run, or 0 if no entry qualifies",
            [
                "IF WS-OK = 1",
                "    MOVE WS-I TO RESULT",
                "ELSE",
                "    IF RESULT > 0",
                "        EXIT PERFORM",
                "    END-IF",
                "END-IF",
            ],
            lambda keep, a: (
                next(
                    (i - 1 for i in range(1, len(keep)) if keep[i - 1] and not keep[i]),
                    len(keep) - 1,
                )
                + 1
                if any(keep)
                else 0
            ),
        ),
        (
            "index-total",
            "the sum of the 1-based positions of qualifying entries",
            ["IF WS-OK = 1", "    ADD WS-I TO RESULT", "END-IF"],
            lambda keep, a: sum(i for i, k in enumerate(keep, 1) if k),
        ),
        (
            "prefix-score",
            "the greatest prefix score, including the empty prefix with score 0. "
            "Each qualifying entry adds 2; each other entry subtracts 1",
            [
                "IF WS-OK = 1",
                "    ADD 2 TO WS-SCORE",
                "ELSE",
                "    SUBTRACT 1 FROM WS-SCORE",
                "END-IF",
                "COMPUTE RESULT = FUNCTION MAX(RESULT WS-SCORE)",
            ],
            lambda keep, a: max(
                [0]
                + [
                    sum(2 if k else -1 for k in keep[:i])
                    for i in range(1, len(keep) + 1)
                ]
            ),
        ),
        (
            "compact",
            "a table of the original readings at qualifying positions, in input order. "
            "Pad the unused entries with zero",
            [
                "IF WS-OK = 1",
                "    ADD 1 TO WS-POS",
                "    MOVE L-READINGS(WS-I) TO RESULT(WS-POS)",
                "END-IF",
            ],
            lambda keep, a: [r for r, k in zip(a, keep) if k],
        ),
    ]
    conditions = [
        (">", "above"),
        (">=", "at or above"),
        ("<", "below"),
        ("<=", "at or below"),
    ]
    inputs = []
    for a, b, lim in [
        ([], [], 3),
        ([3], [0], 3),
        ([5, 5, 0, 9, 10], [2, 4, 0, 9, 9], 3),
        ([1, 2, 3, 7, 9], [0, 0, 0, 0, -1], 3),
        ([-6, 0, 6, 6], [1, -3, 3, 3], 3),
        ([6] * 12, [2] * 12, 4),
        ([9, -7, 8, 2], [-2, 4, 7, 1], 1),
    ]:
        inputs.append(
            {"L-READINGS": a, "L-BASELINES": b, count: len(a), "L-LIMIT": lim}
        )
    for n in (1, 3, 5, 7, 9, 12):
        inputs.append(
            {
                "L-READINGS": [rng.randint(-15, 15) for _ in range(n)],
                "L-BASELINES": [rng.randint(-10, 10) for _ in range(n)],
                count: n,
                "L-LIMIT": rng.randint(2, 8),
            }
        )
    for metric, measure_doc, expr, measure in metrics:
        for stat, stat_doc, steps, calc in stats:
            for op, direction in conditions:

                def expected(row, measure=measure, op=op, calc=calc):
                    a, b, _, lim = row.values()
                    values = [measure(x, y) for x, y in zip(a, b)]
                    keep = [compare(v, lim, op) for v in values]
                    return calc(keep, a)

                output = ARRAY if stat == "compact" else SCALAR
                init = ["MOVE 0 TO RESULT"] if output == SCALAR else []
                storage = [f"01 WS-I {INDEX}.", f"01 WS-M {SCALAR}.", "01 WS-OK PIC 9."]
                state = []
                if stat in ("transitions", "runs"):
                    storage.append("01 WS-PREV PIC 9.")
                    state.append("MOVE 0 TO WS-PREV")
                if stat == "prefix-score":
                    storage.append(f"01 WS-SCORE {SCALAR}.")
                    state.append("MOVE 0 TO WS-SCORE")
                if stat == "compact":
                    storage.append(f"01 WS-POS {INDEX}.")
                    state.extend(
                        [
                            "MOVE 0 TO WS-POS",
                            "PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 12",
                            "    MOVE 0 TO RESULT(WS-I)",
                            "END-PERFORM",
                        ]
                    )
                yield Exercise(
                    f"reading-{metric}-{stat}",
                    "paired readings",
                    f"{docs} For each entry compute the {measure_doc}. The entry qualifies if "
                    f"this value is {direction} LIMIT. Return {stat_doc}.",
                    fields,
                    output,
                    storage,
                    [
                        *init,
                        *state,
                        f"PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > {count}",
                        f"    COMPUTE WS-M = {expr}",
                        "    MOVE 0 TO WS-OK",
                        f"    IF WS-M {op} L-LIMIT",
                        "        MOVE 1 TO WS-OK",
                        "    END-IF",
                        *("    " + s for s in steps),
                        "END-PERFORM",
                    ],
                    cases_for(inputs, expected),
                )


def text_exercises(rng):
    groups = [
        (
            "vowels",
            "uppercase vowels A, E, I, O and U",
            "AEIOU",
            "WS-C = 'A' OR 'E' OR 'I' OR 'O' OR 'U'",
        ),
        (
            "markers",
            "the punctuation characters :, / or #",
            ":/#",
            "WS-C = ':' OR '/' OR '#'",
        ),
        ("binary", "the digits 0 and 1", "01", "WS-C = '0' OR '1'"),
        ("horizontal", "spaces and underscores", " _", "WS-C = SPACE OR '_'"),
    ]
    samples = [
        "",
        "A",
        "A:0_",
        "  _A1# ",
        "UOIEA",
        "zzzzz",
        ":/##X//___",
        "A2E3I4O5U",
        "aAaaaa",
        "a0b1c2",
        "000111",
        "#",
        "a/A:D 1",
        "A0_:ZA1/_IE# A12",
        "//aa/:",
        "AA___A",
    ]
    alphabet = "A_EIOU0z12/#: Y"
    samples.extend("".join(rng.choices(alphabet, k=n)) for n in (5, 8, 12, 16, 24))
    for label, doc, characters, condition in groups:
        for operation in (
            "redact",
            "compact",
            "reverse-selected",
            "streaks",
            "boundary",
            "mask",
        ):
            for keep, replacement in (
                (True, "*"),
                (False, "*"),
                (True, "."),
                (False, "."),
            ):
                matching = "matching" if keep else "nonmatching"
                # Transforms with no replacement have two distinct policies.
                if operation not in {"redact", "compact"} and replacement == ".":
                    continue

                def expected(
                    row,
                    characters=characters,
                    keep=keep,
                    operation=operation,
                    replacement=replacement,
                ):
                    text = row["L-TEXT"][: row["L-COUNT"]]
                    flags = [(c in characters) == keep for c in text]
                    if operation == "redact":
                        return "".join(
                            replacement if selected else c
                            for c, selected in zip(text, flags)
                        )
                    if operation == "compact":
                        return "".join(
                            c for c, selected in zip(text, flags) if selected
                        ) + (replacement if any(flags) else "")
                    if operation == "reverse-selected":
                        return "".join(
                            reversed(
                                [c for selected, c in zip(flags, text) if selected]
                            )
                        )
                    if operation == "streaks":
                        return sum(f for f, _ in groupby(flags))
                    if operation == "boundary":
                        return sum(a != b for a, b in zip(flags, flags[1:]))
                    return "".join("Y" if flag else "N" for flag in flags)

                if operation == "redact":
                    rule = f"Replace every {matching} character by {replacement} and leave the other characters in place."
                    work = [
                        f"IF WS-OK = {int(keep)}",
                        f"    MOVE '{replacement}' TO RESULT(WS-I:1)",
                        "ELSE",
                        "    MOVE WS-C TO RESULT(WS-I:1)",
                        "END-IF",
                    ]
                elif operation in ("compact", "reverse-selected"):
                    rule = f"Copy only {matching} characters in {'input order' if operation == 'compact' else 'reverse order'}."
                    work = [
                        f"IF WS-OK = {int(keep)}",
                        "    ADD 1 TO WS-POS",
                        "    MOVE WS-C TO RESULT(WS-POS:1)",
                        "END-IF",
                    ]
                    if operation == "compact":
                        rule += f" Append {replacement} if at least one character was copied."
                elif operation == "streaks":
                    rule = f"Return the number of maximal runs of consecutive {matching} characters."
                    work = [
                        f"IF WS-OK = {int(keep)} AND WS-PREV NOT = WS-OK",
                        "    ADD 1 TO RESULT",
                        "END-IF",
                        "MOVE WS-OK TO WS-PREV",
                    ]
                elif operation == "boundary":
                    rule = "Count boundaries where neighboring characters have different matching status."
                    # Both matching polarities give the same task here.
                    if not keep:
                        continue
                    work = [
                        "IF WS-I > 1 AND WS-PREV NOT = WS-OK",
                        "    ADD 1 TO RESULT",
                        "END-IF",
                        "MOVE WS-OK TO WS-PREV",
                    ]
                else:
                    rule = f"Write Y for each {matching} character and N for every other character."
                    work = [
                        f"IF WS-OK = {int(keep)}",
                        "    MOVE 'Y' TO RESULT(WS-I:1)",
                        "ELSE",
                        "    MOVE 'N' TO RESULT(WS-I:1)",
                        "END-IF",
                    ]
                numeric = operation in {"streaks", "boundary"}
                storage = ["01 WS-C PIC X.", "01 WS-OK PIC 9.", f"01 WS-I {INDEX}."]
                prologue = ["MOVE 0 TO RESULT" if numeric else "MOVE SPACES TO RESULT"]
                if operation in ("compact", "reverse-selected"):
                    storage.append(f"01 WS-POS {INDEX}.")
                    prologue.append("MOVE 0 TO WS-POS")
                if numeric:
                    storage.append("01 WS-PREV PIC 9.")
                    prologue.append(f"MOVE {1 - int(keep)} TO WS-PREV")
                start = (
                    "L-COUNT BY -1 UNTIL WS-I < 1"
                    if operation == "reverse-selected"
                    else "1 BY 1 UNTIL WS-I > L-COUNT"
                )
                if operation == "reverse-selected":
                    storage[2] = "01 WS-I PIC S9(2)."
                tail = (
                    [
                        "IF WS-POS > 0",
                        "    ADD 1 TO WS-POS",
                        f"    MOVE '{replacement}' TO RESULT(WS-POS:1)",
                        "END-IF",
                    ]
                    if operation == "compact"
                    else []
                )
                yield Exercise(
                    f"text-{label}-{operation}",
                    "text processing",
                    f"Read exactly the first COUNT characters of TEXT, where COUNT is 0..24. "
                    f"A character matches if it belongs to {doc}. Spaces inside COUNT are data. {rule} "
                    + ("" if numeric else "Pad the rest of RESULT with spaces."),
                    [("L-TEXT", "PIC X(24)"), ("L-COUNT", INDEX)],
                    SCALAR if numeric else "PIC X(25)",
                    storage,
                    [
                        *prologue,
                        f"PERFORM VARYING WS-I FROM {start}",
                        "    MOVE L-TEXT(WS-I:1) TO WS-C",
                        "    MOVE 0 TO WS-OK",
                        f"    IF {condition}",
                        "        MOVE 1 TO WS-OK",
                        "    END-IF",
                        *("    " + s for s in work),
                        "END-PERFORM",
                        *tail,
                    ],
                    cases_for(
                        [{"L-TEXT": x, "L-COUNT": len(x)} for x in samples], expected
                    ),
                )


def pair_exercises(rng):
    fields = [
        ("L-SUPPLY", ARRAY),
        ("L-DEMAND", ARRAY),
        ("L-SIZE-A", INDEX),
        ("L-SIZE-B", INDEX),
        ("L-LIMIT", SCALAR),
    ]
    docs = (
        "Use the first SIZE-A supplies and the first SIZE-B demands "
        "(both sizes in 0..12). Values are signed integers in -50..50. LIMIT is 1..50."
    )
    metrics = [
        (
            "sum",
            "supply plus demand",
            "L-SUPPLY(WS-I) + L-DEMAND(WS-J)",
            lambda a, b: a + b,
        ),
        (
            "gap",
            "supply minus demand",
            "L-SUPPLY(WS-I) - L-DEMAND(WS-J)",
            lambda a, b: a - b,
        ),
        (
            "inverse-gap",
            "demand minus supply",
            "L-DEMAND(WS-J) - L-SUPPLY(WS-I)",
            lambda a, b: b - a,
        ),
        (
            "distance",
            "absolute difference of supply and demand",
            "FUNCTION ABS(L-SUPPLY(WS-I) - L-DEMAND(WS-J))",
            lambda a, b: abs(a - b),
        ),
        (
            "product",
            "supply times demand",
            "L-SUPPLY(WS-I) * L-DEMAND(WS-J)",
            lambda a, b: a * b,
        ),
        (
            "min",
            "the smaller of supply and demand",
            "FUNCTION MIN(L-SUPPLY(WS-I) L-DEMAND(WS-J))",
            min,
        ),
    ]
    outputs = [
        (
            "pair-count",
            "Count all qualifying pairs.",
            "ADD 1 TO RESULT",
            [],
            lambda matches: sum(map(len, matches)),
        ),
        (
            "supply-unique",
            "Count supply entries with exactly one qualifying demand.",
            "ADD 1 TO WS-HITS",
            ["IF WS-HITS = 1", "    ADD 1 TO RESULT", "END-IF"],
            lambda matches: sum(len(m) == 1 for m in matches),
        ),
        (
            "supply-no-match",
            "Sum the values of the supply entries with no qualifying demand.",
            "ADD 1 TO WS-HITS",
            ["IF WS-HITS = 0", "    ADD L-SUPPLY(WS-I) TO RESULT", "END-IF"],
            lambda matches: None,
        ),
        (
            "max-hits",
            "Return the greatest number of qualifying demands for any one supply. "
            "Return zero when there is no supply.",
            "ADD 1 TO WS-HITS",
            ["COMPUTE RESULT = FUNCTION MAX(RESULT WS-HITS)"],
            lambda matches: max(map(len, matches), default=0),
        ),
        (
            "supply-all",
            "Count supplies for which every demand qualifies. With no demands, count all supplies.",
            "ADD 1 TO WS-HITS",
            ["IF WS-HITS = L-SIZE-B", "    ADD 1 TO RESULT", "END-IF"],
            lambda matches: None,
        ),
    ]
    samples = [
        ([], [], 3),
        ([3], [], 3),
        ([], [3], 3),
        ([3], [0], 3),
        ([3, 5, 0], [0, 2, 3], 3),
        ([2, 3, 4], [1, 2], 3),
        ([-3, 1, 6], [-1, 0, 2, 3], 3),
        ([3] * 12, [1, 3] * 6, 3),
        ([9, 3, 7, 3, 1], [9, 9, 0, 2, -1], 1),
    ]
    samples += [
        (
            [rng.randint(-12, 12) for _ in range(i)],
            [rng.randint(-10, 10) for _ in range(j)],
            rng.randint(1, 8),
        )
        for i, j in [(1, 4), (9, 2), (4, 1), (3, 7), (12, 12), (2, 5)]
    ]
    inputs = [
        dict(
            zip(
                ("L-SUPPLY", "L-DEMAND", "L-SIZE-A", "L-SIZE-B", "L-LIMIT"),
                (a, b, len(a), len(b), lim),
            )
        )
        for a, b, lim in samples
    ]
    for metric, measure_doc, expr, measure in metrics:
        for output, output_doc, inner, finish, calc in outputs:
            for op, direction in (
                (">", "above"),
                (">=", "at or above"),
                ("<", "below"),
                ("<=", "at or below"),
            ):

                def expected(row, measure=measure, op=op, output=output, calc=calc):
                    a, b, _, _, lim = row.values()
                    matches = [
                        [v for v in b if compare(measure(x, v), lim, op)] for x in a
                    ]
                    if output == "supply-no-match":
                        return sum(x for x, m in zip(a, matches) if not m)
                    if output == "supply-all":
                        return sum(len(m) == len(b) for m in matches)
                    return calc(matches)

                yield Exercise(
                    f"pair-{metric}-{output}",
                    "cross table matching",
                    f"{docs} For every supply-demand pair compute {measure_doc}. It qualifies "
                    f"when that value is {direction} LIMIT. {output_doc}",
                    fields,
                    SCALAR,
                    [
                        f"01 WS-I {INDEX}.",
                        f"01 WS-J {INDEX}.",
                        f"01 WS-M {SCALAR}.",
                        f"01 WS-HITS {INDEX}.",
                    ],
                    [
                        "MOVE 0 TO RESULT",
                        "PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-SIZE-A",
                        "    MOVE 0 TO WS-HITS",
                        "    PERFORM VARYING WS-J FROM 1 BY 1 UNTIL WS-J > L-SIZE-B",
                        f"        COMPUTE WS-M = {expr}",
                        f"        IF WS-M {op} L-LIMIT",
                        f"            {inner}",
                        "        END-IF",
                        "    END-PERFORM",
                        *("    " + s for s in finish),
                        "END-PERFORM",
                    ],
                    cases_for(inputs, expected),
                )


def compare(value, threshold, op):
    return {
        ">": value > threshold,
        ">=": value >= threshold,
        "<": value < threshold,
        "<=": value <= threshold,
    }[op]


def state_exercises(rng):
    fields = [
        ("L-EVENTS", ARRAY),
        ("L-SIZE", INDEX),
        ("L-START", SCALAR),
        ("L-LIMIT", SCALAR),
    ]
    docs = (
        "Process the first SIZE events in order (0..12), starting with START in 0..10. "
        "Event amounts range from -9 to 9 and LIMIT is in 2..12."
    )
    samples = [
        ([], 3, 3),
        ([3], 0, 3),
        ([-5], 0, 4),
        ([4, -9, 4, 0, 9], 2, 5),
        ([0] * 12, 4, 4),
        ([3, -2, 3, -2, 3, -2], 3, 3),
        ([9] * 6, 0, 3),
        ([-2] * 5, 6, 8),
        ([2, -1, 1, -1, 2, 1], 0, 3),
    ]
    samples += [
        ([rng.randint(-6, 6) for _ in range(n)], rng.randint(0, 7), rng.randint(2, 7))
        for n in (3, 5, 7, 9, 12)
    ]
    inputs = [
        dict(zip(("L-EVENTS", "L-SIZE", "L-START", "L-LIMIT"), (a, len(a), start, lim)))
        for a, start, lim in samples
    ]
    policies = [
        (
            "floor",
            "replace negative balances by zero",
            ["COMPUTE WS-B = FUNCTION MAX(0 WS-B)"],
            lambda b, prev, lim: max(0, b),
        ),
        (
            "ceiling",
            "replace balances above LIMIT by LIMIT",
            ["COMPUTE WS-B = FUNCTION MIN(WS-B L-LIMIT)"],
            lambda b, prev, lim: min(b, lim),
        ),
        (
            "reject-low",
            "ignore withdrawals that would leave a negative balance",
            ["IF WS-B < 0", "    MOVE WS-PREV TO WS-B", "END-IF"],
            lambda b, prev, lim: prev if b < 0 else b,
        ),
        (
            "reject-high",
            "ignore deposits that would leave a balance above LIMIT",
            [
                "IF L-EVENTS(WS-I) > 0 AND WS-B > L-LIMIT",
                "    MOVE WS-PREV TO WS-B",
                "END-IF",
            ],
            lambda b, prev, lim: prev if b > prev and b > lim else b,
        ),
        (
            "charge-low",
            "if the balance after applying an event is negative, subtract one more unit",
            ["IF WS-B < 0", "    SUBTRACT 1 FROM WS-B", "END-IF"],
            lambda b, prev, lim: b - (b < 0),
        ),
        (
            "charge-high",
            "if the balance after applying an event is above LIMIT, subtract one unit",
            ["IF WS-B > L-LIMIT", "    SUBTRACT 1 FROM WS-B", "END-IF"],
            lambda b, prev, lim: b - (b > lim),
        ),
        (
            "reset-high",
            "reset a balance above LIMIT to START",
            ["IF WS-B > L-LIMIT", "    MOVE L-START TO WS-B", "END-IF"],
            None,
        ),
    ]
    for label, doc, code, transform in policies:
        for output in ("final", "max", "min", "unchanged", "amount-changed", "history"):

            def expected(row, transform=transform, output=output):
                values, _, start, lim = row.values()
                history = [start]
                for delta in values:
                    b = history[-1] + delta
                    history.append(
                        transform(b, history[-1], lim)
                        if transform
                        else (start if b > lim else b)
                    )
                return {
                    "final": history[-1],
                    "max": max(history),
                    "min": min(history),
                    "unchanged": sum(a == b for a, b in zip(history, history[1:])),
                    "amount-changed": sum(
                        abs(a - b) for a, b in zip(history, history[1:])
                    ),
                    "history": history[1:],
                }[output]

            specs = {
                "final": ("Return the final balance.", "MOVE WS-B TO RESULT", []),
                "max": (
                    "Return the highest balance including START.",
                    "MOVE L-START TO RESULT",
                    ["COMPUTE RESULT = FUNCTION MAX(RESULT WS-B)"],
                ),
                "min": (
                    "Return the lowest balance including START.",
                    "MOVE L-START TO RESULT",
                    ["COMPUTE RESULT = FUNCTION MIN(RESULT WS-B)"],
                ),
                "unchanged": (
                    "Count steps after which the balance is unchanged.",
                    "MOVE 0 TO RESULT",
                    ["IF WS-B = WS-PREV", "    ADD 1 TO RESULT", "END-IF"],
                ),
                "amount-changed": (
                    "Sum the absolute change in balance across all steps.",
                    "MOVE 0 TO RESULT",
                    ["COMPUTE RESULT = RESULT + FUNCTION ABS(WS-B - WS-PREV)"],
                ),
                "history": (
                    "Return the balance after each event in order. Pad unused entries with zero.",
                    "",
                    ["MOVE WS-B TO RESULT(WS-I)"],
                ),
            }
            output_doc, init, step = specs[output]
            before = ["MOVE L-START TO WS-B"]
            after = []
            if output == "history":
                before += [
                    "PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 12",
                    "    MOVE 0 TO RESULT(WS-I)",
                    "END-PERFORM",
                ]
            elif output == "final":
                after.append(init)
            else:
                before.append(init)
            yield Exercise(
                f"balance-{label}",
                "stateful event processing",
                f"{docs} Add each event amount to the current balance, then {doc}. {output_doc}",
                fields,
                ARRAY if output == "history" else SCALAR,
                [f"01 WS-I {INDEX}.", f"01 WS-B {SCALAR}.", f"01 WS-PREV {SCALAR}."],
                [
                    *before,
                    "PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-SIZE",
                    "    MOVE WS-B TO WS-PREV",
                    "    ADD L-EVENTS(WS-I) TO WS-B",
                    *("    " + s for s in code + step),
                    "END-PERFORM",
                    *after,
                ],
                cases_for(inputs, expected),
            )


def rolling_exercises(rng):
    fields = [
        ("L-SAMPLES", ARRAY),
        ("L-SIZE", INDEX),
        ("L-SPAN", INDEX),
        ("L-LIMIT", SCALAR),
    ]
    docs = (
        "Use the first SIZE samples (0..12, values in -50..50). SPAN is in 1..12. "
        "Use trailing windows of length SPAN. Return zero if no full window fits."
    )
    rules = [
        (
            "spread",
            "the largest minus the smallest value in the window",
            [
                "IF WS-J = WS-I",
                "    MOVE L-SAMPLES(WS-J) TO WS-LO WS-HI",
                "ELSE",
                "    COMPUTE WS-LO = FUNCTION MIN(WS-LO L-SAMPLES(WS-J))",
                "    COMPUTE WS-HI = FUNCTION MAX(WS-HI L-SAMPLES(WS-J))",
                "END-IF",
            ],
            ["COMPUTE WS-M = WS-HI - WS-LO"],
            lambda w: max(w) - min(w),
        ),
        (
            "variation",
            "the sum of absolute changes between adjacent window values",
            [
                "IF WS-J > WS-I",
                "    COMPUTE WS-M = WS-M +",
                "        FUNCTION ABS(L-SAMPLES(WS-J) - L-SAMPLES(WS-J - 1))",
                "END-IF",
            ],
            [],
            lambda w: sum(abs(a - b) for a, b in zip(w, w[1:])),
        ),
        (
            "signed-energy",
            "the sum of squares of positives minus the sum of squares of negatives",
            [
                "COMPUTE WS-A = L-SAMPLES(WS-J) * L-SAMPLES(WS-J)",
                "IF L-SAMPLES(WS-J) < 0",
                "    SUBTRACT WS-A FROM WS-M",
                "ELSE",
                "    ADD WS-A TO WS-M",
                "END-IF",
            ],
            [],
            lambda w: sum((v**2 if v >= 0 else -(v**2)) for v in w),
        ),
        (
            "increases",
            "the number of times a value strictly exceeds its previous neighbor within the window",
            [
                "IF WS-J > WS-I",
                "    IF L-SAMPLES(WS-J) > L-SAMPLES(WS-J - 1)",
                "        ADD 1 TO WS-M",
                "    END-IF",
                "END-IF",
            ],
            [],
            lambda w: sum(b > a for a, b in zip(w, w[1:])),
        ),
        (
            "depth",
            "the sum of magnitudes of all negative values in the window",
            [
                "IF L-SAMPLES(WS-J) < 0",
                "    SUBTRACT L-SAMPLES(WS-J) FROM WS-M",
                "END-IF",
            ],
            [],
            lambda w: sum(-v for v in w if v < 0),
        ),
        (
            "absolute-net",
            "the absolute value of the sum of window values",
            ["ADD L-SAMPLES(WS-J) TO WS-M"],
            ["COMPUTE WS-M = FUNCTION ABS(WS-M)"],
            lambda w: abs(sum(w)),
        ),
        (
            "parity-changes",
            "the number of adjacent pairs inside the window with different parity",
            [
                "IF WS-J > WS-I",
                "    IF FUNCTION MOD(L-SAMPLES(WS-J), 2) NOT =",
                "        FUNCTION MOD(L-SAMPLES(WS-J - 1), 2)",
                "        ADD 1 TO WS-M",
                "    END-IF",
                "END-IF",
            ],
            [],
            lambda w: sum(a % 2 != b % 2 for a, b in zip(w, w[1:])),
        ),
    ]
    outputs = [
        (
            "first-end",
            "Return the 1-based end position of the earliest qualifying window, or 0 if none.",
            ["MOVE WS-END TO RESULT", "EXIT PERFORM"],
            lambda starts, scores, n: n + starts[0] - 1 if starts else 0,
        ),
        (
            "last-end",
            "Return the 1-based end position of the latest qualifying window, or 0 if none.",
            ["MOVE WS-END TO RESULT"],
            lambda starts, scores, n: n + starts[-1] - 1 if starts else 0,
        ),
        (
            "score-sum",
            "Return the sum of the measurements of qualifying windows.",
            ["ADD WS-M TO RESULT"],
            lambda starts, scores, n: sum(scores[i - 1] for i in starts),
        ),
        (
            "index-sum",
            "Return the sum of the 1-based end positions of qualifying windows.",
            ["ADD WS-END TO RESULT"],
            lambda starts, scores, n: sum(i + n - 1 for i in starts),
        ),
        (
            "indicator",
            "Write a result table with 1 at each end position of a qualifying window and 0 elsewhere.",
            ["MOVE 1 TO RESULT(WS-END)"],
            lambda starts, scores, n: [int(i - n + 1 in starts) for i in range(1, 13)],
        ),
    ]
    samples = [
        ([], 1, 0),
        ([0], 1, 0),
        ([3], 2, 0),
        ([1, 3, 7, -4, 2], 2, 3),
        ([2, 2, 2, 2], 3, 0),
        ([-3, -2, -1, 0, 1, 2], 3, 2),
        ([2, 4, 0, 2, 2], 4, 6),
        ([1, 0, 1, 0, 1], 2, 1),
        ([0] * 12, 4, 0),
        ([3, 5, 7, 9, 3, 5], 2, 2),
    ]
    samples += [
        ([rng.randint(-8, 8) for _ in range(i)], n, lim)
        for i, n, lim in [
            (3, 2, 3),
            (5, 5, 2),
            (12, 4, 2),
            (12, 2, 1),
            (12, 6, 0),
            (12, 1, 0),
            (12, 12, 1),
        ]
    ]
    inputs = [
        dict(zip(("L-SAMPLES", "L-SIZE", "L-SPAN", "L-LIMIT"), (a, len(a), span, lim)))
        for a, span, lim in samples
    ]
    for metric, measure_doc, inner, finish, compute in rules:
        for output, output_doc, selected, report in outputs:
            for op, direction in (
                (">", "above"),
                (">=", "at or above"),
                ("<", "below"),
                ("<=", "at or below"),
            ):

                def expected(row, compute=compute, op=op, report=report):
                    a, _, span, lim = row.values()
                    scores = [
                        compute(a[i : i + span]) for i in range(len(a) - span + 1)
                    ]
                    starts = [i for i, v in enumerate(scores, 1) if compare(v, lim, op)]
                    return report(starts, scores, span)

                table = output == "indicator"
                no_windows = " Write zeros if no full window fits." if table else ""
                init = (
                    [
                        "PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 12",
                        "    MOVE 0 TO RESULT(WS-I)",
                        "END-PERFORM",
                    ]
                    if table
                    else ["MOVE 0 TO RESULT"]
                )
                storage = [f"01 {n} {INDEX}." for n in ("WS-I", "WS-J", "WS-END")]
                storage += ["01 WS-LAST PIC S9(3).", "01 WS-M PIC S9(7)."]
                if metric == "spread":
                    storage += [f"01 WS-{n} {SCALAR}." for n in ("LO", "HI")]
                if metric == "signed-energy":
                    storage.append(f"01 WS-A {SCALAR}.")
                yield Exercise(
                    f"window-{metric}-{output}",
                    "window aggregation",
                    f"{docs} For each full window compute {measure_doc}. It qualifies when that "
                    f"measurement is {direction} LIMIT. {output_doc}{no_windows}",
                    fields,
                    "OCCURS 12 TIMES PIC 9" if table else "PIC S9(7)",
                    storage,
                    [
                        *init,
                        "COMPUTE WS-LAST = L-SIZE - L-SPAN + 1",
                        "PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > WS-LAST",
                        "    COMPUTE WS-END = WS-I + L-SPAN - 1",
                        "    MOVE 0 TO WS-M",
                        "    PERFORM VARYING WS-J FROM WS-I BY 1 UNTIL WS-J > WS-END",
                        *("        " + s for s in inner),
                        "    END-PERFORM",
                        *("    " + s for s in finish),
                        f"    IF WS-M {op} L-LIMIT",
                        *("        " + s for s in selected),
                        "    END-IF",
                        "END-PERFORM",
                    ],
                    cases_for(inputs, expected),
                )


def sign_exercises(rng):
    fields = [("L-VALUES", ARRAY), ("L-COUNT", INDEX), ("L-LIMIT", SCALAR)]
    # Distinct output state across test cases is checked by the exporter.
    samples = [
        ([], 0),
        ([0], 0),
        ([1, -1, 0, 1, 2, 0, -1, -2, 2, 2, 0, 2], 0),
        ([0] * 12, 0),
        ([-3, -7, 4, 2, -2, 3, -4], -2),
        ([2, 3, 3, 4, 3, 2], 3),
        ([2] * 6, 1),
    ]
    samples += [
        ([rng.randint(-9, 9) for _ in range(n)], rng.randint(-3, 3))
        for n in (1, 2, 3, 4, 6, 9, 12)
    ]
    inputs = [{"L-VALUES": a, "L-COUNT": len(a), "L-LIMIT": lim} for a, lim in samples]
    types = [
        (
            "run-sum",
            "write the cumulative sum of the current run",
            ["ADD L-VALUES(WS-I) TO WS-RUN"],
            sum,
        ),
        (
            "run-len",
            "write the number of entries in the current run up to this position",
            ["ADD 1 TO WS-RUN"],
            len,
        ),
        (
            "run-high",
            "write the largest value in the current run up to this position",
            [
                "IF WS-PREV = 0",
                "    MOVE L-VALUES(WS-I) TO WS-RUN",
                "ELSE",
                "    COMPUTE WS-RUN = FUNCTION MAX(WS-RUN L-VALUES(WS-I))",
                "END-IF",
            ],
            max,
        ),
        (
            "run-low",
            "write the smallest value in the current run up to this position",
            [
                "IF WS-PREV = 0",
                "    MOVE L-VALUES(WS-I) TO WS-RUN",
                "ELSE",
                "    COMPUTE WS-RUN = FUNCTION MIN(WS-RUN L-VALUES(WS-I))",
                "END-IF",
            ],
            min,
        ),
        (
            "run-range",
            "write the difference between the largest and smallest values of the current run so far",
            [
                "IF WS-PREV = 0",
                "    MOVE L-VALUES(WS-I) TO WS-MIN WS-MAX",
                "ELSE",
                "    COMPUTE WS-MIN = FUNCTION MIN(WS-MIN L-VALUES(WS-I))",
                "    COMPUTE WS-MAX = FUNCTION MAX(WS-MAX L-VALUES(WS-I))",
                "END-IF",
                "COMPUTE WS-RUN = WS-MAX - WS-MIN",
            ],
            lambda w: max(w) - min(w),
        ),
    ]
    for kind, rule, update, reduce in types:
        for op, direction in (
            (">", "above"),
            (">=", "at or above"),
            ("<", "below"),
            ("<=", "at or below"),
        ):

            def expected(row, op=op, reduce=reduce):
                values, _, lim = row.values()
                flags = [compare(i, lim, op) for i in values]
                answer = []
                for qualifies, group in groupby(zip(flags, values), key=lambda p: p[0]):
                    segment = [v for _, v in group]
                    answer.extend(
                        reduce(segment[: i + 1]) if qualifies else 0
                        for i in range(len(segment))
                    )
                return answer

            storage = [f"01 WS-I {INDEX}.", f"01 WS-RUN {SCALAR}.", "01 WS-PREV PIC 9."]
            if kind == "run-range":
                storage.extend([f"01 WS-{n} {SCALAR}." for n in ("MIN", "MAX")])
            yield Exercise(
                f"run-table-{kind}",
                "stateful table transforms",
                f"Read the first COUNT entries (0..12) of VALUES. A run is a contiguous span "
                f"of values {direction} LIMIT. At each position in a run, {rule}. "
                "Write zero for positions outside runs and for unused entries.",
                fields,
                ARRAY,
                storage,
                [
                    "MOVE 0 TO WS-PREV WS-RUN",
                    "PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 12",
                    "    MOVE 0 TO RESULT(WS-I)",
                    "END-PERFORM",
                    "PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT",
                    f"    IF L-VALUES(WS-I) {op} L-LIMIT",
                    *("        " + s for s in update),
                    "        MOVE WS-RUN TO RESULT(WS-I)",
                    "        MOVE 1 TO WS-PREV",
                    "    ELSE",
                    "        MOVE 0 TO WS-PREV WS-RUN",
                    "    END-IF",
                    "END-PERFORM",
                ],
                cases_for(inputs, expected),
            )


def catalog():
    rng = random.Random(1337)
    yield from scalar_exercises(rng)
    yield from streams(rng)
    yield from text_exercises(rng)
    yield from pair_exercises(rng)
    yield from state_exercises(rng)
    yield from rolling_exercises(rng)
    yield from sign_exercises(rng)
