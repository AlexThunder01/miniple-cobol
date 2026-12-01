"""Trentuno nuove specifiche COBOL con risultati calcolati in Python."""

from itertools import accumulate, groupby, pairwise
from math import isqrt

from esercizi import ARRAY, INT, N, TEXT


def register(add):
    add(
        "OVERNIGHT-XOR",
        "daily schedules",
        "Two daily intervals run from A to B and C to D in minutes. "
        "Endpoints are in 0..1439. An end earlier than the start wraps at "
        "midnight. Include starts and exclude ends. Equal endpoints denote "
        "an empty interval. Count minutes covered by exactly one interval.",
        [("A", "PIC 9(4)"), ("B", "PIC 9(4)"), ("C", "PIC 9(4)"), ("D", "PIC 9(4)")],
        """
        01 WS-I PIC 9(4).
        01 WS-COVER PIC 9.
        PROCEDURE DIVISION USING LINKED-ITEMS.
            MOVE 0 TO RESULT
            PERFORM VARYING WS-I FROM 0 BY 1 UNTIL WS-I = 1440
                MOVE 0 TO WS-COVER
                IF (L-A <= WS-I AND WS-I < L-B)
                    OR (L-A > L-B AND (WS-I >= L-A OR WS-I < L-B))
                    ADD 1 TO WS-COVER
                END-IF
                IF (L-C <= WS-I AND WS-I < L-D)
                    OR (L-C > L-D AND (WS-I >= L-C OR WS-I < L-D))
                    ADD 1 TO WS-COVER
                END-IF
                IF WS-COVER = 1 ADD 1 TO RESULT END-IF
            END-PERFORM
        """,
        [
            (0, 0, 9, 9),
            (0, 1, 1, 2),
            (22, 49, 22, 49),
            (0, 12, 10, 20),
            (1380, 60, 30, 90),
            (1439, 0, 0, 1),
            (1380, 10, 1400, 20),
            (200, 100, 100, 200),
            (6, 3, 7, 3),
            (0, 1439, 0, 1),
        ],
        overnight_xor,
    )

    add(
        "SYNC-OFFSET",
        "periodic schedules",
        "Schedules A and B have periods PA and PB in 1..99. Their first "
        "events are at OA and OB, respectively, and events repeat forever. "
        "Offsets are in 0..999. Return the earliest shared event time at or "
        "before HORIZON (0..999), or -1 if there is none.",
        [("PA", N), ("PB", N), ("OA", N), ("OB", N), ("HORIZON", N)],
        """
        01 WS-T PIC 9(4).
        PROCEDURE DIVISION USING LINKED-ITEMS.
            MOVE -1 TO RESULT
            PERFORM VARYING WS-T FROM FUNCTION MAX(L-OA, L-OB) BY 1
              UNTIL WS-T > L-HORIZON
                IF FUNCTION MOD(WS-T - L-OA, L-PA) = 0
                    AND FUNCTION MOD(WS-T - L-OB, L-PB) = 0
                    MOVE WS-T TO RESULT
                    GOBACK
                END-IF
            END-PERFORM
        """,
        [
            (6, 4, 0, 1, 99),
            (6, 4, 0, 2, 6),
            (6, 4, 0, 2, 5),
            (7, 8, 2, 9, 99),
            (1, 1, 3, 7, 12),
            (1, 1, 0, 0, 0),
            (3, 5, 11, 1, 20),
            (4, 6, 4, 16, 16),
            (17, 19, 30, 1, 28),
            (2, 3, 995, 996, 999),
        ],
        shared_event,
    )

    add(
        "TIERED-PARCELS",
        "shipping rules",
        "Partition UNITS into full parcels of CAPACITY and one parcel "
        "for the remainder if it is nonzero. CAPACITY is positive. Each "
        "parcel costs the greater of MINFEE and RATE times its size. "
        "Return the total charge. Zero units cost zero.",
        [("UNITS", N), ("CAPACITY", N), ("MINFEE", N), ("RATE", N)],
        """
        01 WS-FULL PIC 9(4).
        01 WS-REST PIC 9(4).
        PROCEDURE DIVISION USING LINKED-ITEMS.
            DIVIDE L-UNITS BY L-CAPACITY
                GIVING WS-FULL REMAINDER WS-REST
            COMPUTE RESULT = WS-FULL *
                FUNCTION MAX(L-MINFEE, L-CAPACITY * L-RATE)
            IF WS-REST > 0
                COMPUTE RESULT = RESULT +
                    FUNCTION MAX(L-MINFEE, WS-REST * L-RATE)
            END-IF
        """,
        [
            (0, 4, 6, 4),
            (1, 4, 6, 4),
            (4, 4, 6, 4),
            (5, 4, 6, 4),
            (6, 4, 6, 4),
            (9, 3, 100, 4),
            (9, 2, 0, 0),
            (5, 2, 5, 0),
            (999, 999, 1, 3),
            (11, 12, 2, 7),
        ],
        lambda units, capacity, fee, rate: sum(
            max(fee, rate * min(capacity, units - i)) for i in range(0, units, capacity)
        ),
    )

    add(
        "DUAL-PRINTERS",
        "capacity search",
        "Two printers start at time zero. The first finishes a page every "
        "A minutes and the second every B minutes. Both intervals are "
        "positive. Return the first integer minute at which their total "
        "finished pages reach GOAL. A goal of zero is reached at time zero.",
        [("A", N), ("B", N), ("GOAL", N)],
        """
        01 WS-LOW PIC 9(7).
        01 WS-HIGH PIC 9(7).
        01 WS-MID PIC 9(7).
        01 WS-A PIC 9(7).
        01 WS-B PIC 9(7).
        PROCEDURE DIVISION USING LINKED-ITEMS.
            MOVE 0 TO WS-LOW
            COMPUTE WS-HIGH = L-GOAL * FUNCTION MIN(L-A, L-B)
            PERFORM UNTIL WS-LOW >= WS-HIGH
                COMPUTE WS-MID = (WS-LOW + WS-HIGH) / 2
                DIVIDE WS-MID BY L-A GIVING WS-A
                DIVIDE WS-MID BY L-B GIVING WS-B
                IF WS-A + WS-B >= L-GOAL
                    MOVE WS-MID TO WS-HIGH
                ELSE
                    COMPUTE WS-LOW = WS-MID + 1
                END-IF
            END-PERFORM
            MOVE WS-LOW TO RESULT
        """,
        [
            (2, 3, 0),
            (2, 3, 1),
            (2, 3, 3),
            (2, 3, 5),
            (1, 999, 999),
            (7, 7, 11),
            (10, 3, 4),
            (12, 17, 7),
            (998, 999, 999),
            (1, 1, 999),
        ],
        lambda a, b, n: sorted(
            [i * a for i in range(n + 1)] + [i * b for i in range(1, n + 1)]
        )[n],
    )

    add(
        "WINDOWED-COUPONS",
        "purchase rules",
        "Purchase numbers are one-based starting after the DONE purchases. "
        "Count receipts among the next EXTRA purchases that are eligible "
        "for a coupon. A number is eligible if divisible by A or B but "
        "not both. A and B are positive.",
        [("DONE", N), ("EXTRA", N), ("A", N), ("B", N)],
        """
        01 WS-I PIC 9(4).
        01 WS-STOP PIC 9(4).
        01 WS-A PIC 9.
        01 WS-B PIC 9.
        PROCEDURE DIVISION USING LINKED-ITEMS.
            MOVE 0 TO RESULT
            COMPUTE WS-I = L-DONE + 1
            COMPUTE WS-STOP = L-DONE + L-EXTRA
            PERFORM UNTIL WS-I > WS-STOP
                COMPUTE WS-A = FUNCTION SIGN(FUNCTION MOD(WS-I, L-A))
                COMPUTE WS-B = FUNCTION SIGN(FUNCTION MOD(WS-I, L-B))
                IF WS-A NOT = WS-B ADD 1 TO RESULT END-IF
                ADD 1 TO WS-I
            END-PERFORM
        """,
        [
            (0, 0, 2, 3),
            (0, 12, 2, 3),
            (5, 1, 2, 3),
            (5, 2, 2, 3),
            (0, 9, 3, 3),
            (0, 10, 1, 2),
            (999, 999, 19, 17),
            (25, 1, 4, 13),
            (998, 4, 999, 1),
            (1, 6, 2, 4),
        ],
        exclusive_multiples,
    )

    add(
        "SUPPORT-SPANS",
        "visibility spans",
        "Among the first COUNT heights, count pairs of positions i<j "
        "whose heights are equal and strictly positive. Every position "
        "strictly between them must have a smaller height. Adjacent "
        "positions of equal positive height qualify. COUNT is 0..12.",
        [("DATA", ARRAY), ("COUNT", N)],
        """
        01 WS-I PIC 99.
        01 WS-J PIC 99.
        PROCEDURE DIVISION USING LINKED-ITEMS.
            MOVE 0 TO RESULT
            PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I >= L-COUNT
                IF L-DATA(WS-I) > 0
                    COMPUTE WS-J = WS-I + 1
                    PERFORM UNTIL WS-J > L-COUNT
                        EVALUATE TRUE
                            WHEN L-DATA(WS-J) = L-DATA(WS-I)
                                ADD 1 TO RESULT
                                EXIT PERFORM
                            WHEN L-DATA(WS-J) > L-DATA(WS-I)
                                EXIT PERFORM
                            WHEN OTHER
                                ADD 1 TO WS-J
                        END-EVALUATE
                    END-PERFORM
                END-IF
            END-PERFORM
        """,
        [
            (x, len(x))
            for x in (
                [],
                [2],
                [4, 2],
                [4, 4],
                [4, 0, 4],
                [4, 6, 4],
                [1, 1, 1],
                [4, 2, 2, 4],
                [4, 0, 4, 0, 4],
                [0, 0, -1, 0],
                [1] * 12,
            )
        ]
        + [([5, 0, 5, 5], 2)],
        support_spans,
    )

    add(
        "SECOND-CROSSING",
        "ledger thresholds",
        "An account starts at signed INITIAL. Add the first COUNT signed "
        "changes (0..12) in order. A crossing occurs when the prior "
        "balance is strictly below LIMIT and the new balance is at least "
        "LIMIT. Return the 1-based position of the second crossing. "
        "Return zero when fewer than two crossings occur.",
        [("DATA", ARRAY), ("COUNT", N), ("INITIAL", INT), ("LIMIT", INT)],
        """
        01 WS-I PIC 99.
        01 WS-PREV PIC S9(9).
        01 WS-NOW PIC S9(9).
        01 WS-HITS PIC 99.
        PROCEDURE DIVISION USING LINKED-ITEMS.
            MOVE 0 TO RESULT WS-HITS
            MOVE L-INITIAL TO WS-NOW
            PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
                MOVE WS-NOW TO WS-PREV
                ADD L-DATA(WS-I) TO WS-NOW
                IF WS-PREV < L-LIMIT AND WS-NOW >= L-LIMIT
                    ADD 1 TO WS-HITS
                    IF WS-HITS = 2 MOVE WS-I TO RESULT GOBACK END-IF
                END-IF
            END-PERFORM
        """,
        [
            (x, len(x), initial, limit)
            for x, initial, limit in [
                ([], 0, 1),
                ([3, 5], 0, 3),
                ([3, -1, 1], 0, 3),
                ([-1, 1, -1, 1], 3, 3),
                ([1, 1, 0, -1, 1], 1, 3),
                ([7, -8, 3, -4, 5], -4, 2),
                ([1, -1, 1], -1, 0),
                ([0, 0], 3, 3),
                ([5, -2, 2], -5, 0),
                ([999999, -999999, 999999], 0, 999999),
            ]
        ]
        + [([3, -1, 1], 2, 0, 3)],
        second_crossing,
    )

    add(
        "BALANCED-TRANSFER",
        "sequence partitions",
        "Split the first COUNT signed amounts into a nonempty prefix and "
        "a nonempty suffix. Return the prefix length minimizing the "
        "absolute difference between their sums. Choose the shorter "
        "prefix on a tie. Return zero if COUNT is less than two. "
        "COUNT is at most 12.",
        [("DATA", ARRAY), ("COUNT", N)],
        """
        01 WS-I PIC 99.
        01 WS-TOTAL PIC S9(9).
        01 WS-LEFT PIC S9(9).
        01 WS-GAP PIC 9(9).
        01 WS-BEST PIC 9(9).
        PROCEDURE DIVISION USING LINKED-ITEMS.
            MOVE 0 TO RESULT WS-TOTAL WS-LEFT
            MOVE 999999999 TO WS-BEST
            PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
                ADD L-DATA(WS-I) TO WS-TOTAL
            END-PERFORM
            PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I >= L-COUNT
                ADD L-DATA(WS-I) TO WS-LEFT
                COMPUTE WS-GAP = FUNCTION ABS(2 * WS-LEFT - WS-TOTAL)
                IF WS-GAP < WS-BEST
                    MOVE WS-GAP TO WS-BEST
                    MOVE WS-I TO RESULT
                END-IF
            END-PERFORM
        """,
        [
            (x, len(x))
            for x in (
                [],
                [5],
                [0, 0],
                [1, 1, 1],
                [9, 2, 11],
                [1, 1, 1, 3],
                [-5, 1, 1, -3],
                [9, -7, 4, 3, -9],
                [2, -2, 2, -2],
                [-999999, 999999, 999999],
            )
        ]
        + [([1, 1, 1, 99], 3)],
        lambda values, n: min(
            range(1, n),
            key=lambda i: abs(sum(values[:i]) - sum(values[i:n])),
            default=0,
        ),
    )

    add(
        "LEVEL-DEBOUNCE",
        "signal filtering",
        "A binary signal starts stable at zero. Read the first COUNT "
        "values (0..12), each zero or one. Commit a change only after "
        "three consecutive readings different from the current stable "
        "value. Count committed changes.",
        [("DATA", ARRAY), ("COUNT", N)],
        """
        01 WS-I PIC 99.
        01 WS-STATE PIC 9.
        01 WS-RUN PIC 9.
        PROCEDURE DIVISION USING LINKED-ITEMS.
            MOVE 0 TO RESULT WS-STATE WS-RUN
            PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
                IF L-DATA(WS-I) = WS-STATE
                    MOVE 0 TO WS-RUN
                ELSE
                    ADD 1 TO WS-RUN
                    IF WS-RUN = 3
                        MOVE L-DATA(WS-I) TO WS-STATE
                        ADD 1 TO RESULT
                        MOVE 0 TO WS-RUN
                    END-IF
                END-IF
            END-PERFORM
        """,
        [
            (x, len(x))
            for x in (
                [],
                [1, 1],
                [1, 1, 1],
                [1] * 6,
                [1, 1, 1, 0, 0],
                [1, 1, 1, 0, 0, 0],
                [1, 1, 0, 1, 1, 0],
                [0, 0, 0, 1, 1, 1, 0, 0, 0],
                [1, 1, 1, 0, 1, 1, 1, 0, 0, 0, 1, 1],
                [1, 1, 1, 0, 0, 0, 1, 1, 1],
            )
        ]
        + [([1, 1, 1, 0, 0, 0], 2)],
        stable_changes,
    )

    add(
        "PLATEAU-TURN",
        "trend reversals",
        "Read the first COUNT signed values (0..12). Ignore equal "
        "adjacent steps. A turn is a change from increasing to decreasing "
        "or vice versa. Return the number of turns.",
        [("DATA", ARRAY), ("COUNT", N)],
        """
        01 WS-I PIC 99.
        01 WS-PREV PIC S9(6).
        01 WS-STEP PIC S9.
        01 WS-LAST PIC S9.
        PROCEDURE DIVISION USING LINKED-ITEMS.
            MOVE 0 TO RESULT WS-LAST
            MOVE L-DATA(1) TO WS-PREV
            PERFORM VARYING WS-I FROM 2 BY 1 UNTIL WS-I > L-COUNT
                COMPUTE WS-STEP = FUNCTION SIGN(L-DATA(WS-I) - WS-PREV)
                IF WS-STEP NOT = 0
                    IF WS-LAST NOT = 0 AND WS-LAST NOT = WS-STEP
                        ADD 1 TO RESULT
                    END-IF
                    MOVE WS-STEP TO WS-LAST
                END-IF
                MOVE L-DATA(WS-I) TO WS-PREV
            END-PERFORM
        """,
        [
            (x, len(x))
            for x in (
                [],
                [1],
                [1, 1, 1],
                [1, 2, 2, 3],
                [1, 2, 2, 1],
                [0, -1, -1, 0, 0, -1],
                [9, 8, 7, 6],
                [1, 3, 1, 3, 1],
                [0, 0, 4, 4, 0, 0, 4, 4],
                [-999999, 999999, 0],
            )
        ]
        + [([4, 3, 4], 2)],
        turns,
    )

    register_text(add)
    register_records(add)


def overnight_xor(a, b, c, d):
    def minutes(start, end):
        return {(start + i) % 1440 for i in range((end - start) % 1440)}

    return len(minutes(a, b) ^ minutes(c, d))


def shared_event(a, b, oa, ob, horizon):
    return min(
        set(range(oa, horizon + 1, a)) & set(range(ob, horizon + 1, b)), default=-1
    )


def exclusive_multiples(done, extra, a, b):
    stop = done + extra + 1
    return sum(done < i for i in set(range(0, stop, a)) ^ set(range(0, stop, b)))


def support_spans(values, count):
    from itertools import combinations

    active = values[:count]
    return sum(
        active[left] == active[right] > 0
        and all(value < active[left] for value in active[left + 1 : right])
        for left, right in combinations(range(count), 2)
    )


def second_crossing(values, count, initial, limit):
    balances = list(accumulate(values[:count], initial=initial))
    crossings = [
        i
        for i, (before, after) in enumerate(pairwise(balances), 1)
        if before < limit <= after
    ]
    return crossings[1] if len(crossings) > 1 else 0


def stable_changes(values, count):
    long_runs = [value for value, run in groupby(values[:count]) if len(list(run)) >= 3]
    return sum(a != b for a, b in pairwise([0, *long_runs]))


def turns(values, count):
    directions = [a < b for a, b in pairwise(values[:count]) if a != b]
    return sum(a != b for a, b in pairwise(directions))


def register_text(add):
    add(
        "MARKED-TOKENS",
        "text fields",
        "Among the first COUNT characters, fields are separated by '|'. "
        "Count nonempty fields that start with 'A' and contain exactly "
        "one uppercase 'X'. Consider the final field even without a "
        "trailing separator. COUNT is 0..24.",
        [("TEXT", TEXT), ("COUNT", N)],
        """
        01 WS-I PIC 99.
        01 WS-LEN PIC 99.
        01 WS-X PIC 99.
        01 WS-START PIC X.
        PROCEDURE DIVISION USING LINKED-ITEMS.
            MOVE 0 TO RESULT WS-LEN WS-X
            PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
                IF L-TEXT(WS-I:1) = "|"
                    IF WS-LEN > 0 AND WS-START = "A" AND WS-X = 1
                        ADD 1 TO RESULT
                    END-IF
                    MOVE 0 TO WS-LEN WS-X
                ELSE
                    IF WS-LEN = 0 MOVE L-TEXT(WS-I:1) TO WS-START
                    END-IF
                    ADD 1 TO WS-LEN
                    IF L-TEXT(WS-I:1) = "X" ADD 1 TO WS-X END-IF
                END-IF
            END-PERFORM
            IF WS-LEN > 0 AND WS-START = "A" AND WS-X = 1
                ADD 1 TO RESULT
            END-IF
        """,
        [
            (s, len(s))
            for s in (
                "",
                "|",
                "A",
                "AX",
                "XA",
                "|AX||AXA|AXX|",
                "Ax|X|AaX|XA",
                "AX|AX|AX",
                "AXA|AXXA|AXAXA",
                "AX|" * 8,
            )
        ]
        + [("AX|AX", 3)],
        lambda s, n: sum(
            field.startswith("A") and field.count("X") == 1
            for field in s[:n].split("|")
        ),
    )

    add(
        "QUOTED-COMMAS",
        "quoted text",
        "Return the number of commas outside double-quoted spans in the "
        "first COUNT characters. Every double quote toggles quoted state. "
        "A pair of consecutive quotes thus leaves the state unchanged. "
        "Start outside quotes. An unclosed span extends through the end. "
        "COUNT is 0..24.",
        [("TEXT", TEXT), ("COUNT", N)],
        """
        01 WS-I PIC 99.
        01 WS-QUOTED PIC 9.
        PROCEDURE DIVISION USING LINKED-ITEMS.
            MOVE 0 TO RESULT WS-QUOTED
            PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
                EVALUATE L-TEXT(WS-I:1)
                    WHEN X"22" COMPUTE WS-QUOTED = 1 - WS-QUOTED
                    WHEN ","
                        IF WS-QUOTED = 0 ADD 1 TO RESULT END-IF
                END-EVALUATE
            END-PERFORM
        """,
        [
            (s, len(s))
            for s in (
                "",
                ",",
                ",,",
                '"a,b",c',
                '"a,b',
                ',""",',
                'a,",",b',
                ',""",",',
                ',",","",,',
                'a,"b""c,d",e',
                "," * 24,
            )
        ]
        + [('"a",b,', 3)],
        lambda s, n: sum(piece.count(",") for piece in s[:n].split('"')[::2]),
    )

    add(
        "PAIRED-KEYS",
        "ordered pairing",
        "In the first COUNT characters, pair an 'A' only with a later "
        "'B'. Each position may be used once; all other characters are "
        "ignored. Return the largest possible number of pairs. COUNT "
        "is 0..24.",
        [("TEXT", TEXT), ("COUNT", N)],
        """
        01 WS-I PIC 99.
        01 WS-OPEN PIC 99.
        PROCEDURE DIVISION USING LINKED-ITEMS.
            MOVE 0 TO RESULT WS-OPEN
            PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
                EVALUATE L-TEXT(WS-I:1)
                    WHEN "A" ADD 1 TO WS-OPEN
                    WHEN "B"
                        IF WS-OPEN > 0
                            SUBTRACT 1 FROM WS-OPEN
                            ADD 1 TO RESULT
                        END-IF
                END-EVALUATE
            END-PERFORM
        """,
        [
            (s, len(s))
            for s in (
                "",
                "A",
                "B",
                "BA",
                "AB",
                "ABAAB",
                "BBBAAA",
                "A_A-B.B",
                "ABBABA",
                "AB" * 12,
            )
        ]
        + [("ABAB", 3)],
        paired_keys,
    )

    add(
        "WILDCARD-OFFSET",
        "pattern search",
        "Find the first occurrence of the first WIDTH characters of MASK "
        "inside the first COUNT characters of TEXT. A question mark in "
        "MASK matches exactly one character, including a space. Other "
        "characters must match literally. Return a 1-based position or "
        "zero if absent. COUNT is 0..24 and WIDTH is 1..24.",
        [("TEXT", TEXT), ("COUNT", N), ("MASK", TEXT), ("WIDTH", N)],
        """
        01 WS-I PIC 99.
        01 WS-J PIC 99.
        01 WS-K PIC 99.
        01 WS-END PIC S9(3).
        PROCEDURE DIVISION USING LINKED-ITEMS.
            MOVE 0 TO RESULT
            COMPUTE WS-END = L-COUNT - L-WIDTH + 1
            PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > WS-END
                MOVE WS-I TO WS-K
                PERFORM VARYING WS-J FROM 1 BY 1 UNTIL WS-J > L-WIDTH
                    IF L-MASK(WS-J:1) NOT = "?"
                        AND L-MASK(WS-J:1) NOT = L-TEXT(WS-K:1)
                        EXIT PERFORM
                    END-IF
                    ADD 1 TO WS-K
                END-PERFORM
                IF WS-J > L-WIDTH MOVE WS-I TO RESULT GOBACK END-IF
            END-PERFORM
        """,
        [
            ("", 0, "?", 1),
            ("abc", 3, "?b", 2),
            ("abc", 3, "b?", 2),
            ("abc", 3, "a??b", 4),
            ("aaaa", 4, "b?", 2),
            ("ababb", 5, "ab?", 3),
            ("x a", 3, "?", 1),
            ("x a", 3, "?a", 2),
            ("xy", 2, "yZ", 1),
            ("a" * 20 + "bcde", 24, "??de", 4),
            ("abcd", 2, "bc", 2),
            ("ab?", 3, "?", 1),
        ],
        wildcard_offset,
    )

    add(
        "LEDGER-CHUNKS",
        "fixed width records",
        "Read COUNT blocks of four characters, where COUNT is 0..6. "
        "Every block contains '+' or '-' followed by three digits. "
        "Return the signed sum of the block amounts. Ignore characters "
        "after the specified blocks and return zero if there are none.",
        [("TEXT", TEXT), ("COUNT", N)],
        """
        01 WS-I PIC 99.
        01 WS-AMOUNT PIC 999.
        PROCEDURE DIVISION USING LINKED-ITEMS.
            MOVE 0 TO RESULT
            PERFORM VARYING WS-I FROM 2 BY 4
                UNTIL WS-I > L-COUNT * 4
                COMPUTE WS-AMOUNT = FUNCTION NUMVAL(L-TEXT(WS-I:3))
                IF L-TEXT(WS-I - 1:1) = "-"
                    SUBTRACT WS-AMOUNT FROM RESULT
                ELSE
                    ADD WS-AMOUNT TO RESULT
                END-IF
            END-PERFORM
        """,
        [
            ("", 0),
            ("+000", 1),
            ("-000", 1),
            ("-012", 1),
            ("+999-998", 2),
            ("-999-999-999", 3),
            ("+017-003+057", 3),
            ("+123-123", 1),
            ("+123-123", 2),
            ("+135+246-333+010-900+224", 6),
            ("ignored", 0),
        ],
        lambda s, n: sum(map(int, (s[i : i + 4] for i in range(0, n * 4, 4)))),
    )

    add(
        "FRAME-LENGTH",
        "framed records",
        "Scan the first COUNT characters. 'S' starts a frame or restarts "
        "an open frame. 'E' closes an open frame. Between S and E each "
        "'D' adds one to the payload length. Count closed frames with "
        "exactly TARGET payload characters. Ignore E and D outside a "
        "frame and ignore an unfinished frame. Input uses S, E and D.",
        [("TEXT", TEXT), ("COUNT", N), ("TARGET", N)],
        """
        01 WS-I PIC 99.
        01 WS-OPEN PIC 9.
        01 WS-D PIC 99.
        PROCEDURE DIVISION USING LINKED-ITEMS.
            MOVE 0 TO RESULT WS-OPEN
            PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
                EVALUATE L-TEXT(WS-I:1)
                    WHEN "S" MOVE 1 TO WS-OPEN MOVE 0 TO WS-D
                    WHEN "D" IF WS-OPEN = 1 ADD 1 TO WS-D END-IF
                    WHEN "E"
                        IF WS-OPEN = 1 AND WS-D = L-TARGET
                            ADD 1 TO RESULT
                        END-IF
                        MOVE 0 TO WS-OPEN
                END-EVALUATE
            END-PERFORM
        """,
        [
            (s, len(s), k)
            for s, k in [
                ("", 0),
                ("SE", 0),
                ("DDESDE", 1),
                ("SDE", 0),
                ("SDDSE", 0),
                ("SDSDDE", 2),
                ("SDDD", 3),
                ("SDESESDDE", 1),
                ("SESE", 0),
                ("SDDDE" * 4, 3),
            ]
        ]
        + [("SDE", 2, 1)],
        closed_frames,
    )

    add(
        "BOUNDED-TAPE",
        "bounded command streams",
        "A cursor starts at 0 and is bounded by 0 and LIMIT inclusive. "
        "Read the first COUNT characters, each '+' or '-'. Each command "
        "tries to move one position in its direction. Ignore a move "
        "outside the bounds and count it as rejected. Return the number "
        "of rejected moves.",
        [("TEXT", TEXT), ("COUNT", N), ("LIMIT", N)],
        """
        01 WS-I PIC 99.
        01 WS-POS PIC 9(3).
        PROCEDURE DIVISION USING LINKED-ITEMS.
            MOVE 0 TO RESULT WS-POS
            PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
                IF L-TEXT(WS-I:1) = "+"
                    IF WS-POS = L-LIMIT ADD 1 TO RESULT
                    ELSE ADD 1 TO WS-POS END-IF
                ELSE
                    IF WS-POS = 0 ADD 1 TO RESULT
                    ELSE SUBTRACT 1 FROM WS-POS END-IF
                END-IF
            END-PERFORM
        """,
        [
            (s, len(s), k)
            for s, k in [
                ("", 0),
                ("+-", 0),
                ("-+", 1),
                ("++--", 1),
                ("++--", 2),
                ("---", 9),
                ("++++", 3),
                ("+-" * 12, 1),
                ("-+" * 12, 1),
                ("++-++++---", 2),
            ]
        ]
        + [("+++", 1, 1)],
        rejected_moves,
    )

    add(
        "NESTING-AREA",
        "nested state totals",
        "The first COUNT characters form a balanced parentheses string. "
        "For each opening parenthesis, add its nesting depth after it opens "
        "to a total. A top-level pair has depth 1. Return the total across "
        "all opening parentheses. COUNT is 0..24.",
        [("TEXT", TEXT), ("COUNT", N)],
        """
        01 WS-I PIC 99.
        01 WS-DEPTH PIC 99.
        PROCEDURE DIVISION USING LINKED-ITEMS.
            MOVE 0 TO RESULT WS-DEPTH
            PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
                IF L-TEXT(WS-I:1) = "("
                    ADD 1 TO WS-DEPTH
                    ADD WS-DEPTH TO RESULT
                ELSE
                    SUBTRACT 1 FROM WS-DEPTH
                END-IF
            END-PERFORM
        """,
        [
            (s, len(s))
            for s in (
                "",
                "()",
                "()()",
                "(())",
                "(()())",
                "(())(())",
                "((()))",
                "((()()))",
                "(" * 12 + ")" * 12,
                "()" * 12,
            )
        ]
        + [("()()(", 4)],
        lambda s, n: sum(
            s[:i].count("(") - s[:i].count(")") + 1
            for i, c in enumerate(s[:n])
            if c == "("
        ),
    )

    add(
        "DIFF-FRAGMENTS",
        "text alignment",
        "Compare the first COUNT characters of LEFT and RIGHT, position by "
        "position. Count runs of consecutive mismatches. Equal characters "
        "end a run. Spaces are ordinary characters. COUNT is 0..24.",
        [("LEFT", TEXT), ("RIGHT", TEXT), ("COUNT", N)],
        """
        01 WS-I PIC 99.
        01 WS-WAS PIC 9.
        PROCEDURE DIVISION USING LINKED-ITEMS.
            MOVE 0 TO RESULT WS-WAS
            PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
                IF L-LEFT(WS-I:1) = L-RIGHT(WS-I:1)
                    MOVE 0 TO WS-WAS
                ELSE
                    IF WS-WAS = 0 ADD 1 TO RESULT END-IF
                    MOVE 1 TO WS-WAS
                END-IF
            END-PERFORM
        """,
        [
            ("", "", 0),
            ("abc", "abc", 3),
            ("abc", "xyz", 3),
            ("abcd", "xbcy", 4),
            ("abcde", "xbxdy", 5),
            ("a c", "abc", 3),
            (" a", "a ", 2),
            ("aaab", "baaa", 4),
            ("axcx", "abcd", 3),
            ("a" * 24, "ba" * 12, 24),
        ],
        lambda a, b, n: sum(
            different
            for different, _ in groupby(
                x != y for x, y in zip(a[:n], b[:n], strict=True)
            )
        ),
    )

    add(
        "PAIRED-SYMBOL-ID",
        "encoded identifiers",
        "Return 1 if TEXT has the structure AADD-AA. Each A is an "
        "uppercase ASCII letter and each D a decimal digit. After the "
        "hyphen, the two letters must repeat the starting pair in reverse "
        "order. Only the seven supplied characters are examined.",
        [("TEXT", "PIC X(7)")],
        """
        PROCEDURE DIVISION USING LINKED-ITEMS.
            MOVE 0 TO RESULT
            IF L-TEXT(1:1) >= "A" AND L-TEXT(1:1) <= "Z"
                AND L-TEXT(2:1) >= "A" AND L-TEXT(2:1) <= "Z"
                AND L-TEXT(3:2) IS NUMERIC
                AND L-TEXT(5:1) = "-"
                AND L-TEXT(6:1) = L-TEXT(2:1)
                AND L-TEXT(7:1) = L-TEXT(1:1)
                MOVE 1 TO RESULT
            END-IF
        """,
        [
            (s,)
            for s in (
                "AB12-BA",
                "AB12-AB",
                "ZZ00-ZZ",
                "az12-za",
                "AZ99-ZA",
                "A112-1A",
                "ABX2-BA",
                "AB12_BA",
                "AB12-B ",
                "AA00-AA",
                "  00-  ",
            )
        ],
        valid_pair_id,
    )


def paired_keys(s, n):
    # Ogni B iniziale in eccesso è impossibile da accoppiare.
    text = s[:n]
    return text.count("B") - max(
        (text[:i].count("B") - text[:i].count("A") for i in range(n + 1)), default=0
    )


def wildcard_offset(text, n, mask, width):
    import re

    pattern = "".join("." if c == "?" else re.escape(c) for c in mask[:width])
    found = re.search(pattern, text[:n])
    return 0 if found is None else found.start() + 1


def closed_frames(s, n, k):
    import re

    return sum(len(payload) == k for payload in re.findall(r"S(D*)E", s[:n]))


def rejected_moves(s, n, limit):
    def follow(state, cmd):
        return min(limit, max(0, state + (1 if cmd == "+" else -1)))

    return sum(a == b for a, b in pairwise(accumulate(s[:n], follow, initial=0)))


def valid_pair_id(s):
    import re

    match = re.fullmatch(r"([A-Z])([A-Z])[0-9]{2}-\2\1", s)
    return int(bool(match))


def register_records(add):
    add(
        "WEIGHTED-WINDOW",
        "weighted windows",
        "For each contiguous window of WIDTH inside the first COUNT "
        "signed values, score it using weights 1 through WIDTH from "
        "left to right. Return the 1-based start with the greatest score, "
        "choosing the earliest tie. Return zero if WIDTH exceeds COUNT. "
        "COUNT is 0..12 and WIDTH is positive.",
        [("DATA", ARRAY), ("COUNT", N), ("WIDTH", N)],
        """
        01 WS-I PIC 99.
        01 WS-J PIC 99.
        01 WS-K PIC 99.
        01 WS-LIMIT PIC S9(3).
        01 WS-SCORE PIC S9(9).
        01 WS-BEST PIC S9(9).
        PROCEDURE DIVISION USING LINKED-ITEMS.
            MOVE 0 TO RESULT
            COMPUTE WS-LIMIT = L-COUNT - L-WIDTH + 1
            PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > WS-LIMIT
                MOVE 0 TO WS-SCORE
                MOVE WS-I TO WS-K
                PERFORM VARYING WS-J FROM 1 BY 1 UNTIL WS-J > L-WIDTH
                    COMPUTE WS-SCORE = WS-SCORE +
                        WS-J * L-DATA(WS-K)
                    ADD 1 TO WS-K
                END-PERFORM
                IF RESULT = 0 OR WS-SCORE > WS-BEST
                    MOVE WS-I TO RESULT
                    MOVE WS-SCORE TO WS-BEST
                END-IF
            END-PERFORM
        """,
        [
            (x, len(x), k)
            for x, k in [
                ([], 1),
                ([7], 1),
                ([7], 2),
                ([2, 4, 0], 2),
                ([-9, -5, -8], 2),
                ([0, 0, 0], 2),
                ([1, 0, 1], 1),
                ([4, 3, 2, 1], 4),
                ([999999, -999999, 999999, -999999], 2),
                ([0, 0, 0, 0, 1], 2),
            ]
        ]
        + [([1, 0, 999], 2, 1)],
        best_weighted_window,
    )

    add(
        "FIRST-FIT-DOCKS",
        "capacity allocation",
        "Process the first COUNT parcel weights in input order. Place "
        "each parcel into the earliest opened dock with enough unused "
        "capacity. Open a dock only when none fit. Each new dock has "
        "CAPACITY and every weight is positive and at most CAPACITY. "
        "Return the number of opened docks. COUNT is 0..12.",
        [("DATA", ARRAY), ("COUNT", N), ("CAPACITY", N)],
        """
        01 WS-I PIC 99.
        01 WS-J PIC 99.
        01 WS-REST OCCURS 12 TIMES PIC 9(3).
        PROCEDURE DIVISION USING LINKED-ITEMS.
            MOVE 0 TO RESULT
            PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
                PERFORM VARYING WS-J FROM 1 BY 1 UNTIL WS-J > RESULT
                    IF WS-REST(WS-J) >= L-DATA(WS-I) EXIT PERFORM
                    END-IF
                END-PERFORM
                IF WS-J > RESULT
                    ADD 1 TO RESULT
                    MOVE L-CAPACITY TO WS-REST(WS-J)
                END-IF
                SUBTRACT L-DATA(WS-I) FROM WS-REST(WS-J)
            END-PERFORM
        """,
        [
            (x, len(x), k)
            for x, k in [
                ([], 5),
                ([5], 5),
                ([5] * 12, 5),
                ([1] * 12, 12),
                ([4, 4, 2, 2], 6),
                ([4, 2, 2, 4], 6),
                ([6, 3, 3, 3], 9),
                ([2, 5, 4, 7, 1, 3, 8], 10),
                ([6, 6, 6, 4, 4, 4], 10),
                ([1], 999),
            ]
        ]
        + [([4, 4, 4], 1, 7)],
        docks,
    )

    add(
        "AGE-BAND-PAIRS",
        "record pairs",
        "For each pair i<j among the first COUNT records, test whether "
        "their group IDs are equal and the absolute difference between "
        "their ages is at least LOW and at most HIGH. Count all such "
        "pairs. COUNT is 0..12 and LOW is at most HIGH.",
        [("GROUPS", ARRAY), ("AGES", ARRAY), ("COUNT", N), ("LOW", N), ("HIGH", N)],
        """
        01 WS-I PIC 99.
        01 WS-J PIC 99.
        01 WS-GAP PIC 9(7).
        PROCEDURE DIVISION USING LINKED-ITEMS.
            MOVE 0 TO RESULT
            PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I >= L-COUNT
                COMPUTE WS-J = WS-I + 1
                PERFORM UNTIL WS-J > L-COUNT
                    IF L-GROUPS(WS-I) = L-GROUPS(WS-J)
                        COMPUTE WS-GAP = FUNCTION ABS(
                            L-AGES(WS-I) - L-AGES(WS-J))
                        IF WS-GAP >= L-LOW AND WS-GAP <= L-HIGH
                            ADD 1 TO RESULT
                        END-IF
                    END-IF
                    ADD 1 TO WS-J
                END-PERFORM
            END-PERFORM
        """,
        [
            (g, a, len(g), lo, hi)
            for g, a, lo, hi in [
                ([], [], 0, 1),
                ([2], [8], 0, 1),
                ([1, 1], [9, 9], 0, 0),
                ([1, 1, 1], [9, 12, 15], 3, 3),
                ([1, 2, 1], [9, 9, 13], 3, 4),
                ([0] * 12, list(range(12)), 0, 99),
                ([2, 2, 2], [9, 7, 10], 1, 2),
                ([1, 2, 1, 2], [0, 9, 4, 6], 1, 3),
                ([-1, -1], [999, 0], 0, 998),
                ([1, 2, 1], [0, 1, 2], 2, 2),
            ]
        ]
        + [([2, 2], [8, 8], 1, 0, 0)],
        age_pairs,
    )

    add(
        "STOCK-FIFO",
        "inventory age",
        "Read COUNT events (0..12) in order. At position i a positive "
        "quantity adds that many units to stock with arrival index i. "
        "A negative quantity removes its absolute number from the oldest "
        "stock first. Unfilled demand is discarded. Return the 1-based "
        "arrival index of the oldest remaining unit or zero if empty.",
        [("DATA", ARRAY), ("COUNT", N)],
        """
        01 WS-I PIC 99.
        01 WS-HEAD PIC 99.
        01 WS-ASK PIC 9(7).
        01 WS-QTY OCCURS 12 TIMES PIC 9(6).
        PROCEDURE DIVISION USING LINKED-ITEMS.
            MOVE 1 TO WS-HEAD
            PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
                MOVE 0 TO WS-QTY(WS-I)
                IF L-DATA(WS-I) > 0
                    MOVE L-DATA(WS-I) TO WS-QTY(WS-I)
                ELSE
                    COMPUTE WS-ASK = FUNCTION ABS(L-DATA(WS-I))
                    PERFORM UNTIL WS-ASK = 0 OR WS-HEAD >= WS-I
                        IF WS-QTY(WS-HEAD) <= WS-ASK
                            SUBTRACT WS-QTY(WS-HEAD) FROM WS-ASK
                            MOVE 0 TO WS-QTY(WS-HEAD)
                            ADD 1 TO WS-HEAD
                        ELSE
                            SUBTRACT WS-ASK FROM WS-QTY(WS-HEAD)
                            MOVE 0 TO WS-ASK
                        END-IF
                    END-PERFORM
                END-IF
            END-PERFORM
            MOVE 0 TO RESULT
            PERFORM UNTIL WS-HEAD > L-COUNT
                IF WS-QTY(WS-HEAD) > 0 MOVE WS-HEAD TO RESULT GOBACK
                END-IF
                ADD 1 TO WS-HEAD
            END-PERFORM
        """,
        [
            (x, len(x))
            for x in (
                [],
                [0],
                [5],
                [5, 4, -3],
                [5, 4, -5],
                [5, 4, -6],
                [-9, 2, 0],
                [4, -9, 6],
                [1, 1, -2, 3],
                [-1, -1, -1],
                [3, 4, 0, -9, 0, 1],
            )
        ]
        + [([4, -4], 1)],
        oldest_stock,
    )

    add(
        "LOCKER-CYCLES",
        "permutation components",
        "The first COUNT entries (0..12) are a permutation of the numbers "
        "1 through COUNT. Position i leads to the position stored at i. "
        "Return the number of distinct cycles of exactly LENGTH positions. "
        "Self-loops count as cycles of length one. LENGTH is positive.",
        [("DATA", ARRAY), ("COUNT", N), ("LENGTH", N)],
        """
        01 WS-I PIC 99.
        01 WS-J PIC 99.
        01 WS-LEN PIC 99.
        01 WS-VISITED OCCURS 12 TIMES PIC 9.
        PROCEDURE DIVISION USING LINKED-ITEMS.
            MOVE 0 TO RESULT
            PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
                MOVE 0 TO WS-VISITED(WS-I)
            END-PERFORM
            PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
                MOVE WS-I TO WS-J
                MOVE 0 TO WS-LEN
                PERFORM UNTIL WS-VISITED(WS-J) = 1
                    MOVE 1 TO WS-VISITED(WS-J)
                    ADD 1 TO WS-LEN
                    MOVE L-DATA(WS-J) TO WS-J
                END-PERFORM
                IF WS-LEN = L-LENGTH ADD 1 TO RESULT END-IF
            END-PERFORM
        """,
        [
            (x, len(x), k)
            for x, k in [
                ([], 1),
                ([1], 1),
                ([1], 2),
                ([2, 1], 2),
                ([2, 1, 4, 3], 2),
                ([2, 3, 1, 4], 3),
                ([2, 3, 1, 4], 1),
                (list(range(1, 13)), 1),
                (list(range(2, 13)) + [1], 12),
                ([2, 3, 4, 5, 1, 6], 2),
                ([3, 5, 1, 2, 4], 3),
            ]
        ],
        cycles_of_length,
    )

    add(
        "SIGNAL-SPREAD",
        "barrier propagation",
        "The first COUNT positions contain -1 for a wall, 0 for an "
        "unlit position or 1 for an initially lit position. In one round "
        "every lit position illuminates its immediate open neighbors "
        "simultaneously. Walls block movement. Return the number of lit "
        "positions after ROUNDS, including those initially lit. COUNT "
        "is 0..12.",
        [("DATA", ARRAY), ("COUNT", N), ("ROUNDS", N)],
        """
        01 WS-I PIC 99.
        01 WS-D PIC 9(3).
        01 WS-LIT OCCURS 12 TIMES PIC 9.
        PROCEDURE DIVISION USING LINKED-ITEMS.
            MOVE 999 TO WS-D
            PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
                MOVE 0 TO WS-LIT(WS-I)
                EVALUATE L-DATA(WS-I)
                    WHEN -1 MOVE 999 TO WS-D
                    WHEN 1 MOVE 0 TO WS-D MOVE 1 TO WS-LIT(WS-I)
                    WHEN 0
                        IF WS-D < 999 ADD 1 TO WS-D END-IF
                        IF WS-D < 999 AND WS-D <= L-ROUNDS
                            MOVE 1 TO WS-LIT(WS-I)
                        END-IF
                END-EVALUATE
            END-PERFORM
            MOVE 999 TO WS-D
            MOVE 0 TO RESULT
            PERFORM VARYING WS-I FROM L-COUNT BY -1 UNTIL WS-I < 1
                EVALUATE L-DATA(WS-I)
                    WHEN -1 MOVE 999 TO WS-D
                    WHEN 1 MOVE 0 TO WS-D
                    WHEN 0
                        IF WS-D < 999 ADD 1 TO WS-D END-IF
                        IF WS-D < 999 AND WS-D <= L-ROUNDS
                            MOVE 1 TO WS-LIT(WS-I)
                        END-IF
                END-EVALUATE
                ADD WS-LIT(WS-I) TO RESULT
            END-PERFORM
        """,
        [
            (x, len(x), rounds)
            for x, rounds in [
                ([], 0),
                ([0], 999),
                ([1], 0),
                ([1, 0, 0], 0),
                ([1, 0, 0], 1),
                ([1, 0, 0], 2),
                ([0, 0, 1], 1),
                ([1, 0, -1, 0, 1, 0, -1, 0], 99),
                ([1, -1, 0, 0], 999),
                ([1, 0, 0, 0, 1], 2),
                ([-1] * 12, 7),
            ]
        ],
        spread,
    )

    add(
        "CHECKPOINT-STEPS",
        "path counting",
        "Start at position zero and finish at position COUNT (0..12). "
        "Each forward step has length one or three. You may jump over "
        "blocked positions, but may only land on entries with value zero. "
        "The first COUNT values are the blocked flags for positions 1 "
        "through COUNT. Count distinct step sequences reaching COUNT. "
        "There is one empty sequence when COUNT is zero.",
        [("DATA", ARRAY), ("COUNT", N)],
        """
        01 WS-I PIC 99.
        01 WS-SLOT PIC 99.
        01 WS-WAYS OCCURS 13 TIMES PIC 9(6).
        PROCEDURE DIVISION USING LINKED-ITEMS.
            MOVE 1 TO WS-WAYS(1)
            PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
                COMPUTE WS-SLOT = WS-I + 1
                MOVE 0 TO WS-WAYS(WS-SLOT)
                IF L-DATA(WS-I) = 0
                    MOVE WS-WAYS(WS-I) TO WS-WAYS(WS-SLOT)
                    IF WS-I >= 3
                        ADD WS-WAYS(WS-I - 2) TO WS-WAYS(WS-SLOT)
                    END-IF
                END-IF
            END-PERFORM
            MOVE WS-WAYS(L-COUNT + 1) TO RESULT
        """,
        [
            (x, len(x))
            for x in (
                [],
                [0],
                [1],
                [0, 0, 0],
                [1, 1, 0],
                [0, 0, 1],
                [0] * 12,
                [1, 1, 0] * 4,
                [0, 1, 1, 0, 0],
                [0, 0, 0, 1, 0, 0, 0],
            )
        ]
        + [([0, 0, 0, 1], 3)],
        paths,
    )

    add(
        "DEPOT-WEIGHT",
        "weighted routing",
        "An integer depot may occupy any signed coordinate. For each of "
        "the first COUNT sites its cost is WEIGHT times the absolute "
        "distance from the depot. Weights are in 1..99 and coordinates "
        "in -99..99. Return the smallest depot coordinate among minimum "
        "total-cost choices. Return zero if COUNT is zero. COUNT is 0..12.",
        [("COORDS", ARRAY), ("WEIGHTS", ARRAY), ("COUNT", N)],
        """
        01 WS-I PIC 99.
        01 WS-X PIC S9(3).
        01 WS-COST PIC 9(7).
        01 WS-BEST PIC 9(7).
        PROCEDURE DIVISION USING LINKED-ITEMS.
            MOVE 0 TO RESULT
            IF L-COUNT = 0 GOBACK END-IF
            MOVE 9999999 TO WS-BEST
            PERFORM VARYING WS-X FROM -99 BY 1 UNTIL WS-X > 99
                MOVE 0 TO WS-COST
                PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
                    COMPUTE WS-COST = WS-COST + L-WEIGHTS(WS-I) *
                        FUNCTION ABS(WS-X - L-COORDS(WS-I))
                END-PERFORM
                IF WS-COST < WS-BEST
                    MOVE WS-COST TO WS-BEST
                    MOVE WS-X TO RESULT
                END-IF
            END-PERFORM
        """,
        [
            (x, w, len(x))
            for x, w in [
                ([], []),
                ([4], [1]),
                ([-7], [99]),
                ([0, 10], [1, 1]),
                ([-10, 0], [1, 1]),
                ([0, 10], [2, 1]),
                ([0, 10], [1, 2]),
                ([6, -5, 2], [2, 10, 3]),
                ([-99, 99, -99], [99, 99, 1]),
                ([3, 2, 1], [1, 1, 1]),
                ([8, 8, 7], [20, 20, 39]),
            ]
        ]
        + [([1, 99], [1, 99], 1)],
        depot,
    )

    add(
        "QUEUE-DEADLINE",
        "service waiting",
        "One server starts idle at time zero. Read the first COUNT "
        "requests in the given order, with nondecreasing nonnegative arrivals. "
        "Service takes DUR units for every accepted request. At arrival, "
        "reject a request if its earliest possible service start is more "
        "than WAIT units later. Rejecting a request occupies no time. "
        "Return the number rejected. DUR is positive and COUNT is 0..12.",
        [("DATA", ARRAY), ("COUNT", N), ("DUR", N), ("WAIT", N)],
        """
        01 WS-I PIC 99.
        01 WS-NEXT PIC 9(8).
        01 WS-START PIC 9(8).
        PROCEDURE DIVISION USING LINKED-ITEMS.
            MOVE 0 TO RESULT WS-NEXT
            PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
                COMPUTE WS-START = FUNCTION MAX(WS-NEXT, L-DATA(WS-I))
                IF WS-START - L-DATA(WS-I) > L-WAIT
                    ADD 1 TO RESULT
                ELSE
                    COMPUTE WS-NEXT = WS-START + L-DUR
                END-IF
            END-PERFORM
        """,
        [
            (x, len(x), d, w)
            for x, d, w in [
                ([], 1, 0),
                ([0], 9, 0),
                ([0, 0], 9, 0),
                ([0, 2, 4], 2, 0),
                ([0, 1, 4], 3, 1),
                ([0, 1, 4], 3, 2),
                ([0, 0, 0, 2], 2, 2),
                ([0, 0, 0, 2], 2, 1),
                ([0] * 12, 1, 9),
                ([99, 100, 100, 102], 2, 1),
                ([999999] * 3, 999, 999),
            ]
        ]
        + [([0, 0], 1, 1, 0)],
        rejected_requests,
    )

    add(
        "PULSE-MAJORITY",
        "threshold windows",
        "Read the first COUNT signed values (0..12). Count full contiguous "
        "windows of five values in which at least three values are strictly "
        "above LIMIT and both end values are at most LIMIT. Return zero "
        "when COUNT is less than five.",
        [("DATA", ARRAY), ("COUNT", N), ("LIMIT", INT)],
        """
        01 WS-I PIC 99.
        01 WS-J PIC 99.
        01 WS-LIMIT PIC S9(3).
        PROCEDURE DIVISION USING LINKED-ITEMS.
            MOVE 0 TO RESULT
            COMPUTE WS-LIMIT = L-COUNT - 4
            PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > WS-LIMIT
                IF L-DATA(WS-I) <= L-LIMIT
                    AND L-DATA(WS-I + 4) <= L-LIMIT
                    COMPUTE WS-J = WS-I + 1
                    PERFORM UNTIL WS-J = WS-I + 4
                        OR L-DATA(WS-J) <= L-LIMIT
                        ADD 1 TO WS-J
                    END-PERFORM
                    IF WS-J = WS-I + 4 ADD 1 TO RESULT END-IF
                END-IF
            END-PERFORM
        """,
        [
            (x, len(x), k)
            for x, k in [
                ([], 0),
                ([0, 1, 1, 0], 0),
                ([0, 1, 1, 1, 0], 0),
                ([0, 1, 0, 1, 0], 0),
                ([1, 2, 3, 4, 1], 1),
                ([1, 2, 3, 4, 1], 0),
                ([0, 1, 1, 1, 0, 1, 1, 1, 0], 0),
                ([-8, -6, -6, -6, -8], -7),
                ([5] * 12, 5),
                ([2, 2, 3, 3, 3, 2, 2], 2),
            ]
        ]
        + [([0, 1, 1, 1, 0], 4, 0)],
        pulse_windows,
    )

    add(
        "FRAME-BUDGET",
        "discrete budgeting",
        "Construct consecutive square frames of side lengths 1 through "
        "k. A frame of side length s consumes exactly 8*s units of stock "
        "plus OVERHEAD units. Return the greatest k whose cumulative cost "
        "fits within STOCK. Return zero if the first frame cannot be "
        "built. STOCK and OVERHEAD are in 0..999999.",
        [("STOCK", "PIC 9(6)"), ("OVERHEAD", "PIC 9(6)")],
        """
        01 WS-SIDE PIC 9(4).
        01 WS-COST PIC 9(7).
        01 WS-LEFT PIC 9(6).
        PROCEDURE DIVISION USING LINKED-ITEMS.
            MOVE 0 TO RESULT
            MOVE L-STOCK TO WS-LEFT
            MOVE 1 TO WS-SIDE
            PERFORM UNTIL 1 = 2
                COMPUTE WS-COST = 8 * WS-SIDE + L-OVERHEAD
                IF WS-COST > WS-LEFT GOBACK END-IF
                SUBTRACT WS-COST FROM WS-LEFT
                ADD 1 TO RESULT WS-SIDE
            END-PERFORM
        """,
        [
            (0, 0),
            (7, 0),
            (8, 0),
            (23, 0),
            (24, 0),
            (47, 0),
            (48, 0),
            (29, 3),
            (30, 3),
            (100, 99),
            (999999, 0),
            (999999, 999991),
        ],
        frames_affordable,
    )


def best_weighted_window(values, n, width):
    return max(
        range(1, n - width + 2),
        key=lambda i: sum(
            weight * v for weight, v in enumerate(values[i - 1 : i - 1 + width], 1)
        ),
        default=0,
    )


def docks(values, n, capacity):
    # Liste dei pesi assegnati. La capacità rimanente si ricalcola da zero.
    opened = []
    for weight in values[:n]:
        candidates = [
            parcel_list
            for parcel_list in opened
            if sum(parcel_list) + weight <= capacity
        ]
        if candidates:
            candidates[0].append(weight)
        else:
            opened.append([weight])
    return len(opened)


def age_pairs(groups, ages, n, low, high):
    from itertools import combinations

    records = zip(groups[:n], ages[:n], strict=True)
    return sum(
        a == b and low <= abs(x - y) <= high
        for ((a, x), (b, y)) in combinations(records, 2)
    )


def oldest_stock(values, n):
    from collections import deque

    stock = deque()
    for i, qty in enumerate(values[:n], 1):
        if qty >= 0:
            stock.extend([i] * qty)
        else:
            for _ in range(min(-qty, len(stock))):
                stock.popleft()
    return stock[0] if stock else 0


def cycles_of_length(values, n, length):
    def follow(start):
        order = [start]
        current = values[start - 1]
        while current != start:
            order.append(current)
            current = values[current - 1]
        return frozenset(order)

    cycles = {follow(i) for i in range(1, n + 1)}
    return sum(len(group) == length for group in cycles)


def spread(values, n, rounds):
    walls = {i for i, v in enumerate(values[:n]) if v == -1}
    lit = {i for i, v in enumerate(values[:n]) if v == 1}
    for _ in range(min(n, rounds)):
        lit |= {i for j in lit for i in (j - 1, j + 1) if 0 <= i < n and i not in walls}
    return len(lit)


def paths(flags, n):
    def walk(position):
        if position == n:
            return 1
        return sum(
            walk(target)
            for target in (position + 1, position + 3)
            if target <= n and flags[target - 1] == 0
        )

    return walk(0)


def depot(coords, weights, n):
    if n == 0:
        return 0
    threshold = sum(weights[:n])
    weight_sum = 0
    for coord, weight in sorted(zip(coords[:n], weights[:n], strict=True)):
        weight_sum += weight
        if 2 * weight_sum >= threshold:
            return coord
    raise ValueError("Pesi insufficienti")


def rejected_requests(values, n, duration, wait):
    starts = []
    for arrival in values[:n]:
        intervals = [(start, start + duration) for start in starts]
        acceptable = (
            t
            for t in range(arrival, arrival + wait + 1)
            if all(t >= end or t + duration <= start for start, end in intervals)
        )
        start = next(acceptable, None)
        if start is not None:
            starts.append(start)
    return n - len(starts)


def pulse_windows(values, n, limit):
    pattern = (False, True, True, True, False)
    is_high = tuple(x > limit for x in values[:n])
    return sum(is_high[i : i + 5] == pattern for i in range(n - 4))


def frames_affordable(stock, overhead):
    return max(
        k for k in range(isqrt(stock) + 1) if 4 * k * (k + 1) + overhead * k <= stock
    )
