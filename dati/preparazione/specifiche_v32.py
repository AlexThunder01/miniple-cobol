"""COBOL exercises and Python fixture oracles for the V3.2 training extension."""

# Oracles close over the current rule. cases_for evaluates them before advancing.
# ruff: noqa: B023

import random
from collections import deque
from decimal import ROUND_CEILING, ROUND_DOWN, ROUND_HALF_EVEN, ROUND_HALF_UP, Decimal
from itertools import product

from specifiche_v3 import Exercise, cases_for
from specifiche_v3_estese import bind_samples, fields, loop, storage, when

NUM = "PIC S9(9)"
IDX = "PIC 99"
ARR = f"OCCURS 12 TIMES {NUM}"
TXT = "PIC X(32)"
DEC = "PIC S9(9)V99"


def reports(domain, family, rule, columns, work, body, samples, oracle, options):
    for name, description, result, finish, select in options:
        yield Exercise(
            f"{family}-{name}",
            domain,
            f"{rule} {description}",
            columns,
            result,
            work,
            body + finish,
            cases_for(samples, lambda row: select(oracle(*row.values()))),
        )


def scanning(rng):
    domain = "stateful parsing"
    columns = fields(("TEXT", TXT), ("SIZE", IDX))
    options = [
        (
            "count",
            "Return the number of marked positions.",
            NUM,
            ["MOVE WS-N TO RESULT"],
            lambda r: len(r[1]),
        ),
        (
            "last",
            "Return the last marked position, one-based, or zero.",
            NUM,
            ["MOVE WS-LAST TO RESULT"],
            lambda r: r[1][-1] if r[1] else 0,
        ),
        (
            "mask",
            "Return a mask of length SIZE, with M at marked positions and a period elsewhere. Pad with spaces.",
            TXT,
            [],
            lambda r: "".join("M" if i in r[1] else "." for i in range(1, r[0] + 1)),
        ),
    ]
    for kind in ("aba", "aabaa", "abab", "quote", "escape", "section", "toggle"):
        for variant in range(4):
            control = "EXYZ"[variant]
            if kind in {"aba", "aabaa", "abab"}:
                motif = kind.upper()
                overlap = variant % 2 == 0
                ignore = variant >= 2
                rule = f"Mark the end of each occurrence of {motif}."
                if ignore:
                    rule += f" Ignore {control} when matching, while keeping physical positions in the answer."
                rule += (
                    " Overlapping occurrences count."
                    if overlap
                    else " After a match, restart with the next character."
                )
                machine = ["EVALUATE WS-STATE ALSO WS-C"]
                for state, letter in product(range(len(motif)), "AB"):
                    seq = motif[:state] + letter
                    prefix = max(
                        n for n in range(len(motif) + 1) if seq.endswith(motif[:n])
                    )
                    machine.append(f"WHEN {state} ALSO '{letter}'")
                    if prefix == len(motif):
                        machine.append("    MOVE 1 TO WS-HIT")
                        prefix = (
                            max(n for n in range(len(motif)) if seq.endswith(motif[:n]))
                            if overlap
                            else 0
                        )
                    machine.append(f"    MOVE {prefix} TO WS-STATE")
                machine += [f"WHEN ANY ALSO '{control}' CONTINUE"] if ignore else []
                machine += ["WHEN OTHER MOVE 0 TO WS-STATE", "END-EVALUATE"]

                def oracle(text, size):
                    scanned = [
                        (i, c)
                        for i, c in enumerate(text, 1)
                        if not (ignore and c == control)
                    ]
                    end = 0
                    hits = []
                    for start in range(len(scanned) - len(motif) + 1):
                        window = scanned[start : start + len(motif)]
                        if start >= end and "".join(c for _, c in window) == motif:
                            hits.append(window[-1][0])
                            if not overlap:
                                end = start + len(motif)
                    return size, hits

                examples = [
                    "",
                    "A",
                    motif,
                    motif + motif,
                    motif + motif[1:],
                    motif + motif[-2:],
                    control.join(motif),
                    motif + "Z" + motif,
                    "B" + motif,
                    "A" * 17,
                    "AB" * 16,
                    motif[::-1] + motif,
                    motif * 3,
                ]
            else:
                letter = "A" if variant % 2 == 0 else "C"
                reverse = variant >= 2
                escape_letters = ("AB", "AC", "BC", "ABC")[variant]
                description = {
                    "quote": f"Q toggles quoting. Mark {letter} {'inside' if reverse else 'outside'} quotes, including a literal {letter}.",
                    "escape": f"Mark only escaped characters in the set {escape_letters}.",
                    "section": (
                        "O opens a section and C closes it. Ignore a close at depth zero. "
                        + (
                            "Sections can nest. "
                            if reverse
                            else "An open inside a section leaves its state unchanged. "
                        )
                        + f"Mark {letter} inside a section. A literal {letter} can be marked. Control characters never count."
                    ),
                    "toggle": f"B toggles a gate, initially closed. Mark {letter} while the gate is {'closed' if reverse else 'open'}, including a literal {letter}.",
                }[kind]
                rule = f"{description} {control} consumes the next character literally. A trailing introducer marks nothing."
                enabled = {
                    "quote": f"WS-STATE = {int(reverse)} AND WS-C = '{letter}'",
                    "escape": " OR ".join(f"WS-C = '{c}'" for c in escape_letters),
                    "section": f"WS-STATE > 0 AND WS-C = '{letter}'",
                    "toggle": f"WS-STATE = {int(not reverse)} AND WS-C = '{letter}'",
                }[kind]
                literal = when(enabled, ["MOVE 1 TO WS-HIT"])
                opening = ["ADD 1 TO WS-STATE"] if reverse else ["MOVE 1 TO WS-STATE"]
                closing = ["COMPUTE WS-STATE = FUNCTION MAX(0, WS-STATE - 1)"]
                plain = {
                    "quote": when(
                        "WS-C = 'Q'", ["COMPUTE WS-STATE = 1 - WS-STATE"], literal
                    ),
                    "escape": [],
                    "section": when(
                        "WS-C = 'O'", opening, when("WS-C = 'C'", closing, literal)
                    ),
                    "toggle": when(
                        "WS-C = 'B'", ["COMPUTE WS-STATE = 1 - WS-STATE"], literal
                    ),
                }[kind]
                machine = when(
                    "WS-ESC = 1",
                    ["MOVE 0 TO WS-ESC", *literal],
                    when(
                        f"WS-C = '{control}'",
                        ["MOVE 1 TO WS-ESC"],
                        plain or ["CONTINUE"],
                    ),
                )

                def oracle(text, size):
                    state = 0
                    pending = iter(enumerate(text, 1))
                    hits = []

                    def marked(c, literal):
                        if kind == "escape":
                            return literal and c in escape_letters
                        if c != letter:
                            return False
                        if kind == "quote":
                            return state == int(reverse)
                        if kind == "toggle":
                            return state == int(not reverse)
                        return state > 0

                    for i, char in pending:
                        if char == control:
                            after = next(pending, None)
                            if after and marked(after[1], True):
                                hits.append(after[0])
                        elif (
                            kind == "quote"
                            and char == "Q"
                            or kind == "toggle"
                            and char == "B"
                        ):
                            state ^= 1
                        elif kind == "section" and char in "OC":
                            state = (
                                (state + 1 if reverse else 1)
                                if char == "O"
                                else max(0, state - 1)
                            )
                        elif marked(char, False):
                            hits.append(i)
                    return size, hits

                examples = [
                    "",
                    "A",
                    "B",
                    "AA",
                    "QAQA",
                    "OACA",
                    "BABA",
                    control,
                    control + "A",
                    control + "B",
                    control + "C",
                    "QCCQCA",
                    "BCBC",
                    "OOACACA",
                    "BQO" + control + "A",
                    control + control + "A",
                    "OQBA" * 8,
                    "B" + control + "B" + "A",
                    "O" + control + "C" + "A",
                    control + "QAA",
                ]
            if kind in {"aba", "aabaa", "abab"}:
                overlaps = [
                    n for n in range(1, len(motif)) if motif.endswith(motif[:n])
                ]
                examples += [motif + motif[n:] for n in overlaps]
                examples += [c.join(motif) for c in "EXYZ"]
            else:
                examples += [f"{c}A{c}B{c}C" for c in "EXYZ"]
                examples += [f"OOC{c}C{c}A" for c in "EXYZ"]
                if kind == "section":
                    examples += [f"O{c}C{c}C" for c in "EXYZ"]
                    examples += [f"C{c}CO{c}C" for c in "EXYZ"]
            examples += ["".join(rng.choices("ABOQCEXYZ", k=n)) for n in (5, 9, 18, 30)]
            samples = bind_samples(columns, [(s, len(s)) for s in examples])
            work = storage(
                "WS-I", "WS-STATE", "WS-HIT", "WS-ESC", "WS-N", "WS-LAST", decl=NUM
            ) + ["01 WS-C PIC X."]
            core = ["MOVE 0 TO WS-STATE WS-ESC WS-N WS-LAST"]
            for name, desc, result, tail, select in options:
                mask = name == "mask"
                update = [
                    "ADD 1 TO WS-N",
                    "MOVE WS-I TO WS-LAST",
                ]
                if mask:
                    update += ["MOVE 'M' TO RESULT(WS-I:1)"]
                body = (
                    core
                    + (["MOVE SPACES TO RESULT"] if mask else [])
                    + loop(
                        "WS-I",
                        "L-SIZE",
                        [
                            "MOVE L-TEXT(WS-I:1) TO WS-C",
                            "MOVE 0 TO WS-HIT",
                            *machine,
                            *(["MOVE '.' TO RESULT(WS-I:1)"] if mask else []),
                            *when("WS-HIT = 1", update),
                        ],
                    )
                )
                yield from reports(
                    domain,
                    f"scanner-{kind}",
                    f"Process the first SIZE characters (0..32). {rule}",
                    columns,
                    work,
                    body,
                    samples,
                    oracle,
                    [(name, desc, result, tail, select)],
                )


def events(rng):
    domain = "bounded event simulation"
    columns = fields(("EVENTS", ARR), ("N", IDX), ("TARGET", IDX), ("LIMIT", IDX))
    options = [
        (
            "end",
            "Return the final level, including the last executed event.",
            NUM,
            ["MOVE WS-V TO RESULT"],
            lambda h: h[-1],
        ),
        (
            "steps",
            "Return the number of executed events.",
            NUM,
            ["MOVE WS-DONE TO RESULT"],
            lambda h: len(h) - 1,
        ),
        (
            "peak",
            "Return the highest level, including the initial zero.",
            NUM,
            ["MOVE WS-HIGH TO RESULT"],
            max,
        ),
        (
            "history",
            "Return the level after each executed event and zero-fill remaining entries.",
            ARR,
            [],
            lambda h: h[1:],
        ),
    ]
    for kind in ("leaky", "consecutive", "hysteresis", "refill", "retry"):
        for mode in range(4):
            rate = mode // 2 + 1
            floor = mode % 2
            stop = "WS-V >= L-TARGET" if not floor else "WS-V > L-TARGET"
            stop_text = "at least" if not floor else "strictly above"
            policies = {
                "leaky": (
                    f"Add the event to the level and subtract {rate} units, flooring at zero.",
                    ["COMPUTE WS-V = FUNCTION MAX(0, WS-V + WS-E - " + str(rate) + ")"],
                ),
                "consecutive": (
                    f"Add the event to the level only after {rate + 1} consecutive events of at least LIMIT. A smaller event clears the streak and leaves the level unchanged.",
                    when(
                        "WS-E >= L-LIMIT",
                        [
                            "ADD 1 TO WS-RUN",
                            *when(f"WS-RUN > {rate}", ["ADD WS-E TO WS-V"]),
                        ],
                        ["MOVE 0 TO WS-RUN"],
                    ),
                ),
                "hysteresis": (
                    f"A gate starts closed. An event at least LIMIT opens it. An event at most LIMIT minus {rate} closes it. Intermediate events leave the gate unchanged. Add the event when the gate is open.",
                    [
                        *when(
                            "WS-E >= L-LIMIT",
                            ["MOVE 1 TO WS-ON"],
                            when(f"WS-E <= L-LIMIT - {rate}", ["MOVE 0 TO WS-ON"]),
                        ),
                        *when("WS-ON = 1", ["ADD WS-E TO WS-V"]),
                    ],
                ),
                "refill": (
                    f"If the event is at least LIMIT, add the event plus {rate}. Otherwise subtract the event and floor at zero.",
                    when(
                        "WS-E >= L-LIMIT",
                        [f"COMPUTE WS-V = WS-V + WS-E + {rate}"],
                        ["COMPUTE WS-V = FUNCTION MAX(0, WS-V - WS-E)"],
                    ),
                ),
                "retry": (
                    f"An event below LIMIT resets the level to zero. On the first {rate} resets only, restore the previous level. Other events add their value.",
                    when(
                        "WS-E < L-LIMIT",
                        [
                            "ADD 1 TO WS-RUN",
                            *when(f"WS-RUN > {rate}", ["MOVE 0 TO WS-V"]),
                        ],
                        ["ADD WS-E TO WS-V"],
                    ),
                ),
            }
            description, steps = policies[kind]

            def oracle(values, _, target, limit):
                history = [0]
                streak = resets = 0
                gate = False
                for event in values:
                    level = history[-1]
                    if kind == "leaky":
                        level = max(0, level + event - rate)
                    elif kind == "consecutive":
                        streak = streak + 1 if event >= limit else 0
                        level += event if streak >= rate + 1 else 0
                    elif kind == "hysteresis":
                        gate = event >= limit or (gate and event > limit - rate)
                        level += event if gate else 0
                    elif kind == "refill":
                        level = (
                            level + event + rate
                            if event >= limit
                            else max(0, level - event)
                        )
                    else:
                        resets += event < limit
                        level = (
                            level + event
                            if event >= limit
                            else level
                            if resets <= rate
                            else 0
                        )
                    history.append(level)
                    if level >= target + floor:
                        break
                return history

            examples = [
                ([], 8, 3),
                ([0], 4, 2),
                ([3, 3, 3, 3, 3], 6, 3),
                ([4, 2, 1, 4, 2, 0, 3, 3], 8, 3),
                ([5] * 12, 10, 4),
                ([1, 4, 1, 4, 1, 4], 20, 3),
                ([3, 0, 3, 0], 3, 2),
                ([1] * 12, 3, 2),
                ([2, 3, 4, 5, 6, 7, 0], 5, 3),
            ]
            examples += [
                (
                    [rng.randrange(10) for _ in range(n)],
                    rng.randrange(3, 28),
                    rng.randrange(2, 8),
                )
                for n in (4, 7, 9, 12, 12)
            ]
            examples += [
                (seq, target, 4)
                for seq in ([6] * 6, [4, 3, 5, 3, 2, 6, 4], [7, 1, 1, 5, 1, 8])
                for target in (4, 5, 6, 7, 8, 9, 10, 11)
            ]
            samples = bind_samples(columns, [(a, len(a), t, l) for a, t, l in examples])
            work = storage(
                "WS-I",
                "WS-V",
                "WS-RUN",
                "WS-E",
                "WS-ON",
                "WS-HIGH",
                "WS-DONE",
                decl=NUM,
            )
            for name, desc, result, tail, select in options:
                array = name == "history"
                body = ["MOVE 0 TO WS-V WS-RUN WS-ON WS-HIGH WS-DONE"]
                if array:
                    body += loop("WS-I", "12", ["MOVE 0 TO RESULT(WS-I)"])
                body += loop(
                    "WS-I",
                    "L-N",
                    [
                        "MOVE L-EVENTS(WS-I) TO WS-E",
                        *steps,
                        "ADD 1 TO WS-DONE",
                        "COMPUTE WS-HIGH = FUNCTION MAX(WS-HIGH, WS-V)",
                        *(["MOVE WS-V TO RESULT(WS-I)"] if array else []),
                        *when(stop, ["EXIT PERFORM"]),
                    ],
                )
                yield from reports(
                    domain,
                    f"event-{kind}",
                    f"Start at level zero. Read N events (0..12), each an integer from 0 to 99. TARGET and LIMIT are in 1..99, with LIMIT at least 2. {description} Stop immediately after the first event leaving the level {stop_text} TARGET, or after N events.",
                    columns,
                    work,
                    body,
                    samples,
                    oracle,
                    [(name, desc, result, tail, select)],
                )


def decimals(rng):
    domain = "fixed-point calculations"
    columns = fields(
        ("BASE", DEC), ("SECOND", DEC), ("RATE", "PIC 9(5)"), ("COUNT", IDX)
    )
    methods = [
        (
            "charge",
            "multiply the base amount by RATE",
            "WS-A * L-RATE",
            lambda a, b, q, r: a * r,
        ),
        (
            "adjustment",
            "multiply the absolute difference between the amounts by RATE",
            "FUNCTION ABS(WS-A - WS-B) * L-RATE",
            lambda a, b, q, r: abs(a - b) * r,
        ),
        (
            "order",
            "multiply BASE by COUNT and then by RATE",
            "WS-A * L-COUNT * L-RATE",
            lambda a, b, q, r: a * q * r,
        ),
        (
            "split",
            "apply RATE to BASE and the complementary rate to SECOND",
            "WS-A * L-RATE + WS-B * (10000 - L-RATE)",
            lambda a, b, q, r: a * r + b * (10000 - r),
        ),
        (
            "tier",
            "multiply the lesser of BASE and SECOND by RATE, then add any excess BASE at full rate",
            "FUNCTION MIN(WS-A, WS-B) * L-RATE + FUNCTION MAX(0, WS-A - WS-B) * 10000",
            lambda a, b, q, r: min(a, b) * r + max(Decimal(0), a - b) * 10000,
        ),
    ]
    formulas = [
        ("fee", "Return the rounded charge.", "WS-C", lambda a, b, c: c),
        (
            "balance",
            "Return BASE minus the rounded charge.",
            "WS-A - WS-C",
            lambda a, b, c: a - c,
        ),
        (
            "total",
            "Return SECOND plus the rounded charge.",
            "WS-B + WS-C",
            lambda a, b, c: b + c,
        ),
        (
            "gap",
            "Return the absolute difference between the rounded charge and SECOND.",
            "FUNCTION ABS(WS-C - WS-B)",
            lambda a, b, c: abs(c - b),
        ),
    ]
    rounding = [
        ("Round toward zero.", ROUND_DOWN, []),
        (
            "Round upward to the next cent if there is any fraction.",
            ROUND_CEILING,
            when("WS-REM > 0", ["ADD 1 TO WS-C"]),
        ),
        (
            "Round to the nearest cent, with half cents rounded upward.",
            ROUND_HALF_UP,
            when("WS-REM >= 5000", ["ADD 1 TO WS-C"]),
        ),
        (
            "Round to the nearest cent, with ties going to the even cent.",
            ROUND_HALF_EVEN,
            when(
                "WS-REM > 5000 OR (WS-REM = 5000 AND FUNCTION MOD(WS-C, 2) = 1)",
                ["ADD 1 TO WS-C"],
            ),
        ),
    ]
    examples = [
        (0, 0, 0, 0),
        (1, 0, 5000, 1),
        (3, 0, 5000, 1),
        (7, 2, 5000, 1),
        (101, 2, 100, 2),
        (799, 36, 3333, 4),
        (6083, 1218, 7654, 12),
        (12, 11, 9999, 6),
        (999999, 3002, 10000, 99),
        (11, 101, 100, 9),
        (24, 21, 0, 1),
        (100, 1, 250, 1),
        (0, 1, 5000, 4),
        (4, 1, 5000, 2),
        (1, 3, 5000, 5),
    ]
    examples += [
        (
            rng.randrange(500000),
            rng.randrange(450000),
            rng.randrange(10001),
            rng.randrange(100),
        )
        for _ in range(5)
    ]
    samples = bind_samples(
        columns, [(a / 100, b / 100, r, q) for a, b, r, q in examples]
    )
    work = storage("WS-A", "WS-B", "WS-NUM", "WS-C", "WS-REM", decl="PIC S9(15)")
    for (name, rule, expr, raw), (label, desc, answer, calc), (
        doc,
        mode,
        adjust,
    ) in product(methods, formulas, rounding):

        def oracle(a, b, rate, count):
            a, b = Decimal(str(a)), Decimal(str(b))
            charge = (raw(a, b, count, rate) / 10000).quantize(
                Decimal("0.01"), rounding=mode
            )
            return str(calc(a, b, charge))

        yield Exercise(
            f"money-{name}-{label}",
            domain,
            "BASE and SECOND are amounts from 0.00 through 9999.99. COUNT is 0 through 99. "
            f"RATE is basis points from 0 through 10000, with 10000 meaning 100 percent. To compute the charge, {rule}. "
            f"{doc} {desc}",
            columns,
            DEC,
            work,
            [
                "COMPUTE WS-A = L-BASE * 100",
                "COMPUTE WS-B = L-SECOND * 100",
                f"COMPUTE WS-NUM = {expr}",
                "COMPUTE WS-C = FUNCTION INTEGER(WS-NUM / 10000)",
                "COMPUTE WS-REM = FUNCTION MOD(WS-NUM, 10000)",
                *adjust,
                f"COMPUTE RESULT = ({answer}) / 100",
            ],
            cases_for(samples, lambda row: oracle(*row.values())),
        )


def searching(rng):
    domain = "search and ordering"
    columns = fields(("DATA", ARR), ("N", IDX), ("TARGET", NUM))
    examples = [
        ([], 2),
        ([0], 0),
        ([1], 0),
        ([2, 2, 2], 2),
        ([-3, 0, 4, 4, 6], 4),
        ([1, 2, 3, 4, 5, 6], 3),
        (list(range(-12, 12, 2)), 5),
        ([2, 9, 0, 2, 3, -1, 2], 2),
        ([5, 4, 3, 2, 1, 0], 1),
        ([5, 1, 4, 3, 2, 5, 2, -1], -7),
        ([9999] * 12, 9999),
        ([-9999, 9999] * 6, 0),
        ([-5, -5, 0, 0, 5, 5, 10, 10], 0),
    ]
    examples += [
        ([rng.randrange(-7, 8) for _ in range(n)], rng.randrange(-8, 9))
        for n in (6, 8, 12, 12)
    ]
    work = storage(
        "WS-I",
        "WS-J",
        "WS-K",
        "WS-LO",
        "WS-HI",
        "WS-MID",
        "WS-A",
        "WS-N",
        "WS-TOTAL",
        "WS-POS",
        "WS-VALUE",
        decl=NUM,
    ) + ["01 WS-COPY.", f"   05 WS-X {ARR}."]
    options = [
        ("size", "Return the number selected.", ["MOVE WS-N TO RESULT"], len),
        (
            "sum",
            "Return the sum of the selected values.",
            ["MOVE WS-TOTAL TO RESULT"],
            sum,
        ),
        (
            "first",
            "Return the first selected value, or zero when none exists.",
            ["MOVE WS-VALUE TO RESULT"],
            lambda xs: next(iter(xs), 0),
        ),
    ]
    relations = [
        ("<", "below"),
        ("<=", "at or below"),
        (">", "above"),
        (">=", "at or above"),
    ]
    comparisons = {
        "<": lambda a, b: a < b,
        "<=": lambda a, b: a <= b,
        ">": lambda a, b: a > b,
        ">=": lambda a, b: a >= b,
    }
    for kind in (
        "boundary",
        "rank",
        "select",
        "distinct",
        "pair-disjoint",
        "pair-count",
    ):
        for mode, (operator, spoken) in enumerate(relations):
            want = comparisons[operator]
            sorted_input = kind in {"boundary", "rank", "pair-disjoint", "pair-count"}
            samples = bind_samples(
                columns,
                [(sorted(a) if sorted_input else a, len(a), t) for a, t in examples],
            )
            layout = "Use the first N entries (0..12) of DATA. DATA values and TARGET are integers in -9999..9999. "
            layout += (
                "The entries are nondecreasing. "
                if sorted_input
                else "The entries can be in any order. "
            )
            start = ["MOVE 0 TO WS-N WS-TOTAL WS-VALUE WS-POS"]
            select = when("WS-N = 0", ["MOVE WS-A TO WS-VALUE"]) + [
                "ADD 1 TO WS-N",
                "ADD WS-A TO WS-TOTAL",
            ]
            if kind in {"boundary", "rank"}:
                equality = mode % 2 == (1 if mode < 2 else 0)
                guard = "<=" if equality else "<"
                start += [
                    "MOVE 1 TO WS-LO",
                    "COMPUTE WS-HI = L-N + 1",
                    "PERFORM UNTIL WS-LO >= WS-HI",
                    "    COMPUTE WS-MID = FUNCTION INTEGER((WS-LO + WS-HI) / 2)",
                    *(
                        "    " + x
                        for x in when(
                            f"L-DATA(WS-MID) {guard} L-TARGET",
                            ["COMPUTE WS-LO = WS-MID + 1"],
                            ["MOVE WS-MID TO WS-HI"],
                        )
                    ),
                    "END-PERFORM",
                ]
                lower, upper = ("1", "WS-LO - 1") if mode < 2 else ("WS-LO", "L-N")
                if kind == "boundary":
                    start += [
                        f"COMPUTE WS-J = {upper if mode < 2 else lower}",
                        *when(
                            "WS-J >= 1 AND WS-J <= L-N",
                            ["MOVE L-DATA(WS-J) TO WS-A", *select],
                        ),
                    ]
                    doc = f"Select only the qualifying value closest to TARGET on the {'lower' if mode < 2 else 'upper'} side. A value qualifies when it is {spoken} TARGET."
                else:
                    start += loop(
                        "WS-J",
                        upper,
                        ["MOVE L-DATA(WS-J) TO WS-A", *select],
                        start=lower,
                    )
                    doc = f"Select every value {spoken} TARGET in the given order."
            elif kind in {"select", "distinct"}:
                descending = mode >= 2
                unique = kind == "distinct"
                start += loop("WS-I", "L-N", ["MOVE L-DATA(WS-I) TO WS-X(WS-I)"])
                start += loop(
                    "WS-I",
                    "L-N",
                    [
                        "COMPUTE WS-K = WS-I + 1",
                        *loop(
                            "WS-J",
                            "L-N",
                            when(
                                f"WS-X(WS-J) {'>' if descending else '<'} WS-X(WS-I)",
                                [
                                    "MOVE WS-X(WS-I) TO WS-A",
                                    "MOVE WS-X(WS-J) TO WS-X(WS-I)",
                                    "MOVE WS-A TO WS-X(WS-J)",
                                ],
                            ),
                            start="WS-K",
                        ),
                    ],
                )
                start += loop(
                    "WS-I",
                    "L-N",
                    [
                        "MOVE WS-X(WS-I) TO WS-A",
                        *when(
                            f"WS-A {operator} L-TARGET",
                            when(
                                "WS-N = 0 OR WS-A NOT = WS-POS",
                                [*select, "MOVE WS-A TO WS-POS"],
                            )
                            if unique
                            else select,
                        ),
                    ],
                )
                doc = f"Sort the values in {'descending' if descending else 'ascending'} order. Select {'distinct ' if unique else ''}values {spoken} TARGET in that order."
            elif kind == "pair-count":
                start += [
                    "MOVE 1 TO WS-I",
                    "MOVE L-N TO WS-J",
                    "PERFORM UNTIL WS-I >= WS-J",
                    "    COMPUTE WS-A = L-DATA(WS-I) + L-DATA(WS-J)",
                ]
                if mode < 2:
                    first_index, last_index, advance, retreat = (
                        "WS-I + 1",
                        "WS-J",
                        "ADD 1 TO WS-I",
                        "SUBTRACT 1 FROM WS-J",
                    )
                    pair = "L-DATA(WS-I) + L-DATA(WS-K)"
                else:
                    first_index, last_index, advance, retreat = (
                        "WS-I",
                        "WS-J - 1",
                        "SUBTRACT 1 FROM WS-J",
                        "ADD 1 TO WS-I",
                    )
                    pair = "L-DATA(WS-K) + L-DATA(WS-J)"
                start += [
                    *(
                        "    " + x
                        for x in when(
                            f"WS-A {operator} L-TARGET",
                            [
                                f"COMPUTE WS-LO = {first_index}",
                                *loop(
                                    "WS-K",
                                    last_index,
                                    [f"COMPUTE WS-A = {pair}", *select],
                                    start="WS-LO",
                                ),
                                advance,
                            ],
                            [retreat],
                        )
                    ),
                    "END-PERFORM",
                ]
                doc = f"Consider every pair of distinct positions once. Select its sum when {spoken} TARGET. For the first selected value, return the {'sum at the lexicographically first qualifying (left index, right index)' if mode < 2 else 'sum at the qualifying pair with greatest right index, breaking ties by smallest left index'}."
                # Nondecreasing data starts with the smallest eligible partner.
            else:
                start += [
                    "MOVE 1 TO WS-I",
                    "MOVE L-N TO WS-J",
                    "PERFORM UNTIL WS-I >= WS-J",
                    "    COMPUTE WS-A = L-DATA(WS-I) + L-DATA(WS-J)",
                    *(
                        "    " + x
                        for x in when(
                            f"WS-A {operator} L-TARGET",
                            [*select, "ADD 1 TO WS-I", "SUBTRACT 1 FROM WS-J"],
                            ["SUBTRACT 1 FROM WS-J" if mode < 2 else "ADD 1 TO WS-I"],
                        )
                    ),
                    "END-PERFORM",
                ]
                doc = f"Start at both ends of the table. If their sum is {spoken} TARGET, select the sum and move both pointers inward. Otherwise discard the {'rightmost' if mode < 2 else 'leftmost'} available position. Stop when fewer than two positions remain."

            def oracle(values, _, target):
                if kind == "pair-count":
                    cards = [
                        (i, j, a + b)
                        for i, a in enumerate(values)
                        for j, b in enumerate(values)
                        if i < j and want(a + b, target)
                    ]
                    return [
                        c
                        for _, _, c in sorted(
                            cards,
                            key=lambda x: (x[0], x[1]) if mode < 2 else (-x[1], x[0]),
                        )
                    ]
                if kind == "pair-disjoint":
                    pending = deque(values)
                    selected = []
                    while len(pending) > 1:
                        total = pending[0] + pending[-1]
                        if want(total, target):
                            selected.append(total)
                            pending.popleft()
                            pending.pop()
                        elif mode < 2:
                            pending.pop()
                        else:
                            pending.popleft()
                    return selected
                selected = [v for v in values if want(v, target)]
                if kind == "boundary":
                    return selected[-1:] if mode < 2 else selected[:1]
                if kind == "distinct":
                    selected = list(set(selected))
                return (
                    sorted(selected, reverse=mode >= 2)
                    if kind in {"select", "distinct"}
                    else selected
                )

            for name, description, tail, select_fn in options:
                # The boundary result has different semantics for each output:
                # the index, the value, or the distance to the target.
                desc, finish, fn = description, tail, select_fn
                if kind == "boundary":
                    if name == "size":
                        desc, finish, fn = (
                            "Return 1 if there is a qualifying value and 0 otherwise.",
                            ["MOVE WS-N TO RESULT"],
                            len,
                        )
                    elif name == "sum":
                        desc, finish, fn = (
                            "Return the selected value, or zero.",
                            ["MOVE WS-VALUE TO RESULT"],
                            sum,
                        )
                    else:
                        desc = "Return the absolute distance to TARGET, or zero if nothing qualifies."
                        finish = [
                            "MOVE 0 TO RESULT",
                            *when(
                                "WS-N > 0",
                                ["COMPUTE RESULT = FUNCTION ABS(WS-VALUE - L-TARGET)"],
                            ),
                        ]
                        yield Exercise(
                            f"search-{kind}-{name}",
                            domain,
                            layout + f"{doc} {desc}",
                            columns,
                            NUM,
                            work,
                            start + finish,
                            cases_for(
                                samples,
                                lambda row: (
                                    abs(oracle(*row.values())[0] - row["L-TARGET"])
                                    if oracle(*row.values())
                                    else 0
                                ),
                            ),
                        )
                        continue
                if kind == "pair-count" and name != "first":
                    task_doc = doc.split(" For the first selected value,")[0]
                elif kind == "pair-count":
                    task_doc, desc = (
                        doc,
                        "Return zero when there is no qualifying pair.",
                    )
                else:
                    task_doc = doc
                yield from reports(
                    domain,
                    f"search-{kind}",
                    layout + task_doc,
                    columns,
                    work,
                    start,
                    samples,
                    oracle,
                    [(name, desc, NUM, finish, fn)],
                )


def buffers(rng):
    domain = "stacks and queues"
    columns = fields(("OPS", ARR), ("N", IDX), ("CAP", IDX))
    options = [
        (
            "removed",
            "Return the values removed by explicit pop operations, in order, and zero-fill remaining entries.",
            ARR,
            [],
            lambda r: r[0],
        ),
        (
            "sum",
            "Return the sum of those removed values.",
            NUM,
            ["MOVE WS-SUM TO RESULT"],
            lambda r: sum(r[0]),
        ),
        (
            "peak",
            "Return the largest sum of values present in the buffer at any point, including zero at the start.",
            NUM,
            ["MOVE WS-HIGH TO RESULT"],
            lambda r: r[1],
        ),
    ]
    for kind in ("stack", "fifo", "priority", "typed-stack", "deque"):
        for mode in range(4):
            evict = mode >= 2
            duplicate = mode % 2 == 0
            doc, select = {
                "stack": (
                    "Remove the newest entry for either negative command.",
                    ["MOVE WS-N TO WS-P"],
                ),
                "fifo": (
                    "Remove the oldest entry for either negative command.",
                    ["MOVE 1 TO WS-P"],
                ),
                "priority": (
                    "Remove the largest value for either negative command. Break ties in favor of the oldest.",
                    [
                        "MOVE 1 TO WS-P",
                        *loop(
                            "WS-J",
                            "WS-N",
                            when("WS-B(WS-J) > WS-B(WS-P)", ["MOVE WS-J TO WS-P"]),
                            start="2",
                        ),
                    ],
                ),
                "typed-stack": (
                    "Only close the top entry if its value is odd for -1 or even for -2. An incompatible close is ignored.",
                    [
                        "MOVE 0 TO WS-P",
                        *when(
                            "FUNCTION MOD(WS-B(WS-N), 2) = 2 + WS-E",
                            ["MOVE WS-N TO WS-P"],
                        ),
                    ],
                ),
                "deque": (
                    "On -1 remove the oldest entry. On -2 remove the newest entry.",
                    when("WS-E = -1", ["MOVE 1 TO WS-P"], ["MOVE WS-N TO WS-P"]),
                ),
            }[kind]
            eviction = (
                "drop the oldest stored entry and append the arrival"
                if evict
                else "discard the arrival"
            )
            dup = (
                "Allow repeated values."
                if duplicate
                else "Ignore an arrival whose value is already stored, even when full."
            )
            rule = (
                f"Start empty. Read the first N operations (0..12). Positive integers 1..99 append to the buffer. "
                f"Negative operations are -1 or -2 and request removal. Zero does nothing. {doc} "
                f"Ignore removal from an empty buffer. CAP is 1..12. If full, {eviction}. {dup}"
            )
            shift = loop(
                "WS-J", "WS-N - 1", ["MOVE WS-B(WS-J + 1) TO WS-B(WS-J)"], start="WS-P"
            )
            work = storage(
                "WS-I",
                "WS-J",
                "WS-P",
                "WS-N",
                "WS-E",
                "WS-F",
                "WS-HIGH",
                "WS-SUM",
                "WS-OUT",
                "WS-LOAD",
                decl=NUM,
            )
            work += ["01 WS-BUFFER.", f"   05 WS-B {ARR}."]
            init = ["MOVE 0 TO WS-N WS-HIGH WS-SUM WS-OUT"]
            capacity = (
                ["MOVE 1 TO WS-P", *shift, "SUBTRACT 1 FROM WS-N"] if evict else []
            )
            insert = [
                *when("WS-N = L-CAP", capacity or ["CONTINUE"]),
                *when(
                    "WS-N < L-CAP",
                    [
                        "ADD 1 TO WS-N",
                        "MOVE WS-E TO WS-B(WS-N)",
                        "MOVE 0 TO WS-LOAD",
                        *loop("WS-J", "WS-N", ["ADD WS-B(WS-J) TO WS-LOAD"]),
                        "COMPUTE WS-HIGH = FUNCTION MAX(WS-HIGH, WS-LOAD)",
                    ],
                ),
            ]
            if not duplicate:
                insert = [
                    "MOVE 0 TO WS-F",
                    *loop(
                        "WS-J",
                        "WS-N",
                        when("WS-B(WS-J) = WS-E", ["MOVE 1 TO WS-F", "EXIT PERFORM"]),
                    ),
                    *when("WS-F = 0", insert),
                ]

            def oracle(ops, _, capacity):
                buffer = []
                removed = []
                peak = 0
                for event in ops:
                    if event > 0 and (duplicate or event not in buffer):
                        if len(buffer) == capacity and evict:
                            buffer.pop(0)
                        if len(buffer) < capacity:
                            buffer.append(event)
                            peak = max(peak, sum(buffer))
                    elif event < 0 and buffer:
                        if kind == "fifo" or (kind == "deque" and event == -1):
                            pos = 0
                        elif kind == "priority":
                            pos = buffer.index(max(buffer))
                        elif kind == "typed-stack" and buffer[-1] % 2 != 2 + event:
                            continue
                        else:
                            pos = -1
                        removed.append(buffer.pop(pos))
                return removed, peak

            examples = [
                ([], 3),
                ([-1, -2, 0], 1),
                ([5, 5, 5, -1, -1, -2], 3),
                ([3, 5, 4, 2, -1, -2, -1], 2),
                ([4, 3, 4, 3, -2, -1, -1], 3),
                ([5, 1, 0, 7, -2, 8, 8, -1, -2], 1),
                ([7, 4, 3, 2, 1, -1], 12),
                ([1, 1, 2, 2, 3, 3, -1, -2, -1, -2, -1, -2], 6),
                ([2, 3, 1, 4, -2, -2, 0, -1], 5),
            ]
            examples += [
                ([rng.choice([-2, -1, 0, 1, 2, 3, 4, 5]) for _ in range(n)], cap)
                for n, cap in ((5, 2), (7, 3), (10, 4), (12, 4), (12, 8))
            ]
            samples = bind_samples(columns, [(a, len(a), cap) for a, cap in examples])
            for name, desc, result, tail, pick in options:
                removed = ["ADD WS-B(WS-P) TO WS-SUM", "ADD 1 TO WS-OUT"]
                if name == "removed":
                    removed += ["MOVE WS-B(WS-P) TO RESULT(WS-OUT)"]
                body = init + (
                    loop("WS-I", "12", ["MOVE 0 TO RESULT(WS-I)"])
                    if name == "removed"
                    else []
                )
                body += loop(
                    "WS-I",
                    "L-N",
                    [
                        "MOVE L-OPS(WS-I) TO WS-E",
                        *when(
                            "WS-E > 0",
                            insert,
                            when(
                                "WS-E < 0 AND WS-N > 0",
                                [
                                    *select,
                                    *when(
                                        "WS-P > 0",
                                        [*removed, *shift, "SUBTRACT 1 FROM WS-N"],
                                    ),
                                ],
                            ),
                        ),
                    ],
                )
                yield from reports(
                    domain,
                    f"buffer-{kind}",
                    rule,
                    columns,
                    work,
                    body,
                    samples,
                    oracle,
                    [(name, desc, result, tail, pick)],
                )


def optimization(rng):
    domain = "allocation and optimization"
    columns = fields(("SIZE", ARR), ("VALUE", ARR), ("N", IDX), ("CAP", IDX))
    options = [
        (
            "main",
            "Return the score for CAP.",
            lambda v, cap: v[-1],
            "MOVE WS-FINAL TO RESULT",
        ),
        (
            "previous",
            "Return the score for max(0, CAP minus 1).",
            lambda v, cap: v[max(0, cap - 1)],
            "MOVE WS-PREV TO RESULT",
        ),
        (
            "sum",
            "Return the sum of scores over capacities 0 through CAP.",
            lambda v, cap: sum(v),
            "MOVE WS-SUM TO RESULT",
        ),
        (
            "square",
            "Return the sum of squares of scores over capacities 0 through CAP.",
            lambda v, cap: sum(x * x for x in v),
            "MOVE WS-SQUARE TO RESULT",
        ),
    ]
    work = storage(
        "WS-I",
        "WS-J",
        "WS-K",
        "WS-P",
        "WS-U",
        "WS-W",
        "WS-V",
        "WS-N",
        "WS-FINAL",
        "WS-PREV",
        "WS-SUM",
        "WS-SQUARE",
        "WS-M",
        decl=NUM,
    )
    work += [
        "01 WS-DP.",
        f"   05 WS-D OCCURS 21 TIMES {NUM}.",
        "01 WS-BINS.",
        f"   05 WS-B {ARR}.",
    ]
    bin_examples = [
        ([7, 6, 11, 8, 3, 8, 11, 10, 3, 1, 2, 5], [1] * 12, 12),
        ([5, 7, 8, 1, 6, 8, 5, 1, 11, 11, 6, 2], [1] * 12, 12),
    ]
    for kind, variant in product(("subset", "reuse", "coins", "bins"), range(4)):
        cutoff = (variant // 2) * 2 + 1
        strict = variant % 2
        fits = "strictly below" if strict else "at most"
        condition = f"WS-W {'>' if strict else '>='} {cutoff}"
        rule = f"Use only items whose size is {'strictly greater than' if strict else 'at least'} {cutoff}."
        init = ["MOVE 0 TO WS-SUM WS-SQUARE WS-FINAL WS-PREV"]
        update = [
            "ADD WS-M TO WS-SUM",
            "COMPUTE WS-SQUARE = WS-SQUARE + WS-M * WS-M",
            *when("WS-K = L-CAP - 1", ["MOVE WS-M TO WS-PREV"]),
            *when("WS-K = L-CAP", ["MOVE WS-M TO WS-FINAL"], []),
            *when("L-CAP = 0", ["MOVE WS-M TO WS-PREV"]),
        ]
        if kind == "bins":
            best = variant >= 2
            placement = (
                when(
                    "WS-B(WS-J) >= WS-U",
                    when(
                        "WS-P = 0",
                        ["MOVE WS-J TO WS-P"],
                        when("WS-B(WS-J) < WS-B(WS-P)", ["MOVE WS-J TO WS-P"]),
                    ),
                )
                if best
                else when("WS-B(WS-J) >= WS-U", ["MOVE WS-J TO WS-P", "EXIT PERFORM"])
            )
            core = loop(
                "WS-I",
                "L-N",
                [
                    "MOVE L-SIZE(WS-I) TO WS-W",
                    f"COMPUTE WS-U = WS-W + {strict}",
                    *when(
                        "WS-U <= WS-K",
                        [
                            "MOVE 0 TO WS-P",
                            *loop("WS-J", "WS-N", placement),
                            *when(
                                "WS-P = 0",
                                [
                                    "ADD 1 TO WS-N",
                                    "MOVE WS-N TO WS-P",
                                    "MOVE WS-K TO WS-B(WS-P)",
                                ],
                            ),
                            "SUBTRACT WS-W FROM WS-B(WS-P)",
                        ],
                    ),
                ],
            )
            body = init + loop(
                "WS-K",
                "L-CAP",
                ["MOVE 0 TO WS-N", *core, "MOVE WS-N TO WS-M", *update],
                start="0",
            )
            doc = (
                f"For each capacity, start with no bins and consider items in their given order. An item fits a bin if its size is {fits} the free space. "
                + (
                    "Choose the tightest fitting bin, breaking ties in opening order. "
                    if best
                    else "Choose the first bin in opening order that fits. "
                )
                + "When none fits, open a bin of that capacity if the item fits an empty bin. Skip oversized items. Score the number of opened bins."
            )
        else:
            minimizer = kind == "coins"
            movement = (
                "BY -1 UNTIL WS-J < WS-W + 1"
                if kind == "subset"
                else "BY 1 UNTIL WS-J > L-CAP + 1"
            )
            origin = "L-CAP + 1" if kind == "subset" else "WS-W + 1"
            optimize = (
                "COMPUTE WS-D(WS-J) = FUNCTION MIN(WS-D(WS-J), 1 + WS-D(WS-J - WS-W))"
                if minimizer
                else "COMPUTE WS-D(WS-J) = FUNCTION MAX(WS-D(WS-J), WS-V + WS-D(WS-J - WS-W))"
            )
            body = init + loop(
                "WS-I",
                "L-CAP + 1",
                [f"MOVE {'999' if minimizer else '0'} TO WS-D(WS-I)"],
            )
            body += ["MOVE 0 TO WS-D(1)"]
            body += loop(
                "WS-I",
                "L-N",
                [
                    "MOVE L-SIZE(WS-I) TO WS-W",
                    "MOVE L-VALUE(WS-I) TO WS-V",
                    *when(
                        condition,
                        [
                            f"COMPUTE WS-P = {origin}",
                            f"PERFORM VARYING WS-J FROM WS-P {movement}",
                            "    " + optimize,
                            "END-PERFORM",
                        ],
                    ),
                ],
            )
            body += loop(
                "WS-K",
                "L-CAP",
                [
                    "MOVE WS-D(WS-K + 1) TO WS-M",
                    *(when("WS-M = 999", ["MOVE 0 TO WS-M"]) if minimizer else []),
                    *update,
                ],
                start="0",
            )
            doc = rule + (
                " The score at each capacity is the fewest items needed to fill it exactly, or zero when impossible. Sizes may be reused without limit."
                if minimizer
                else " The score at each capacity is the maximum total VALUE with combined SIZE at most that capacity. The empty selection is allowed."
                + (
                    " Each input item can be used once."
                    if kind == "subset"
                    else " Every input item can be used any number of times."
                )
            )

        def oracle(sizes, values, n, cap):
            if kind == "bins":
                scores = []
                for capacity in range(cap + 1):
                    bins = []
                    for size in sizes:
                        if size + strict > capacity:
                            continue
                        choices = [
                            (free, i)
                            for i, free in enumerate(bins)
                            if free >= size + strict
                        ]
                        if choices:
                            index = min(choices)[1] if best else choices[0][1]
                            bins[index] -= size
                        else:
                            bins.append(capacity - size)
                    scores.append(len(bins))
                return scores
            eligible = [
                (size, value)
                for size, value in zip(sizes, values)
                if size >= cutoff + strict
            ]
            if kind == "subset":
                combinations = [(0, 0)]
                for size, value in eligible:
                    combinations += [(w + size, v + value) for w, v in combinations]
                return [
                    max(v for w, v in combinations if w <= c) for c in range(cap + 1)
                ]
            scores = [0]
            for capacity in range(1, cap + 1):
                if kind == "coins":
                    scores.append(
                        min(
                            (
                                1 + scores[capacity - s]
                                for s, _ in eligible
                                if s <= capacity
                            ),
                            default=999,
                        )
                    )
                else:
                    scores.append(
                        max(
                            [0]
                            + [
                                v + scores[capacity - s]
                                for s, v in eligible
                                if s <= capacity
                            ]
                        )
                    )
            return [n if n < 999 else 0 for n in scores]

        examples = [
            ([], [], 3),
            ([1], [1], 0),
            ([1, 1, 1, 1, 1], [3, 1, 4, 2, 7], 4),
            ([1, 2, 3], [3, 4, 10], 8),
            ([7, 3, 4, 3, 3, 2], [4, 7, 3, 6, 5, 9], 10),
            ([5, 5, 4, 2, 2, 8, 1], [1, 2, 4, 5, 9, 10, 18], 12),
            ([4, 7, 8, 9, 10], [-10, -5, -9, -3, -2], 20),
            ([6, 6, 4, 4, 5, 14], [1, 3, 8, 9, 2, 12], 10),
        ]
        examples += [
            (
                [rng.randrange(1, 9) for _ in range(n)],
                [rng.randrange(-5, 20) for _ in range(n)],
                cap,
            )
            for n, cap in ((3, 7), (6, 6), (7, 10), (9, 15), (12, 20), (12, 19))
        ]
        if kind == "bins":
            examples += bin_examples
        samples = bind_samples(columns, [(a, b, len(a), cap) for a, b, cap in examples])
        for name, desc, pick, tail in options:
            yield Exercise(
                f"allocation-{kind}-{name}",
                domain,
                f"There are N items (0..12) with integer SIZE in 1..20 and integer VALUE in -99..99. CAP is 0..20. {doc} {desc}",
                columns,
                NUM,
                work,
                body + [tail],
                cases_for(
                    samples, lambda row: pick(oracle(*row.values()), row["L-CAP"])
                ),
            )


def grids(rng):
    domain = "grid traversal and propagation"
    columns = fields(("CELLS", ARR), ("STEPS", IDX), ("LIMIT", NUM))
    work = storage(
        "WS-I",
        "WS-J",
        "WS-P",
        "WS-Q",
        "WS-R",
        "WS-C",
        "WS-DR",
        "WS-DC",
        "WS-K",
        "WS-N",
        "WS-A",
        "WS-B",
        "WS-M",
        "WS-SUM",
        "WS-CNT",
        "WS-CHANGE",
        decl=NUM,
    )
    work += ["01 WS-STATE.", f"   05 WS-D {ARR}."]
    examples = [
        ([0] * 12, 0, 0),
        ([0] * 12, 6, 0),
        (list(range(12)), 8, 10),
        (list(range(11, -1, -1)), 4, 10),
        ([-1, -1, 0, 1] * 3, 5, 0),
        ([1] * 12, 14, 0),
        ([0, 0, 8, 0, 3, 8, 3, 0, 0, 0, 3, 0], 4, 4),
        ([0, 2, 1, 0, 2, 0, 2, 1, 0, 1, 2, 0], 3, 2),
    ]
    examples += [
        (
            [rng.randrange(-5, 8) for _ in range(12)],
            rng.randrange(1, 13),
            rng.randrange(-2, 8),
        )
        for _ in range(7)
    ]
    examples.extend(
        [
            ([0, 9, 0, 9, 9, 9, 9, 9, 9, 9, 9, 9], 7, 4),
            ([0, 9, 9, 9, 9, 0, 9, 9, 9, 9, 9, 9], 7, 4),
            ([9, 1, 9, 9, 2, 9, 9, 9, 2, 2, 9, 9], 7, 4),
        ]
    )
    samples = bind_samples(columns, examples)
    coords = [
        "COMPUTE WS-R = FUNCTION INTEGER((WS-I - 1) / 4)",
        "COMPUTE WS-C = FUNCTION MOD(WS-I - 1, 4)",
    ]
    distance = [
        "COMPUTE WS-DR = FUNCTION ABS(WS-R - FUNCTION INTEGER((WS-J - 1) / 4))",
        "COMPUTE WS-DC = FUNCTION ABS(WS-C - FUNCTION MOD(WS-J - 1, 4))",
    ]
    for variant in range(4):
        moves = [("right", 0, 1), ("down", 1, 0)]
        if variant % 2:
            moves.append(("down-right", 1, 1))
        if variant >= 2:
            moves.append(("two cells right", 0, 2))
        additions = []
        for _, dr, dc in moves:
            condition = f"WS-R >= {dr} AND WS-C >= {dc}"
            additions += when(
                condition, [f"ADD WS-D(WS-I - {4 * dr + dc}) TO WS-D(WS-I)"]
            )
        init = loop("WS-I", "12", ["MOVE 0 TO WS-D(WS-I)"])
        scan = when("L-CELLS(1) <= L-LIMIT", ["MOVE 1 TO WS-D(1)"]) + loop(
            "WS-I",
            "12",
            [*coords, *when("L-CELLS(WS-I) <= L-LIMIT", additions)],
            start="2",
        )

        def paths(cells, steps, limit):
            visit = [0] * 12

            def trace(i):
                if cells[i] > limit:
                    return
                visit[i] += 1
                r, c = divmod(i, 4)
                for _, dr, dc in moves:
                    if r + dr < 3 and c + dc < 4:
                        trace((r + dr) * 4 + c + dc)

            trace(0)
            return visit

        yield from reports(
            domain,
            "grid-path",
            "CELLS is a 3 by 4 grid in row order. Start at the top left. Cells exceeding LIMIT are blocked. "
            "Allowed moves are "
            + ", ".join(label for label, _, _ in moves)
            + ". A move tests its landing cell only. Count paths from the start, including the empty path at the start if open. STEPS is unused.",
            columns,
            work,
            init + scan,
            samples,
            paths,
            [
                (
                    "exit",
                    "Return the count at bottom right.",
                    NUM,
                    ["MOVE WS-D(12) TO RESULT"],
                    lambda r: r[-1],
                ),
                (
                    "reach",
                    "Return how many cells have at least one path.",
                    NUM,
                    [
                        "MOVE 0 TO RESULT",
                        *loop(
                            "WS-I", "12", when("WS-D(WS-I) > 0", ["ADD 1 TO RESULT"])
                        ),
                    ],
                    lambda r: sum(x > 0 for x in r),
                ),
                (
                    "paths",
                    "Return the sum of path counts over all cells.",
                    NUM,
                    [
                        "MOVE 0 TO RESULT",
                        *loop("WS-I", "12", ["ADD WS-D(WS-I) TO RESULT"]),
                    ],
                    sum,
                ),
                (
                    "table",
                    "Return all twelve counts in row order.",
                    ARR,
                    loop("WS-I", "12", ["MOVE WS-D(WS-I) TO RESULT(WS-I)"]),
                    lambda r: r,
                ),
            ],
        )
        diagonal = variant % 2
        strict = variant // 2
        near = "FUNCTION MAX(WS-DR, WS-DC) = 1" if diagonal else "WS-DR + WS-DC = 1"
        allowed = "<" if strict else "<="
        init = loop("WS-I", "12", ["MOVE -1 TO WS-D(WS-I)"])
        propagation = ["MOVE 0 TO WS-D(1)"]
        spread_inner = [
            *coords,
            *loop(
                "WS-J",
                "12",
                when(
                    "WS-D(WS-J) = WS-K - 1",
                    [
                        *distance,
                        *when(near, ["MOVE WS-K TO WS-D(WS-I)", "EXIT PERFORM"]),
                    ],
                ),
            ),
        ]
        propagation += loop(
            "WS-K",
            "L-STEPS",
            loop(
                "WS-I",
                "12",
                when(
                    f"WS-D(WS-I) < 0 AND L-CELLS(WS-I) {allowed} L-LIMIT", spread_inner
                ),
            ),
        )

        def spread(cells, steps, limit):
            frontier = deque([0])
            reached = {0: 0}
            while frontier:
                i = frontier.popleft()
                if reached[i] == steps:
                    continue
                ir, ic = divmod(i, 4)
                for j, v in enumerate(cells):
                    jr, jc = divmod(j, 4)
                    span = abs(ir - jr), abs(ic - jc)
                    if (
                        (max(span) if diagonal else sum(span)) == 1
                        and j not in reached
                        and v <= limit - strict
                    ):
                        reached[j] = reached[i] + 1
                        frontier.append(j)
            return [reached.get(i, -1) for i in range(12)]

        yield from reports(
            domain,
            "grid-spread",
            f"In a 3 by 4 row-major grid, cell 1 is active at time zero regardless of its value. At each step spread to {'side and corner' if diagonal else 'side'} neighbors "
            f"with value {'strictly below' if strict else 'at most'} LIMIT. Activation is permanent. Stop after STEPS (0..20).",
            columns,
            work,
            init + propagation,
            samples,
            spread,
            [
                (
                    "target",
                    "Return activation time of cell 12, or -1 if unreached.",
                    NUM,
                    ["MOVE WS-D(12) TO RESULT"],
                    lambda r: r[-1],
                ),
                (
                    "reach",
                    "Return the number of active cells.",
                    NUM,
                    [
                        "MOVE 0 TO RESULT",
                        *loop(
                            "WS-I", "12", when("WS-D(WS-I) >= 0", ["ADD 1 TO RESULT"])
                        ),
                    ],
                    lambda r: sum(x >= 0 for x in r),
                ),
                (
                    "time",
                    "Sum activation times of all active cells.",
                    NUM,
                    [
                        "MOVE 0 TO RESULT",
                        *loop(
                            "WS-I",
                            "12",
                            when("WS-D(WS-I) >= 0", ["ADD WS-D(WS-I) TO RESULT"]),
                        ),
                    ],
                    lambda r: sum(x for x in r if x >= 0),
                ),
                (
                    "table",
                    "Return all activation times in row order, using -1 for unreached.",
                    ARR,
                    loop("WS-I", "12", ["MOVE WS-D(WS-I) TO RESULT(WS-I)"]),
                    lambda r: r,
                ),
            ],
        )
        avoid = variant >= 2
        init = loop("WS-J", "12", ["MOVE 0 TO WS-D(WS-J)"]) + [
            "MOVE 1 TO WS-I WS-D(1)",
            "MOVE 0 TO WS-N",
            "MOVE L-CELLS(1) TO WS-SUM",
        ]
        selector = "WS-P = 0"
        comparison = "L-CELLS(WS-J) " + (">" if diagonal else "<") + " L-CELLS(WS-P)"
        scan = loop(
            "WS-J",
            "12",
            [
                *distance,
                *when(
                    "WS-DR + WS-DC = 1 AND L-CELLS(WS-J) <= L-LIMIT"
                    + (" AND WS-D(WS-J) = 0" if avoid else ""),
                    when(
                        selector,
                        ["MOVE WS-J TO WS-P"],
                        when(comparison, ["MOVE WS-J TO WS-P"]),
                    ),
                ),
            ],
        )
        step = [
            *coords,
            "MOVE 0 TO WS-P",
            *scan,
            *when("WS-P = 0", ["EXIT PERFORM"]),
            "MOVE WS-P TO WS-I",
            "MOVE 1 TO WS-D(WS-I)",
            "ADD 1 TO WS-N",
            "ADD L-CELLS(WS-I) TO WS-SUM",
        ]

        def walk(cells, steps, limit):
            route = [0]
            for _ in range(steps):
                ir, ic = divmod(route[-1], 4)
                choices = [
                    j
                    for j, value in enumerate(cells)
                    if value <= limit
                    and (not avoid or j not in route)
                    and abs(ir - j // 4) + abs(ic - j % 4) == 1
                ]
                if not choices:
                    break
                route.append(
                    min(choices, key=lambda j: ((-1 if diagonal else 1) * cells[j], j))
                )
            return route[-1] + 1, len(route) - 1, sum(cells[j] for j in route)

        yield from reports(
            domain,
            "grid-walk",
            f"Start at cell 1 of a 3 by 4 row-major grid. Values are integers in -9999..9999. At each move, consider side neighbors with value at most LIMIT. "
            f"{'Exclude visited cells.' if avoid else 'Revisits are allowed.'} Choose the {'largest' if diagonal else 'smallest'} value, breaking ties by lowest cell index. "
            "Stop after STEPS (0..20) or when no move exists.",
            columns,
            work,
            init + loop("WS-K", "L-STEPS", step),
            samples,
            walk,
            [
                (
                    "position",
                    "Return the one-based final cell index.",
                    NUM,
                    ["MOVE WS-I TO RESULT"],
                    lambda r: r[0],
                ),
                (
                    "moves",
                    "Return the number of moves executed.",
                    NUM,
                    ["MOVE WS-N TO RESULT"],
                    lambda r: r[1],
                ),
                (
                    "sum",
                    "Sum cell values on the route, including the start and counting repeated visits.",
                    NUM,
                    ["MOVE WS-SUM TO RESULT"],
                    lambda r: r[2],
                ),
            ],
        )


def intervals(rng):
    domain = "circular intervals"
    columns = fields(("STARTS", ARR), ("ENDS", ARR), ("N", IDX), ("PERIOD", IDX))
    examples = [
        ([], [], 7),
        ([0], [0], 1),
        ([0], [0], 8),
        ([7], [2], 8),
        ([1], [4], 9),
        ([0, 3, 5], [2, 7, 1], 8),
        ([2, 2, 2], [4, 4, 5], 8),
        ([1, 3, 5, 7], [2, 4, 6, 0], 8),
        ([3, 8, 1, 9], [1, 8, 5, 2], 10),
    ]
    for n, p in ((2, 4), (5, 6), (7, 8), (9, 10), (12, 12)):
        examples.append(
            (
                [rng.randrange(p) for _ in range(n)],
                [rng.randrange(p) for _ in range(n)],
                p,
            )
        )
    samples = bind_samples(columns, [(a, b, len(a), p) for a, b, p in examples])
    work = storage(
        "WS-I",
        "WS-J",
        "WS-K",
        "WS-D",
        "WS-LEN",
        "WS-OFF",
        "WS-C",
        "WS-X",
        "WS-HIGH",
        "WS-TOTAL",
        decl=NUM,
    )
    work += ["01 WS-COVER.", f"   05 WS-N {ARR}."]
    for variant in range(4):
        include = variant % 2
        full = variant >= 2
        span = [
            "COMPUTE WS-D = FUNCTION MOD(L-ENDS(WS-J) - L-STARTS(WS-J), L-PERIOD)",
            f"COMPUTE WS-LEN = FUNCTION MIN(L-PERIOD, WS-D + {include})",
        ]
        if full:
            span += when("WS-D = 0", ["MOVE L-PERIOD TO WS-LEN"])
        coverage = loop(
            "WS-I",
            "L-PERIOD",
            [
                "MOVE 0 TO WS-C",
                *loop(
                    "WS-J",
                    "L-N",
                    [
                        *span,
                        "COMPUTE WS-OFF = FUNCTION MOD(WS-I - 1 - L-STARTS(WS-J), L-PERIOD)",
                        *when("WS-OFF < WS-LEN", ["ADD 1 TO WS-C"]),
                    ],
                ),
                "MOVE WS-C TO WS-N(WS-I)",
            ],
        )
        rule = "The clock has PERIOD ticks (1..12), numbered from zero. Each of N intervals (0..12) walks forward from START to END, wrapping if needed. "
        rule += "Include the end tick. " if include else "Exclude the end tick. "
        if full:
            rule += "Equal endpoints mean one full revolution. "
        else:
            rule += "For equal endpoints, " + (
                "cover only that tick. " if include else "cover no ticks. "
            )

        def oracle(starts, ends, n, period):
            ticks = [0] * period
            for a, b in zip(starts, ends):
                length = (b - a) % period
                length = period if full and a == b else length + include
                for k in range(length):
                    ticks[(a + k) % period] += 1
            return ticks

        state = [
            "MOVE 0 TO WS-X WS-HIGH WS-TOTAL",
            *loop(
                "WS-I",
                "2 * L-PERIOD",
                [
                    "COMPUTE WS-K = 1 + FUNCTION MOD(WS-I - 1, L-PERIOD)",
                    *when(
                        "WS-N(WS-K) = 0",
                        [
                            "ADD 1 TO WS-X",
                            "COMPUTE WS-HIGH = FUNCTION MIN(L-PERIOD, FUNCTION MAX(WS-HIGH, WS-X))",
                        ],
                        ["MOVE 0 TO WS-X"],
                    ),
                ],
            ),
        ]
        yield from reports(
            domain,
            "clock-coverage",
            rule,
            columns,
            work,
            coverage,
            samples,
            oracle,
            [
                (
                    "total",
                    "Count ticks covered by exactly one interval.",
                    NUM,
                    [
                        "MOVE 0 TO RESULT",
                        *loop(
                            "WS-I",
                            "L-PERIOD",
                            when("WS-N(WS-I) = 1", ["ADD 1 TO RESULT"]),
                        ),
                    ],
                    lambda r: r.count(1),
                ),
                (
                    "peak",
                    "Return the maximum number of intervals covering a single tick.",
                    NUM,
                    [
                        "MOVE 0 TO RESULT",
                        *loop(
                            "WS-I",
                            "L-PERIOD",
                            ["COMPUTE RESULT = FUNCTION MAX(RESULT, WS-N(WS-I))"],
                        ),
                    ],
                    max,
                ),
            ],
        )
        yield from reports(
            domain,
            "clock-gaps",
            rule,
            columns,
            work,
            coverage + state,
            samples,
            oracle,
            [
                (
                    "longest",
                    "Return the longest run of uncovered ticks, allowing wraparound and at most one revolution.",
                    NUM,
                    ["MOVE WS-HIGH TO RESULT"],
                    lambda r: max(
                        (
                            k
                            for k in range(len(r) + 1)
                            if "0" * k in "".join("0" if x == 0 else "1" for x in r * 2)
                        ),
                        default=0,
                    ),
                ),
                (
                    "starts",
                    "Count transitions from a covered tick to an uncovered next tick, including across wraparound.",
                    NUM,
                    [
                        "MOVE 0 TO RESULT",
                        *loop(
                            "WS-I",
                            "L-PERIOD",
                            [
                                "COMPUTE WS-K = 1 + FUNCTION MOD(WS-I, L-PERIOD)",
                                *when(
                                    "WS-N(WS-I) > 0 AND WS-N(WS-K) = 0",
                                    ["ADD 1 TO RESULT"],
                                ),
                            ],
                        ),
                    ],
                    lambda r: sum(a > 0 and b == 0 for a, b in zip(r, r[1:] + r[:1])),
                ),
            ],
        )


def catalog():
    for index, generator in enumerate(
        (scanning, events, decimals, searching, optimization, buffers, grids, intervals)
    ):
        yield from generator(random.Random(3200 + index))
