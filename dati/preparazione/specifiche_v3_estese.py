"""Additional COBOL tasks and independent Python oracles."""

import random
from collections import deque
from datetime import date, timedelta
from itertools import accumulate, product

from specifiche_v3 import ARRAY, INDEX, SCALAR, Exercise, cases_for, compare

WIDE = "PIC S9(9)"
TABLE = f"OCCURS 12 TIMES {WIDE}"
BOUNDS = ((">", "above"), (">=", "at or above"), ("<", "below"), ("<=", "at or below"))


def loop(index, limit, code, start="1"):
    return [
        f"PERFORM VARYING {index} FROM {start} BY 1 UNTIL {index} > {limit}",
        *("    " + line for line in code),
        "END-PERFORM",
    ]


def when(condition, yes, no=()):
    code = [f"IF {condition}", *("    " + line for line in yes)]
    if no:
        code.extend(["ELSE", *("    " + line for line in no)])
    return [*code, "END-IF"]


def storage(*names, decl=WIDE):
    return [f"01 {name} {decl}." for name in names]


def fields(*columns):
    return [(f"L-{name}", decl) for name, decl in columns]


def bind_samples(columns, samples):
    names = [name for name, _ in columns]
    return list(
        {
            repr(row): row
            for sample in samples
            for row in [dict(zip(names, sample, strict=True))]
        }.values()
    )


def aggregates():
    return [
        (
            "sum",
            "Return the sum of qualifying values.",
            ["ADD WS-V TO RESULT"],
            [],
            sum,
        ),
        (
            "count",
            "Return the number of qualifying values.",
            ["ADD 1 TO RESULT"],
            [],
            len,
        ),
        (
            "index-sum",
            "Return the sum of their original one-based positions.",
            ["ADD WS-I TO RESULT"],
            [],
            None,
        ),
        (
            "range",
            "Return the difference between the largest and smallest qualifying values, or zero if none.",
            [
                *when(
                    "WS-SEEN = 0", ["MOVE WS-V TO WS-MIN WS-MAX", "MOVE 1 TO WS-SEEN"]
                ),
                "COMPUTE WS-MIN = FUNCTION MIN(WS-MIN WS-V)",
                "COMPUTE WS-MAX = FUNCTION MAX(WS-MAX WS-V)",
            ],
            ["COMPUTE RESULT = WS-MAX - WS-MIN"],
            lambda values: max(values) - min(values) if values else 0,
        ),
        (
            "running",
            "Return the running subtotal at each input position, including positions that do not qualify. "
            "Fill unused positions with zero.",
            ["ADD WS-V TO WS-SUM"],
            [],
            None,
        ),
        (
            "index-first",
            "Return the one-based position of the first qualifying entry, or zero if none.",
            ["MOVE WS-I TO RESULT", "EXIT PERFORM"],
            [],
            None,
        ),
        (
            "index-last",
            "Return the one-based position of the last qualifying entry, or zero if none.",
            ["MOVE WS-I TO RESULT"],
            [],
            None,
        ),
    ]


def summarize(name, calculate, selected):
    if name == "running":
        return list(accumulate(v if accepted else 0 for accepted, v in selected))
    positions = [i for i, (accepted, _) in enumerate(selected, 1) if accepted]
    if name == "index-sum":
        return sum(positions)
    if name == "index-first":
        return positions[0] if positions else 0
    if name == "index-last":
        return positions[-1] if positions else 0
    return calculate([v for accepted, v in selected if accepted])


def reduction(name, setup, condition, steps, finish, index_limit):
    running = name == "running"
    declarations = storage("WS-I", "WS-V")
    if name == "range":
        declarations += storage("WS-MIN", "WS-MAX", "WS-SEEN")
    if running:
        declarations += storage("WS-SUM")
        init = ["MOVE 0 TO WS-SUM", *loop("WS-I", "12", ["MOVE 0 TO RESULT(WS-I)"])]
    else:
        init = ["MOVE 0 TO RESULT"]
    inner = [*setup, *when(condition, steps)]
    if running:
        inner.append("MOVE WS-SUM TO RESULT(WS-I)")
    return declarations, [*init, *loop("WS-I", index_limit, inner), *finish]


def keyed_reductions(rng):
    columns = fields(
        ("KEYS", ARRAY),
        ("AMOUNTS", ARRAY),
        ("SIZE", INDEX),
        ("KEY", SCALAR),
        ("EDGE", SCALAR),
    )
    examples = [
        ([1, 1, 2, 1, 0, 2], [4, -5, 6, 0, 4, 6]),
        ([2, 2, 1, 3], [0, 0, 5, -2]),
        ([0, 0, 0, 1], [-3, 5, 7, 9]),
        ([2] * 12, [1, -1, 2, -2, 3, -3, 4, -4, 5, -5, 6, -6]),
        ([1, 2, 3], [3, 2, 1]),
        ([2], [5]),
    ]
    examples += [
        ([rng.randint(-3, 4) for _ in range(n)], [rng.randint(-8, 8) for _ in range(n)])
        for n in (0, 1, 2, 4, 6, 9, 12)
    ]
    samples = bind_samples(
        columns,
        [
            (keys, amounts, len(keys), 2 if i % 2 else 1, (0, 4, 5)[i % 3])
            for i, (keys, amounts) in enumerate(examples)
        ],
    )
    selectors = [
        (
            "same-key",
            "whose code is KEY",
            "L-KEYS(WS-I) = L-KEY",
            lambda k, key: k == key,
        ),
        (
            "different-key",
            "whose code differs from KEY",
            "L-KEYS(WS-I) NOT = L-KEY",
            lambda k, key: k != key,
        ),
        (
            "key-below",
            "whose code is smaller than KEY",
            "L-KEYS(WS-I) < L-KEY",
            lambda k, key: k < key,
        ),
        (
            "key-above",
            "whose code is greater than KEY",
            "L-KEYS(WS-I) > L-KEY",
            lambda k, key: k > key,
        ),
        (
            "same-parity",
            "whose code has the same parity as KEY",
            "FUNCTION MOD(L-KEYS(WS-I), 2) = FUNCTION MOD(L-KEY, 2)",
            lambda k, key: (k - key) % 2 == 0,
        ),
    ]
    for (selector, description, predicate, selects), (
        name,
        output,
        steps,
        finish,
        calculate,
    ), (op, direction) in product(selectors, aggregates(), BOUNDS):

        def oracle(row, selects=selects, op=op, calculate=calculate, name=name):
            keys, amounts, _, key, edge = row.values()
            return summarize(
                name,
                calculate,
                [
                    (selects(k, key) and compare(v, edge, op), v)
                    for k, v in zip(keys, amounts)
                ],
            )

        rule = (
            "Process the first SIZE records (0 to 12) given as parallel KEYS and AMOUNTS. "
            f"A record qualifies if it is one {description} and its amount is {direction} EDGE. "
            f"The qualifying value is the record's signed amount. {output}"
        )
        decl, code = reduction(
            name,
            ["MOVE L-AMOUNTS(WS-I) TO WS-V"],
            f"{predicate}\n        AND WS-V {op} L-EDGE",
            steps,
            finish,
            "L-SIZE",
        )
        yield Exercise(
            f"record-{selector}-{name}",
            "keyed record reductions",
            rule,
            columns,
            TABLE if name == "running" else WIDE,
            decl,
            code,
            cases_for(samples, oracle),
        )


def interval_reductions(rng):
    columns = fields(
        ("STARTS", ARRAY),
        ("ENDS", ARRAY),
        ("SIZE", INDEX),
        ("LEFT", SCALAR),
        ("RIGHT", SCALAR),
        ("EDGE", SCALAR),
    )
    examples = [
        ([0, 1, 2, 4, 8, 2], [0, 4, 7, 9, 10, 3], 2, 7, 2),
        ([-10, -2, 0, 1, 2, 9], [-3, 0, 5, 8, 9, 9], -1, 4, 0),
        ([0, 3, -1], [4, 5, 2], 4, 7, 3),
        ([0, 2, 4], [2, 4, 6], 2, 4, 0),
        ([-2, -1, 3], [2, 1, 3], 0, 0, 0),
        ([0, 0, 0], [1, 2, 3], -4, -1, 1),
        ([0, 2, 4, 6], [1, 3, 5, 7], 10, 11, 0),
    ]
    for n in (0, 1, 2, 4, 5, 8, 11, 12):
        start = [rng.randint(-10, 10) for _ in range(n)]
        stop = [a + rng.randint(0, 8) for a in start]
        low = rng.randint(-7, 7)
        examples.append((start, stop, low, low + rng.randint(0, 7), rng.randint(0, 4)))
    samples = bind_samples(
        columns, [(a, b, len(a), lo, hi, edge) for a, b, lo, hi, edge in examples]
    )
    metrics = [
        (
            "intersection",
            "the length of its intersection with the query interval",
            "FUNCTION MAX(0, FUNCTION MIN(L-ENDS(WS-I), L-RIGHT)\n"
            "               - FUNCTION MAX(L-STARTS(WS-I), L-LEFT))",
            lambda a, b, lo, hi: max(0, min(b, hi) - max(a, lo)),
        ),
        (
            "outside",
            "the length of the part of the record interval outside the query interval",
            "L-ENDS(WS-I) - L-STARTS(WS-I) - FUNCTION MAX(0,\n"
            "        FUNCTION MIN(L-ENDS(WS-I), L-RIGHT)\n"
            "        - FUNCTION MAX(L-STARTS(WS-I), L-LEFT))",
            lambda a, b, lo, hi: b - a - max(0, min(b, hi) - max(a, lo)),
        ),
        (
            "start-offset",
            "the absolute distance from its start to the start of the query",
            "FUNCTION ABS(L-STARTS(WS-I) - L-LEFT)",
            lambda a, b, lo, hi: abs(a - lo),
        ),
        (
            "end-offset",
            "the absolute distance from its end to the end of the query",
            "FUNCTION ABS(L-ENDS(WS-I) - L-RIGHT)",
            lambda a, b, lo, hi: abs(b - hi),
        ),
        (
            "duration-delta",
            "its length minus the query length",
            "L-ENDS(WS-I) - L-STARTS(WS-I) - (L-RIGHT - L-LEFT)",
            lambda a, b, lo, hi: b - a - (hi - lo),
        ),
    ]
    for (label, description, expr, metric), (name, output, steps, finish, calculate), (
        op,
        direction,
    ) in product(metrics, aggregates(), BOUNDS):

        def oracle(row, metric=metric, op=op, name=name, calculate=calculate):
            a, b, _, lo, hi, edge = row.values()
            values = [metric(x, y, lo, hi) for x, y in zip(a, b)]
            return summarize(
                name, calculate, [(compare(v, edge, op), v) for v in values]
            )

        decl, code = reduction(
            name,
            ["COMPUTE WS-V = " + expr],
            f"WS-V {op} L-EDGE",
            steps,
            finish,
            "L-SIZE",
        )
        yield Exercise(
            f"interval-{label}-{name}",
            "interval sets",
            "Read the first SIZE half-open intervals (0 to 12) given in STARTS and ENDS. "
            "The query is the half-open interval [LEFT, RIGHT). Every endpoint pair is ordered "
            f"and equal endpoints are permitted. A record's value is {description}. "
            f"Qualify records whose value is {direction} EDGE. {output}",
            columns,
            TABLE if name == "running" else WIDE,
            decl,
            code,
            cases_for(samples, oracle),
        )


def calendar_rules(rng):
    columns = fields(
        ("DATES", "OCCURS 12 TIMES PIC 9(8)"),
        ("SIZE", INDEX),
        ("REFERENCE", "PIC 9(8)"),
        ("EDGE", SCALAR),
    )
    anchor = date(2024, 2, 29)

    def packed(value):
        return value.year * 10000 + value.month * 100 + value.day

    def unpacked(value):
        return date(value // 10000, value // 100 % 100, value % 100)

    examples = [
        (anchor, [], 0),
        (anchor, [-1, 0, 1, 2, -30], 2),
        (date(2023, 12, 31), [-9, -1, 0, 1, 2, 31], 0),
        (date(2000, 1, 1), [-366, -1, 0, 1, 29, 59, 365], 29),
        (date(2100, 3, 1), [-59, -30, -1, 0, 1, 7, 90], 1),
        (date(2025, 1, 7), [0, 1, 2, 3, 4, 5, 6], 5),
        (date(2024, 12, 30), [-32, -5, 0, 1, 2, 3, 4, 6], 2),
        (date(2025, 2, 14), [-75, -46, -15, 0, 1, 13, 14, 26], 14),
        (date(2024, 1, 31), [-7, -2, -1, 0, 11, 29, 30, 31, 60], 0),
    ]
    for n in (1, 4, 8, 12):
        examples.append(
            (
                anchor,
                [rng.randint(-90, 90) for _ in range(n)],
                rng.choice([0, 2, 5, 31]),
            )
        )
    samples = bind_samples(
        columns,
        [
            (
                [packed(d + timedelta(days=x)) for x in offsets],
                len(offsets),
                packed(d),
                edge,
            )
            for d, offsets, edge in examples
        ],
    )
    metrics = [
        (
            "days",
            "the signed day offset from REFERENCE",
            [
                "COMPUTE WS-V = FUNCTION INTEGER-OF-DATE(L-DATES(WS-I))\n"
                "       - FUNCTION INTEGER-OF-DATE(L-REFERENCE)"
            ],
            lambda d, ref: (d - ref).days,
        ),
        (
            "months",
            "the signed difference in calendar month numbers, ignoring day of month",
            [
                "COMPUTE WS-V = 12 * (FUNCTION NUMVAL(L-DATES(WS-I)(1:4))\n"
                "       - FUNCTION NUMVAL(L-REFERENCE(1:4)))\n"
                "       + FUNCTION NUMVAL(L-DATES(WS-I)(5:2))\n"
                "       - FUNCTION NUMVAL(L-REFERENCE(5:2))"
            ],
            lambda d, ref: 12 * (d.year - ref.year) + d.month - ref.month,
        ),
        (
            "weekday",
            "its ISO weekday number, with Monday 1 through Sunday 7",
            [
                "COMPUTE WS-V = FUNCTION MOD(\n"
                "      FUNCTION INTEGER-OF-DATE(L-DATES(WS-I)) - 1, 7) + 1"
            ],
            lambda d, ref: d.isoweekday(),
        ),
        (
            "monthday",
            "its one-based day of the month",
            ["MOVE L-DATES(WS-I)(7:2) TO WS-V"],
            lambda d, ref: d.day,
        ),
        (
            "ordinal",
            "its one-based day of the year",
            [
                "COMPUTE WS-V = FUNCTION INTEGER-OF-DATE(L-DATES(WS-I))\n"
                "       - FUNCTION INTEGER-OF-DATE(\n"
                "         FUNCTION NUMVAL(L-DATES(WS-I)(1:4)) * 10000 + 101) + 1"
            ],
            lambda d, ref: d.timetuple().tm_yday,
        ),
    ]
    for (label, description, setup, metric), (name, output, steps, finish, calculate), (
        op,
        direction,
    ) in product(metrics, aggregates(), BOUNDS):

        def oracle(row, metric=metric, op=op, name=name, calculate=calculate):
            dates, _, ref, edge = row.values()
            values = [metric(unpacked(d), unpacked(ref)) for d in dates]
            return summarize(
                name, calculate, [(compare(v, edge, op), v) for v in values]
            )

        decl, code = reduction(
            name, setup, f"WS-V {op} L-EDGE", steps, finish, "L-SIZE"
        )
        yield Exercise(
            f"dates-{label}-{name}",
            "calendar records",
            f"Read the first SIZE dates (0 to 12) and a reference date. All dates are valid "
            f"Gregorian YYYYMMDD values in 1900..2199. A date's value is {description}. "
            f"Qualify those whose value is {direction} EDGE. {output}",
            columns,
            TABLE if name == "running" else WIDE,
            decl,
            code,
            cases_for(samples, oracle),
        )


def ledger_rules(rng):
    columns = fields(
        ("QUANTITY", ARRAY),
        ("PRICES", ARRAY),
        ("SIZE", INDEX),
        ("RATE", INDEX),
        ("EDGE", SCALAR),
    )
    examples = [
        ([0, 1, 2, 3], [0, 449, 450, 451], 10, 450),
        ([2, 3, 4, 5], [21, 25, 30, 40], 20, 100),
        ([4, 4, 8, 10], [50, 100, 30, 24], 5, 200),
        ([2, 2, 1, 3], [20, 30, 30, 80], 50, 30),
        ([0, 1, 2, 1], [1, 21, 199, 500], 0, 0),
        ([1, 1, 1, 2], [5, 10, 15, 20], 33, 5),
        ([1, 2, 3], [7, 11, 13], 100, 11),
        ([12] * 12, [200] * 12, 100, 1200),
    ]
    for n in (0, 1, 3, 6, 9, 12):
        examples.append(
            (
                [rng.randrange(10) for _ in range(n)],
                [rng.randrange(250) for _ in range(n)],
                rng.randrange(101),
                rng.choice((0, 100, 200, 500)),
            )
        )
    # RATE needs three digits for the 100 percent boundary.
    columns[3] = ("L-RATE", "PIC 9(3)")
    samples = bind_samples(columns, [(q, p, len(q), r, e) for q, p, r, e in examples])
    metrics = [
        ("gross", "quantity times the unit price", [], lambda gross, q, p, r: gross),
        (
            "rebate",
            "the REBATE of RATE percent of gross, rounded down to whole cents",
            ["COMPUTE WS-V = FUNCTION INTEGER(WS-V * L-RATE / 100)"],
            lambda gross, q, p, r: gross * r // 100,
        ),
        (
            "net",
            "gross minus a rebate of RATE percent of gross. Round the rebate down first",
            ["COMPUTE WS-V = WS-V - FUNCTION INTEGER(WS-V * L-RATE / 100)"],
            lambda gross, q, p, r: gross - gross * r // 100,
        ),
        (
            "taxed",
            "gross plus tax of RATE percent of gross. Round the tax up to whole cents",
            ["COMPUTE WS-V = WS-V - FUNCTION INTEGER(0 - WS-V * L-RATE / 100)"],
            lambda gross, q, p, r: gross + (gross * r + 99) // 100,
        ),
        (
            "unit-round",
            "quantity times the discounted unit price. Round the discounted unit price down before multiplying",
            [
                "COMPUTE WS-V = L-QUANTITY(WS-I) * FUNCTION INTEGER(\n"
                "      L-PRICES(WS-I) * (100 - L-RATE) / 100)"
            ],
            lambda gross, q, p, r: q * (p * (100 - r) // 100),
        ),
        (
            "basis-delta",
            "the difference between gross and a target of RATE cents per unit",
            ["COMPUTE WS-V = WS-V - L-QUANTITY(WS-I) * L-RATE"],
            lambda gross, q, p, r: gross - q * r,
        ),
    ]
    for (label, description, setup, metric), (name, output, steps, finish, calculate), (
        op,
        direction,
    ) in product(metrics, aggregates(), BOUNDS):

        def oracle(row, metric=metric, op=op, name=name, calculate=calculate):
            counts, prices, _, r, edge = row.values()
            values = [metric(q * p, q, p, r) for q, p in zip(counts, prices)]
            return summarize(
                name, calculate, [(compare(v, edge, op), v) for v in values]
            )

        decl, code = reduction(
            name,
            ["COMPUTE WS-V = L-QUANTITY(WS-I) * L-PRICES(WS-I)", *setup],
            f"WS-V {op} L-EDGE",
            steps,
            finish,
            "L-SIZE",
        )
        yield Exercise(
            f"invoice-{label}-{name}",
            "invoice line rules",
            "Read the first SIZE lines (0 to 12) in QUANTITY and PRICES. Quantities are in 0..99 "
            "and unit prices are in 0..9999 cents. RATE is in 0..100. Use integer cents throughout. "
            f"The value of each line is {description}. Qualify lines whose value is {direction} EDGE. {output}",
            columns,
            TABLE if name == "running" else WIDE,
            decl,
            code,
            cases_for(samples, oracle),
        )


def queue_rules(rng):
    columns = fields(("EVENTS", ARRAY), ("SIZE", INDEX), ("CAP", INDEX))
    examples = [
        ([], 3),
        ([1, 0, 0], 1),
        ([4, 3, 2, 1, 0, 0, 0], 2),
        ([8, 12, 0, 0, 9, 10, 0], 1),
        ([1, 2, 3, 0, 0, 0, 4, 0], 3),
        ([1, 0, 2, 0, 3, 0, 4, 0], 3),
        ([7, 6, 5, 4, 3, 2, 0, 0, 0, 0, 0, 0], 5),
        ([9, 9, 3, 9, 9, 9, 0, 0, 0, 0, 0, 0], 6),
        ([0] * 12, 5),
        ([3] * 12, 6),
    ]
    examples += [
        ([rng.choice((0, 0, 0, 1, 4, 8, -2, -3)) for _ in range(n)], cap)
        for n, cap in ((3, 2), (5, 4), (9, 2), (12, 4), (12, 6))
    ]
    samples = bind_samples(
        columns, [(events, len(events), cap) for events, cap in examples]
    )
    outputs = [
        (
            "removed-sum",
            "Return the sum of removed values.",
            ["ADD WS-V TO RESULT"],
            [],
            lambda removed, lost, sizes, queue: sum(removed),
        ),
        (
            "removed-count",
            "Return the number of successful removals.",
            ["ADD 1 TO RESULT"],
            [],
            lambda removed, lost, sizes, queue: len(removed),
        ),
        (
            "last-removed",
            "Return the last removed value, or zero when none was removed.",
            ["MOVE WS-V TO RESULT"],
            [],
            lambda removed, lost, sizes, queue: removed[-1] if removed else 0,
        ),
        (
            "lost-total",
            "Return the signed sum of values discarded because the buffer was full.",
            [],
            [],
            lambda removed, lost, sizes, queue: sum(lost),
        ),
        (
            "peak",
            "Return the greatest number of values in the buffer.",
            [],
            ["COMPUTE RESULT = FUNCTION MAX(RESULT WS-N)"],
            lambda removed, lost, sizes, queue: max(sizes, default=0),
        ),
        (
            "remaining-total",
            "Return the signed sum of values remaining in the buffer.",
            [],
            [],
            lambda removed, lost, sizes, queue: sum(queue),
        ),
        (
            "remaining",
            "Return the contents from front to back and set unused cells to zero.",
            [],
            [],
            lambda removed, lost, sizes, queue: list(queue),
        ),
        (
            "occupancy",
            "Return the buffer length after each event and set unused cells to zero.",
            [],
            ["MOVE WS-N TO RESULT(WS-I)"],
            lambda removed, lost, sizes, queue: sizes,
        ),
    ]
    for (add_front, remove_front, evict, accept_negative), (
        name,
        output,
        removed_steps,
        after,
        summarize_queue,
    ) in product(product((False, True), repeat=4), outputs):
        if name == "peak":
            # Peak is independent of ordering and overflow policy.
            if add_front or remove_front or evict:
                continue
        if name == "occupancy" and (add_front or remove_front or evict):
            continue
        if name == "removed-count" and (add_front or remove_front or evict):
            continue

        def oracle(
            row,
            add_front=add_front,
            remove_front=remove_front,
            evict=evict,
            accept_negative=accept_negative,
            summarize_queue=summarize_queue,
        ):
            events, _, cap = row.values()
            data = deque()
            removed, lost, sizes = [], [], []
            for v in events:
                if v == 0:
                    if data:
                        removed.append(data.popleft() if remove_front else data.pop())
                elif v > 0 or accept_negative:
                    if len(data) == cap:
                        if evict:
                            lost.append(data.pop() if add_front else data.popleft())
                        else:
                            lost.append(v)
                            sizes.append(len(data))
                            continue
                    if add_front:
                        data.appendleft(v)
                    else:
                        data.append(v)
                sizes.append(len(data))
            return summarize_queue(removed, lost, sizes, data)

        shift_left = loop("WS-J", "WS-N - 1", ["MOVE WS-BUF(WS-J + 1) TO WS-BUF(WS-J)"])
        push = ["ADD 1 TO WS-N"]
        if add_front:
            push.extend(
                [
                    "PERFORM VARYING WS-J FROM WS-N BY -1 UNTIL WS-J < 2",
                    "    MOVE WS-BUF(WS-J - 1) TO WS-BUF(WS-J)",
                    "END-PERFORM",
                    "MOVE L-EVENTS(WS-I) TO WS-BUF(1)",
                ]
            )
        else:
            push.append("MOVE L-EVENTS(WS-I) TO WS-BUF(WS-N)")
        discard = []
        if name == "lost-total":
            source = (
                ("WS-BUF(WS-N)" if add_front else "WS-BUF(1)")
                if evict
                else "L-EVENTS(WS-I)"
            )
            discard.append(f"ADD {source} TO RESULT")
        if evict:
            if not add_front:
                discard.extend(shift_left)
            discard.extend(["SUBTRACT 1 FROM WS-N", *push])
        elif not discard:
            discard.append("CONTINUE")
        take = [
            "MOVE WS-BUF(1) TO WS-V" if remove_front else "MOVE WS-BUF(WS-N) TO WS-V",
            *removed_steps,
            *(shift_left if remove_front else []),
            "SUBTRACT 1 FROM WS-N",
        ]
        insert = when("WS-N < L-CAP", push, discard)
        if not accept_negative:
            insert = when("L-EVENTS(WS-I) > 0", insert)
        table = name in ("remaining", "occupancy")
        init = (
            loop("WS-I", "12", ["MOVE 0 TO RESULT(WS-I)"])
            if table
            else ["MOVE 0 TO RESULT"]
        )
        tail = []
        if name == "remaining":
            tail = loop("WS-J", "WS-N", ["MOVE WS-BUF(WS-J) TO RESULT(WS-J)"])
        elif name == "remaining-total":
            tail = loop("WS-J", "WS-N", ["ADD WS-BUF(WS-J) TO RESULT"])
        semantics = (
            "Accept signed nonzero values"
            if accept_negative
            else "Accept positive values and ignore negatives"
        )
        yield Exercise(
            f"event-buffer-{name}-{int(add_front)}-{int(remove_front)}",
            "bounded buffers",
            "The buffer starts empty. Process the first SIZE event codes (0 to 12) with CAP in 1..12. "
            f"{semantics}. Insert accepted values at the {'front' if add_front else 'back'}. "
            f"A zero event removes from the {'front' if remove_front else 'back'} when the buffer is nonempty. "
            + (
                "If full, discard the entry at the opposite end before inserting. "
                if evict
                else "If full, discard the arriving value. "
            )
            + output,
            columns,
            TABLE if table else WIDE,
            [
                *storage("WS-N", "WS-I", "WS-J", "WS-V"),
                "01 WS-HOLD.",
                f"   05 WS-BUF OCCURS 12 TIMES {SCALAR}.",
            ],
            [
                *init,
                "MOVE 0 TO WS-N",
                *loop(
                    "WS-I",
                    "L-SIZE",
                    [
                        *when("L-EVENTS(WS-I) = 0", when("WS-N > 0", take), insert),
                        *after,
                    ],
                ),
                *tail,
            ],
            cases_for(samples, oracle),
        )


def subsequence_rules(rng):
    columns = fields(
        ("VALUES", ARRAY), ("WEIGHTS", ARRAY), ("SIZE", INDEX), ("GAP", INDEX)
    )
    examples = [
        ([], [], 1),
        ([0], [-1], 1),
        ([1, 2, 3, 4], [1, 2, 1, 2], 1),
        ([1, 3, 2, 3, 2, 1], [4, -1, 1, 4, 7, 3], 2),
        ([2] * 6, [1, -1, 2, 3, -2, 7], 2),
        ([10, 8, 7, 6, 5, 4, 3], [2, 5, -1, 4, 1, -1, 7], 3),
        ([-3, -2, -1, 0, 0, 2, 3], [9, -1, 2, -1, 2, 4, 5], 1),
        ([2, 4, 6, 2, 4, 6, 2, 4, 6, 2, 4, 6], [1, 2, 1, 4, 2, 1, 4, 2, 1, 4, 2, 5], 2),
    ]
    examples += [
        (
            [rng.randrange(-6, 7) for _ in range(n)],
            [rng.randrange(-6, 7) for _ in range(n)],
            gap,
        )
        for n, gap in ((1, 4), (3, 2), (5, 0), (6, 3), (8, 1), (10, 4), (12, 3))
    ]
    samples = bind_samples(columns, [(a, w, len(a), g) for a, w, g in examples])
    transitions = [
        (
            "rise",
            "each next value must be at least GAP higher",
            "L-VALUES(WS-I) - L-VALUES(WS-J) >= L-GAP",
            lambda x, y, g: y - x >= g,
        ),
        (
            "fall",
            "each next value must be at least GAP lower",
            "L-VALUES(WS-J) - L-VALUES(WS-I) >= L-GAP",
            lambda x, y, g: x - y >= g,
        ),
        (
            "near",
            "neighboring selected values may differ by at most GAP",
            "FUNCTION ABS(L-VALUES(WS-I) - L-VALUES(WS-J)) <= L-GAP",
            lambda x, y, g: abs(x - y) <= g,
        ),
        (
            "jump",
            "neighboring selected values must differ by more than GAP",
            "FUNCTION ABS(L-VALUES(WS-I) - L-VALUES(WS-J)) > L-GAP",
            lambda x, y, g: abs(x - y) > g,
        ),
        (
            "jump-rise",
            "each next value must be strictly more than GAP higher",
            "L-VALUES(WS-I) - L-VALUES(WS-J) > L-GAP",
            lambda x, y, g: y - x > g,
        ),
        (
            "bounded-rise",
            "each next value must be greater, with an increase of at most GAP",
            "L-VALUES(WS-I) > L-VALUES(WS-J) AND L-VALUES(WS-I) - L-VALUES(WS-J) <= L-GAP",
            lambda x, y, g: 0 < y - x <= g,
        ),
    ]
    scoring = [
        ("length", "the number of selected entries", "1", lambda x, w: 1),
        ("weight", "the sum of selected weights", "L-WEIGHTS(WS-I)", lambda x, w: w),
        ("value", "the sum of selected values", "L-VALUES(WS-I)", lambda x, w: x),
        (
            "penalty",
            "the sum of each selected weight minus the absolute value of its entry",
            "L-WEIGHTS(WS-I) - FUNCTION ABS(L-VALUES(WS-I))",
            lambda x, w: w - abs(x),
        ),
        (
            "product",
            "the sum of each selected value multiplied by its weight",
            "L-VALUES(WS-I) * L-WEIGHTS(WS-I)",
            lambda x, w: x * w,
        ),
    ]
    for (relation, desc, condition, eligible), (
        score,
        formula,
        expr,
        points,
    ), output in product(transitions, scoring, ("best", "ending", "prefix", "last")):

        def oracle(row, eligible=eligible, points=points, output=output):
            values, weights, _, gap = row.values()
            best = [None] * len(values)
            # Enumerate subsequences on the small fixtures independently of the COBOL recurrence.
            for mask in range(1, 1 << len(values)):
                chosen = [i for i in range(len(values)) if mask & (1 << i)]
                if any(
                    not eligible(values[a], values[b], gap)
                    for a, b in zip(chosen, chosen[1:])
                ):
                    continue
                total = sum(points(values[i], weights[i]) for i in chosen)
                last = chosen[-1]
                best[last] = total if best[last] is None else max(best[last], total)
            if output == "ending":
                return best
            if output == "prefix":
                return list(accumulate([max(0, v) for v in best], max))
            if output == "last":
                return best[-1] if best else 0
            return max([0, *best])

        rules = {
            "best": "Return the highest score overall, allowing the empty subsequence of score zero.",
            "ending": "For each position return the highest score of a nonempty subsequence ending there. Pad the table with zero.",
            "prefix": "For each position return the highest score available up to and including that position, allowing the empty subsequence of score zero. Pad with zero.",
            "last": "Return the highest score of a nonempty subsequence ending at the last input position. Return zero for empty input.",
        }
        array = output in ("ending", "prefix")
        init = (
            loop("WS-I", "12", ["MOVE 0 TO RESULT(WS-I)"])
            if array
            else ["MOVE 0 TO RESULT"]
        )
        update = {
            "best": ["COMPUTE RESULT = FUNCTION MAX(RESULT WS-BEST(WS-I))"],
            "last": ["MOVE WS-BEST(WS-I) TO RESULT"],
            "ending": ["MOVE WS-BEST(WS-I) TO RESULT(WS-I)"],
            "prefix": [
                "COMPUTE WS-TOP = FUNCTION MAX(WS-TOP WS-BEST(WS-I))",
                "MOVE WS-TOP TO RESULT(WS-I)",
            ],
        }[output]
        inner = [
            f"COMPUTE WS-POINTS = {expr}",
            "MOVE WS-POINTS TO WS-BEST(WS-I)",
            *loop(
                "WS-J",
                "WS-I - 1",
                when(
                    condition,
                    [
                        "COMPUTE WS-BEST(WS-I) = FUNCTION MAX(WS-BEST(WS-I),\n"
                        "         WS-BEST(WS-J) + WS-POINTS)"
                    ],
                ),
            ),
            *update,
        ]
        yield Exercise(
            f"subsequence-{relation}-{score}",
            "subsequence optimization",
            "Select a subsequence of the first SIZE values, keeping the original order but allowing skips. "
            "SIZE is 0..12, GAP is 0..99 and all values and weights are in -99..99. "
            f"For consecutive selected entries, {desc}. The score is {formula}. {rules[output]}",
            columns,
            TABLE if array else WIDE,
            [
                *storage("WS-I", "WS-J", "WS-POINTS", "WS-TOP"),
                "01 WS-SCORES.",
                f"   05 WS-BEST OCCURS 12 TIMES {WIDE}.",
            ],
            [*init, "MOVE 0 TO WS-TOP", *loop("WS-I", "L-SIZE", inner)],
            cases_for(samples, oracle),
        )


def text_runs(rng):
    columns = fields(("TEXT", "PIC X(24)"), ("SIZE", INDEX), ("K", INDEX))
    alphabets = [
        ("digit", "decimal digits", "WS-C >= '0' AND WS-C <= '9'", "0123456789"),
        (
            "upper",
            "uppercase ASCII letters",
            "WS-C >= 'A' AND WS-C <= 'Z'",
            "ABCDEFGHIJKLMNOPQRSTUVWXYZ",
        ),
        (
            "lower",
            "lowercase ASCII letters",
            "WS-C >= 'a' AND WS-C <= 'z'",
            "abcdefghijklmnopqrstuvwxyz",
        ),
        (
            "punct",
            "the characters plus, minus or colon",
            "WS-C = '+' OR '-' OR ':'",
            "+-:",
        ),
        ("blank", "spaces or underscores", "WS-C = SPACE OR '_'", " _"),
        (
            "hex",
            "uppercase hexadecimal characters",
            "(WS-C >= '0' AND WS-C <= '9') OR\n        (WS-C >= 'A' AND WS-C <= 'F')",
            "0123456789ABCDEF",
        ),
    ]
    examples = [
        "",
        "ABC",
        "   ",
        "12345678912",
        "+--:XYZ:++",
        "a_ABC__  ,,123_xxZab",
        "1a2B3c# A_B++a",
        "aaabbb12ABC7_   ",
        "AMCT67DDEFzz+---",
        "aabb:FOO_82",
        "ab CDE##001___++AAbb 55",
        "_  ",
    ]
    examples += [
        "".join(rng.choices("AEGZ0ab4: +/-_7", k=n)) for n in (3, 5, 8, 12, 16, 24)
    ]
    samples = bind_samples(
        columns,
        [(s, len(s), k) for i, s in enumerate(examples) for k in (1, 2 + i % 4)],
    )
    outputs = [
        (
            "count",
            "Return the number of qualifying runs.",
            ["ADD 1 TO RESULT"],
            lambda z: len(z),
        ),
        (
            "length-sum",
            "Return the total length of qualifying runs.",
            ["ADD WS-LEN TO RESULT"],
            lambda z: sum(len(s) for _, s in z),
        ),
        (
            "length-high",
            "Return the longest qualifying length, or zero when no run qualifies.",
            ["COMPUTE RESULT = FUNCTION MAX(RESULT WS-LEN)"],
            lambda z: max((len(s) for _, s in z), default=0),
        ),
        (
            "start-sum",
            "Return the sum of the one-based starting positions of qualifying runs.",
            ["ADD WS-START TO RESULT"],
            lambda z: sum(i for i, _ in z),
        ),
        (
            "end-last",
            "Return the last qualifying run's one-based end position, or zero when none qualify.",
            ["COMPUTE RESULT = WS-START + WS-LEN - 1"],
            lambda z: z[-1][0] + len(z[-1][1]) - 1 if z else 0,
        ),
        (
            "initials",
            "Copy the first character from each qualifying run, in order, and space-pad the output.",
            ["ADD 1 TO WS-POS", "MOVE L-TEXT(WS-START:1) TO RESULT(WS-POS:1)"],
            lambda z: "".join(s[0] for _, s in z),
        ),
        (
            "finals",
            "Copy the last character from each qualifying run, in order, and space-pad the output.",
            [
                "ADD 1 TO WS-POS",
                "COMPUTE WS-END = WS-START + WS-LEN - 1",
                "MOVE L-TEXT(WS-END:1) TO RESULT(WS-POS:1)",
            ],
            lambda z: "".join(s[-1] for _, s in z),
        ),
    ]
    for (label, desc, condition, chars), (name, output, write, report), (
        op,
        direction,
    ) in product(alphabets, outputs, BOUNDS):

        def oracle(row, chars=chars, op=op, report=report):
            text, size, k = row.values()
            matches = []
            at = 1
            from itertools import groupby

            for matched, run in groupby(text[:size], key=lambda c: c in chars):
                segment = "".join(run)
                if matched and compare(len(segment), k, op):
                    matches.append((at, segment))
                at += len(segment)
            return report(matches)

        as_text = name in ("initials", "finals")
        sentinel = [
            "MOVE 0 TO WS-OK",
            *when(
                "WS-I <= L-SIZE",
                ["MOVE L-TEXT(WS-I:1) TO WS-C", *when(condition, ["MOVE 1 TO WS-OK"])],
            ),
        ]
        append = [*when("WS-LEN = 0", ["MOVE WS-I TO WS-START"]), "ADD 1 TO WS-LEN"]
        close = [*when(f"WS-LEN > 0 AND WS-LEN {op} L-K", write), "MOVE 0 TO WS-LEN"]
        result = "PIC X(24)" if as_text else WIDE
        init = ["MOVE SPACES TO RESULT"] if as_text else ["MOVE 0 TO RESULT"]
        yield Exercise(
            f"text-runs-{label}-{name}",
            "text runs",
            "Use the first SIZE characters of TEXT, where SIZE is 0..24. Spaces within SIZE are meaningful. "
            f"A run is a maximal consecutive sequence of {desc}. A run qualifies when its length is {direction} K. {output}",
            columns,
            result,
            [
                *storage("WS-I", "WS-LEN", "WS-START", "WS-END", "WS-POS", "WS-OK"),
                "01 WS-C PIC X.",
            ],
            [
                *init,
                "MOVE 0 TO WS-LEN WS-POS",
                *loop(
                    "WS-I", "L-SIZE + 1", [*sentinel, *when("WS-OK = 1", append, close)]
                ),
            ],
            cases_for(samples, oracle),
        )


def park_transfers(rng):
    columns = fields(
        ("FROM", ARRAY),
        ("TO", ARRAY),
        ("UNITS", ARRAY),
        ("SIZE", INDEX),
        ("START", INDEX),
        ("CAP", INDEX),
    )
    examples = [
        ([], [], [], 2, 4),
        ([1], [2], [3], 3, 6),
        ([1], [1], [2], 3, 6),
        ([1, 1, 1, 2, 2], [2, 3, 4, 3, 4], [4, 2, 1, 4, 2], 3, 5),
        ([2, 3, 4, 1, 2], [3, 4, 1, 2, 1], [0, 2, 4, 6, 6], 2, 5),
        ([1, 2, 3, 4, 2, 1], [4, 3, 2, 1, 3, 4], [5, 4, 3, 2, 1, 0], 0, 6),
        ([1, 4, 1, 4, 1, 4], [4, 1, 4, 1, 4, 1], [1, 1, 2, 2, 3, 3], 4, 4),
        ([1, 1, 2, 3, 4, 4], [4, 3, 4, 2, 1, 2], [1, 2, 3, 4, 5, 6], 4, 7),
    ]
    examples += [
        (
            [rng.randint(1, 4) for _ in range(n)],
            [rng.randint(1, 4) for _ in range(n)],
            [rng.randint(0, 8) for _ in range(n)],
            start,
            cap,
        )
        for n, start, cap in (
            (3, 2, 3),
            (4, 1, 2),
            (5, 5, 8),
            (8, 2, 9),
            (9, 2, 6),
            (12, 4, 9),
            (12, 2, 4),
            (12, 6, 10),
        )
    ]
    samples = bind_samples(
        columns, [(a, b, u, len(a), s, c) for a, b, u, s, c in examples]
    )
    policies = [
        (
            "partial",
            "transfer the largest feasible amount up to the request",
            ["COMPUTE WS-V = FUNCTION MIN(WS-V WS-BAL(WS-A) WS-ROOM)"],
            lambda demand, available, free: max(0, min(demand, available, free)),
        ),
        (
            "full",
            "transfer the exact request if both sides can handle it, otherwise transfer zero",
            when("WS-V > WS-BAL(WS-A) OR WS-V > WS-ROOM", ["MOVE 0 TO WS-V"]),
            lambda demand, available, free: (
                demand if demand <= min(available, free) else 0
            ),
        ),
        (
            "reserve",
            "transfer as much as possible while leaving at least one unit at the source",
            [
                "COMPUTE WS-V = FUNCTION MAX(0, FUNCTION MIN(WS-V, WS-ROOM,\n"
                "              WS-BAL(WS-A) - 1))"
            ],
            lambda demand, available, free: max(0, min(demand, available - 1, free)),
        ),
        (
            "space",
            "transfer as much as possible while leaving at least one free space at the destination",
            [
                "COMPUTE WS-V = FUNCTION MAX(0, FUNCTION MIN(WS-V, WS-BAL(WS-A),\n"
                "              WS-ROOM - 1))"
            ],
            lambda demand, available, free: max(0, min(demand, available, free - 1)),
        ),
        (
            "even",
            "transfer the largest feasible even amount, or zero when fewer than two can be moved",
            [
                "COMPUTE WS-V = FUNCTION MIN(WS-V WS-BAL(WS-A) WS-ROOM)",
                "COMPUTE WS-V = WS-V - FUNCTION MOD(WS-V, 2)",
            ],
            lambda demand, available, free: 2 * (min(demand, available, free) // 2),
        ),
    ]
    summaries = [
        (
            "volume",
            "Return the total transferred units.",
            ["ADD WS-V TO RESULT"],
            [],
            lambda moved, request, balance: sum(moved),
        ),
        (
            "denied",
            "Return the total number of requested units that were not transferred.",
            ["COMPUTE RESULT = RESULT + L-UNITS(WS-I) - WS-V"],
            [],
            lambda moved, request, balance: sum(request) - sum(moved),
        ),
        (
            "partial-count",
            "Count requests that transfer a positive amount strictly smaller than requested.",
            when("WS-V > 0 AND WS-V < L-UNITS(WS-I)", ["ADD 1 TO RESULT"]),
            [],
            lambda moved, request, balance: sum(
                0 < a < b for a, b in zip(moved, request)
            ),
        ),
        (
            "max-balance",
            "Return the highest of the four final balances.",
            [],
            ["COMPUTE RESULT = FUNCTION MAX(WS-BAL(1) WS-BAL(2) WS-BAL(3) WS-BAL(4))"],
            lambda moved, request, balance: max(balance),
        ),
        (
            "final",
            "Return the four final balances in order, then pad the result with zeros.",
            [],
            loop("WS-I", "4", ["MOVE WS-BAL(WS-I) TO RESULT(WS-I)"]),
            lambda moved, request, balance: balance,
        ),
        (
            "steps",
            "Return units moved for each request in order, and pad the remaining entries with zeros.",
            ["MOVE WS-V TO RESULT(WS-I)"],
            [],
            lambda moved, request, balance: moved,
        ),
    ]
    for (label, desc, decision, transfer), (name, output, step, tail, report), (
        reserve_space,
        reverse,
    ) in product(policies, summaries, product((False, True), repeat=2)):
        if reserve_space and label == "space":
            continue

        def oracle(
            row,
            transfer=transfer,
            report=report,
            reserve_space=reserve_space,
            reverse=reverse,
        ):
            sources, targets, units, _, start, cap = row.values()
            balance = [start] * 4
            moved = []
            for a, b, n in zip(sources, targets, units):
                if reverse:
                    a, b = b, a
                free = max(0, cap - balance[b - 1] - int(reserve_space))
                amount = 0 if a == b else transfer(n, balance[a - 1], free)
                balance[a - 1] -= amount
                balance[b - 1] += amount
                moved.append(amount)
            return report(moved, units, balance)

        a, b = ("TO", "FROM") if reverse else ("FROM", "TO")
        full = name in ("final", "steps")
        init = (
            loop("WS-I", "12", ["MOVE 0 TO RESULT(WS-I)"])
            if full
            else ["MOVE 0 TO RESULT"]
        )
        inner = [
            f"MOVE L-{a}(WS-I) TO WS-A",
            f"MOVE L-{b}(WS-I) TO WS-B",
            "MOVE 0 TO WS-V",
            *when(
                "WS-A NOT = WS-B",
                [
                    "MOVE L-UNITS(WS-I) TO WS-V",
                    f"COMPUTE WS-ROOM = FUNCTION MAX(0, L-CAP - WS-BAL(WS-B) - {int(reserve_space)})",
                    *decision,
                    "SUBTRACT WS-V FROM WS-BAL(WS-A)",
                    "ADD WS-V TO WS-BAL(WS-B)",
                ],
            ),
            *step,
        ]
        yield Exercise(
            f"bins-{label}-{name}",
            "inventory transfers",
            "Four bins start with START units each (0 <= START <= CAP). Apply the first SIZE requests "
            "(0..12) from the parallel FROM, TO and UNITS tables. Bin IDs are 1..4 and quantities "
            f"are in 0..99. Each move goes from {a} to {b}. A self-move transfers zero. "
            + (
                "Reserve one free unit of capacity at the destination. "
                if reserve_space
                else ""
            )
            + f"For each request, {desc}. {output}",
            columns,
            TABLE if full else WIDE,
            [
                *storage("WS-I", "WS-A", "WS-B", "WS-V", "WS-ROOM"),
                "01 WS-BALANCES.",
                f"   05 WS-BAL OCCURS 4 TIMES {SCALAR}.",
            ],
            [
                *init,
                *loop("WS-I", "4", ["MOVE L-START TO WS-BAL(WS-I)"]),
                *loop("WS-I", "L-SIZE", inner),
                *tail,
            ],
            cases_for(samples, oracle),
        )


def rate_cards(rng):
    columns = fields(
        ("UNITS", INDEX),
        ("FIRST", INDEX),
        ("SECOND", INDEX),
        ("RATE-A", INDEX),
        ("RATE-B", INDEX),
        ("FEE", INDEX),
        ("LIMIT", SCALAR),
    )
    examples = [
        (0, 0, 2, 4, 6, 4, 0),
        (1, 0, 2, 4, 6, 4, 5),
        (2, 0, 2, 4, 6, 4, 8),
        (3, 2, 2, 4, 6, 0, 18),
        (4, 2, 4, 2, 3, 7, 12),
        (5, 2, 4, 2, 3, 7, 15),
        (4, 2, 5, 4, 2, 0, 8),
        (10, 2, 4, 3, 1, 1, 12),
        (1, 2, 7, 9, 2, 3, 6),
        (8, 2, 4, 3, 1, 1, 20),
        (9, 2, 3, 8, 7, 3, 10),
        (9, 0, 0, 8, 7, 2, 0),
        (12, 4, 8, 3, 3, 2, 8),
        (99, 12, 24, 17, 5, 22, 100),
        (99, 8, 11, 0, 0, 0, 0),
        (8, 2, 7, 6, 4, 9, 45),
        (8, 1, 8, 2, 3, 2, 60),
    ]
    examples += [
        (
            rng.randint(0, 20),
            a,
            a + rng.randint(0, 10),
            rng.randint(0, 8),
            rng.randint(0, 8),
            rng.randint(0, 12),
            rng.choice((0, 5, 10, 20, 50)),
        )
        for a in range(10)
    ]
    samples = bind_samples(columns, examples)
    cards = [
        (
            "grace-base",
            "skip the first FIRST units, charge RATE-A for each of the next units through SECOND, then RATE-B beyond SECOND",
            ["COMPUTE WS-C = WS-MID * L-RATE-A + WS-HIGH * L-RATE-B"],
            lambda n, f, s, a, b, m, lo, mid, high: mid * a + high * b,
        ),
        (
            "grace-high",
            "charge RATE-A for each of the first FIRST units, waive charges through SECOND, then charge RATE-B beyond SECOND",
            ["COMPUTE WS-C = WS-LOW * L-RATE-A + WS-HIGH * L-RATE-B"],
            lambda n, f, s, a, b, m, lo, mid, high: lo * a + high * b,
        ),
        (
            "middle-surcharge",
            "charge RATE-A for every unit plus an extra RATE-B for each unit after FIRST through SECOND",
            ["COMPUTE WS-C = L-UNITS * L-RATE-A + WS-MID * L-RATE-B"],
            lambda n, f, s, a, b, m, lo, mid, high: n * a + mid * b,
        ),
        (
            "capped",
            "charge RATE-A only for units up through SECOND and waive the rest",
            ["COMPUTE WS-C = (WS-LOW + WS-MID) * L-RATE-A"],
            lambda n, f, s, a, b, m, lo, mid, high: (lo + mid) * a,
        ),
        (
            "tier-retroactive",
            "charge all units at RATE-A when UNITS is at most FIRST, at RATE-B when it is above FIRST through SECOND, or at their sum beyond SECOND",
            when(
                "L-UNITS <= L-FIRST",
                ["COMPUTE WS-C = L-UNITS * L-RATE-A"],
                when(
                    "L-UNITS <= L-SECOND",
                    ["COMPUTE WS-C = L-UNITS * L-RATE-B"],
                    ["COMPUTE WS-C = L-UNITS * (L-RATE-A + L-RATE-B)"],
                ),
            ),
            lambda n, f, s, a, b, m, lo, mid, high: (
                n * (a if n <= f else b if n <= s else a + b)
            ),
        ),
        (
            "fee-after-first",
            "charge RATE-A for every unit and add a single FEE when UNITS exceeds FIRST",
            [
                "COMPUTE WS-C = L-UNITS * L-RATE-A",
                *when("L-UNITS > L-FIRST", ["ADD L-FEE TO WS-C"]),
            ],
            lambda n, f, s, a, b, m, lo, mid, high: n * a + (m if n > f else 0),
        ),
        (
            "waive-on-volume",
            "charge all units at RATE-B plus FEE when volume is positive, but waive FEE once volume reaches SECOND",
            [
                "COMPUTE WS-C = L-UNITS * L-RATE-B",
                *when("L-UNITS > 0 AND L-UNITS < L-SECOND", ["ADD L-FEE TO WS-C"]),
            ],
            lambda n, f, s, a, b, m, lo, mid, high: n * b + (m if 0 < n < s else 0),
        ),
        (
            "two-fixed-tiers",
            "charge FEE once when volume exceeds FIRST, then one additional charge of RATE-B when it exceeds SECOND",
            [
                "MOVE 0 TO WS-C",
                *when("L-UNITS > L-FIRST", ["ADD L-FEE TO WS-C"]),
                *when("L-UNITS > L-SECOND", ["ADD L-RATE-B TO WS-C"]),
            ],
            lambda n, f, s, a, b, m, lo, mid, high: (
                (m if n > f else 0) + (b if n > s else 0)
            ),
        ),
        (
            "compare-plans",
            "choose the cheaper of a flat FEE plus RATE-A per unit and RATE-B per unit without a fee",
            [
                "COMPUTE WS-C = FUNCTION MIN(\n"
                "       L-FEE + L-UNITS * L-RATE-A, L-UNITS * L-RATE-B)"
            ],
            lambda n, f, s, a, b, m, lo, mid, high: min(m + n * a, n * b),
        ),
        (
            "mixed-base",
            "charge RATE-A for each unit through SECOND and a single FEE if any units remain after SECOND",
            [
                "COMPUTE WS-C = (WS-LOW + WS-MID) * L-RATE-A",
                *when("WS-HIGH > 0", ["ADD L-FEE TO WS-C"]),
            ],
            lambda n, f, s, a, b, m, lo, mid, high: (lo + mid) * a + (m if high else 0),
        ),
    ]
    reports = [
        ("cost", "return the charge", "MOVE WS-C TO RESULT", lambda c, l: c),
        ("limit", "return LIMIT", "MOVE L-LIMIT TO RESULT", lambda c, l: l),
        (
            "difference",
            "return the charge minus LIMIT",
            "COMPUTE RESULT = WS-C - L-LIMIT",
            lambda c, l: c - l,
        ),
        (
            "absolute",
            "return the absolute difference between the charge and LIMIT",
            "COMPUTE RESULT = FUNCTION ABS(WS-C - L-LIMIT)",
            lambda c, l: abs(c - l),
        ),
        ("boolean", "return 1", "MOVE 1 TO RESULT", lambda c, l: 1),
        (
            "savings",
            "return LIMIT minus the charge",
            "COMPUTE RESULT = L-LIMIT - WS-C",
            lambda c, l: l - c,
        ),
        (
            "double",
            "return double the charge",
            "COMPUTE RESULT = 2 * WS-C",
            lambda c, l: 2 * c,
        ),
        (
            "charge-or-fee",
            "return the charge plus the initial FEE",
            "COMPUTE RESULT = WS-C + L-FEE",
            None,
        ),
    ]
    bound_storage = storage("WS-LOW", "WS-MID", "WS-HIGH", "WS-C")
    split = [
        "COMPUTE WS-LOW = FUNCTION MIN(L-UNITS, L-FIRST)",
        "COMPUTE WS-MID = FUNCTION MAX(0, FUNCTION MIN(L-UNITS, L-SECOND) - L-FIRST)",
        "COMPUTE WS-HIGH = FUNCTION MAX(0, L-UNITS - L-SECOND)",
    ]
    for (card, description, charge, compute), (report, action, report_code, convert), (
        op,
        direction,
    ) in product(cards, reports, BOUNDS):

        def oracle(row, compute=compute, convert=convert, op=op):
            n, f, s, a, b, fee, lim = row.values()
            cost = compute(
                n, f, s, a, b, fee, min(n, f), max(0, min(n, s) - f), max(0, n - s)
            )
            return (
                (convert(cost, lim) if convert else cost + fee)
                if compare(cost, lim, op)
                else 0
            )

        yield Exercise(
            f"rate-{card}-{report}",
            "piecewise tariffs",
            "UNITS, FIRST, SECOND, both rates and FEE are nonnegative integers. FIRST <= SECOND. "
            f"For the raw charge, {description}. If the resulting charge is {direction} LIMIT, {action}. "
            "In all other cases return zero.",
            columns,
            WIDE,
            bound_storage,
            [
                *split,
                *charge,
                "MOVE 0 TO RESULT",
                *when(f"WS-C {op} L-LIMIT", [report_code]),
            ],
            cases_for(samples, oracle),
        )


def grid_rules(rng):
    columns = fields(
        ("CELLS", ARRAY), ("HEIGHT", INDEX), ("WIDTH", INDEX), ("EDGE", SCALAR)
    )
    examples = [
        ([0], 1, 1, 0),
        ([2, 4, 6, 8], 1, 4, 4),
        ([2, 2, 2, 2], 2, 2, 2),
        ([9, 3, 2, 1, -1, 0], 2, 3, 2),
        ([5, 4, 3, 2, 1, 0], 3, 2, 2),
        ([-1, 0, -1, 0, -1, 0], 3, 2, 0),
        ([4, 1, 3, 1, 4, 1, 3, 1, 4], 3, 3, 3),
        ([0, 1, 2, 3, 0, 1, 2, 3, 0, 1, 2, 3], 3, 4, 1),
        ([1, 4, 2, 0, 6, 3, 3, 2, 5, 1, 2, 3], 4, 3, 3),
        ([4, -2, 3, -8, 2, 3, 6, 8, 3, 1, 7, 9], 2, 6, 4),
    ]
    examples.extend(
        ([rng.randrange(-5, 7) for _ in range(h * w)], h, w, rng.randrange(4))
        for h, w in ((1, 1), (3, 4), (2, 6), (3, 2), (4, 2))
    )
    samples = bind_samples(columns, examples)
    regions = [
        (
            "border",
            "the outside border",
            "WS-R = 1 OR WS-C = 1 OR WS-R = L-HEIGHT OR WS-C = L-WIDTH",
            lambda i, j, h, w: i in (0, h - 1) or j in (0, w - 1),
        ),
        (
            "interior",
            "the interior excluding the border",
            "WS-R > 1 AND WS-C > 1 AND WS-R < L-HEIGHT AND WS-C < L-WIDTH",
            lambda i, j, h, w: 0 < i < h - 1 and 0 < j < w - 1,
        ),
        (
            "check-even",
            "cells with even row-plus-column parity",
            "FUNCTION MOD(WS-R + WS-C, 2) = 0",
            lambda i, j, h, w: (i + j) % 2 == 0,
        ),
        (
            "check-odd",
            "cells with odd row-plus-column parity",
            "FUNCTION MOD(WS-R + WS-C, 2) = 1",
            lambda i, j, h, w: (i + j) % 2 == 1,
        ),
        (
            "below-diagonal",
            "cells strictly below the main diagonal",
            "WS-R > WS-C",
            lambda i, j, h, w: i > j,
        ),
        (
            "above-diagonal",
            "cells strictly above the main diagonal",
            "WS-R < WS-C",
            lambda i, j, h, w: i < j,
        ),
    ]
    for (category, description, condition, covers), (
        name,
        output,
        steps,
        finish,
        calculate,
    ), (op, direction) in product(regions, aggregates(), BOUNDS):

        def oracle(row, covers=covers, calculate=calculate, op=op, name=name):
            data, h, w, edge = row.values()
            return summarize(
                name,
                calculate,
                [
                    (covers(i // w, i % w, h, w) and compare(v, edge, op), v)
                    for i, v in enumerate(data)
                ],
            )

        setup = [
            "COMPUTE WS-R = FUNCTION INTEGER((WS-I - 1) / L-WIDTH) + 1",
            "COMPUTE WS-C = FUNCTION MOD(WS-I - 1, L-WIDTH) + 1",
            "MOVE L-CELLS(WS-I) TO WS-V",
        ]
        decl, code = reduction(
            name,
            setup,
            f"({condition}) AND WS-V {op} L-EDGE",
            steps,
            finish,
            "L-WIDTH * L-HEIGHT",
        )
        yield Exercise(
            f"grid-{category}-{name}",
            "rectangular grid regions",
            "The first HEIGHT times WIDTH cells form a row-major rectangular grid. Dimensions are "
            f"positive with product at most 12. Qualify cells in {description} whose value is "
            f"{direction} EDGE. The qualifying value is the cell's signed value. {output}",
            columns,
            TABLE if name == "running" else WIDE,
            [*decl, *storage("WS-R", "WS-C")],
            code,
            cases_for(samples, oracle),
        )


def expanded_catalog():
    rng = random.Random(4203)
    for generator in (
        keyed_reductions,
        interval_reductions,
        calendar_rules,
        ledger_rules,
        queue_rules,
        subsequence_rules,
        text_runs,
        park_transfers,
        rate_cards,
        grid_rules,
    ):
        yield from generator(rng)
