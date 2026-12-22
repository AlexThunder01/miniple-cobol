"""Final test V3, medium level: one loop, or one value carried along."""

from collections import Counter
from fractions import Fraction
from functools import partial
from itertools import accumulate
from math import prod
import re

from base_v3 import NUMBER, TEXT, task

medium = partial(task, "medium")
UPPER = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"


def record_jumps(data, n, gap):
    kept = []
    for value in data[:n]:
        if not kept or value - kept[-1] >= gap:
            kept.append(value)
    return len(kept)


medium(
    "RECORD-JUMPS", "single loop",
    """Read the first COUNT scores (0..12) in order. The first score sets the
    record. A later score sets a new record only if it is at least GAP points
    above the current record. Return how many times a record is set,
    including the first. GAP is positive.""",
    "DATA:A COUNT:n GAP:n", NUMBER, "I:99 BEST:S9(6)",
    """
    MOVE 0 TO RESULT
    PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
        IF WS-I = 1 OR L-DATA(WS-I) >= WS-BEST + L-GAP
            MOVE L-DATA(WS-I) TO WS-BEST
            ADD 1 TO RESULT
        END-IF
    END-PERFORM
    """,
    record_jumps,
    lambda r: (
        n := r.randint(4, 12), [v + 3 * i for i, v in enumerate(r.table(n, -9, 9))]
    )[::-1] + (r.randint(1, 6),),
    [([5], 0, 1), ([-7], 1, 3), ([1, 3, 4, 6], 4, 2), ([1, 3, 5, 7], 4, 2)],
)

medium(
    "ZIGZAG-TOTAL", "single loop",
    """Read the first COUNT values (0..12) in order and skip every zero. Add
    the first value that is not zero, subtract the next one, add the one
    after it, and keep alternating. Return the total.""",
    "DATA:A COUNT:n", NUMBER, "I:99 SIGN-NOW:S9",
    """
    MOVE 0 TO RESULT
    MOVE 1 TO WS-SIGN-NOW
    PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
        IF L-DATA(WS-I) NOT = 0
            COMPUTE RESULT = RESULT + WS-SIGN-NOW * L-DATA(WS-I)
            COMPUTE WS-SIGN-NOW = 0 - WS-SIGN-NOW
        END-IF
    END-PERFORM
    """,
    lambda d, n: sum((k := [v for v in d[:n] if v])[::2]) - sum(k[1::2]),
    lambda r: (
        n := r.randint(2, 12), [v * r.randint(0, 3) for v in r.table(n, -20, 30)]
    )[::-1],
    [([4, 9], 0), ([0, 5, 0, 3], 4), ([6, 0, 0, 2, 7], 5), ([-3, -8], 2)],
)


def falling_stretch(data, n):
    spans = [
        (j - i, -i)
        for i in range(n)
        for j in range(i + 1, n + 1)
        if all(a > b for a, b in zip(data[i:j], data[i + 1 : j]))
    ]
    return 1 - max(spans)[1] if spans else 0


medium(
    "FALLING-STRETCH", "single loop",
    """Among the first COUNT values (0..12), find the longest stretch of
    neighbours in which every value is smaller than the one before it. A
    single value is a stretch of length one. Return the position of the first
    value of that stretch, counted from 1. Choose the earliest stretch on a
    tie. Return zero if COUNT is zero.""",
    "DATA:A COUNT:n", NUMBER, "I,START-NOW,BEST,LEN:99",
    """
    MOVE 0 TO RESULT WS-BEST
    MOVE 1 TO WS-START-NOW
    PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
        IF WS-I > 1
            IF L-DATA(WS-I) >= L-DATA(WS-I - 1)
                MOVE WS-I TO WS-START-NOW
            END-IF
        END-IF
        COMPUTE WS-LEN = WS-I - WS-START-NOW + 1
        IF WS-LEN > WS-BEST
            MOVE WS-LEN TO WS-BEST
            MOVE WS-START-NOW TO RESULT
        END-IF
    END-PERFORM
    """,
    falling_stretch,
    lambda r: (n := r.randint(4, 12), r.table(n, 0, 20))[::-1],
    [([7], 0), ([7], 1), ([1, 2, 3], 3), ([5, 5, 4, 4, 3], 5), ([1, 9, 8, 2, 7, 5], 6)],
)


def persistence(n):
    return 0 if n < 10 else 1 + persistence(prod(map(int, str(n))))


medium(
    "DIGIT-ROUNDS", "nested loops",
    """Start with NUMBER, written without leading zeros. In each round,
    replace the number with the product of its decimal digits. Stop when it
    has a single digit. Return the number of rounds. A number that starts
    with one digit needs zero rounds.""",
    "NUMBER:9(6)", NUMBER, "N,P,REST:9(6) D:9",
    """
    MOVE 0 TO RESULT
    MOVE L-NUMBER TO WS-N
    PERFORM UNTIL WS-N < 10
        MOVE 1 TO WS-P
        PERFORM UNTIL WS-N = 0
            DIVIDE WS-N BY 10 GIVING WS-REST REMAINDER WS-D
            COMPUTE WS-P = WS-P * WS-D
            MOVE WS-REST TO WS-N
        END-PERFORM
        MOVE WS-P TO WS-N
        ADD 1 TO RESULT
    END-PERFORM
    """,
    persistence,
    lambda r: (int("".join(r.choice("23456789") for _ in range(r.randint(2, 6)))),),
    [(7,), (10,), (39,), (999,), (679,), (6788,), (68889,)],
)


def smoothed(data, n):
    level = 0
    for i, value in enumerate(data[:n]):
        level = value if i == 0 else (3 * level + value) // 4
    return level


medium(
    "SMOOTHED-LEVEL", "single loop",
    """A sensor gives the first COUNT readings (0..12), all zero or more. The
    level starts at the first reading. For every later reading, the new level
    is three times the old level plus the reading, divided by 4 and rounded
    down. Return the final level, or zero without readings.""",
    "DATA:A COUNT:n", NUMBER, "I:99 LEVEL:9(7)",
    """
    MOVE 0 TO WS-LEVEL
    PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
        IF WS-I = 1
            MOVE L-DATA(1) TO WS-LEVEL
        ELSE
            COMPUTE WS-LEVEL = (3 * WS-LEVEL + L-DATA(WS-I)) / 4
        END-IF
    END-PERFORM
    MOVE WS-LEVEL TO RESULT
    """,
    smoothed,
    lambda r: (n := r.randint(2, 12), r.table(n, 0, 400))[::-1],
    [([50], 0), ([50, 9], 1), ([10, 13], 2), ([10, 14], 2), ([0, 3, 3], 3)],
)

medium(
    "NEAREST-SLOT", "single loop",
    """Return the position, counted from 1, of the entry among the first
    COUNT values that is closest to TARGET. If several entries are equally
    close, return the last of them. Return zero if COUNT is zero. COUNT is in
    0..12.""",
    "DATA:A COUNT:n TARGET:i", NUMBER, "I:99 GAP,BEST:9(7)",
    """
    MOVE 0 TO RESULT
    MOVE 9999999 TO WS-BEST
    PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
        COMPUTE WS-GAP = FUNCTION ABS(L-DATA(WS-I) - L-TARGET)
        IF WS-GAP <= WS-BEST
            MOVE WS-GAP TO WS-BEST
            MOVE WS-I TO RESULT
        END-IF
    END-PERFORM
    """,
    lambda d, n, t: min(
        range(1, n + 1), key=lambda i: (abs(d[i - 1] - t), -i), default=0
    ),
    lambda r: (n := r.randint(3, 12), r.table(n, -30, 30))[::-1]
    + (r.randint(-20, 20),),
    [([4], 0, 4), ([3, 5, 9], 3, 4), ([5, 1, 5, 2], 4, 5), ([-9], 1, 900)],
)

medium(
    "DIGIT-COMPLEMENT", "single loop",
    """Copy TEXT to RESULT, but replace every decimal digit with the digit
    that must be added to it to make 9. For example, 2 becomes 7. All other
    characters stay the same.""",
    "TEXT:t", TEXT, "I:99 D:9",
    """
    MOVE L-TEXT TO RESULT
    PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 24
        IF L-TEXT(WS-I:1) >= "0" AND L-TEXT(WS-I:1) <= "9"
            MOVE L-TEXT(WS-I:1) TO WS-D
            COMPUTE WS-D = 9 - WS-D
            MOVE WS-D TO RESULT(WS-I:1)
        END-IF
    END-PERFORM
    """,
    lambda s: re.sub("[0-9]", lambda m: str(9 - int(m[0])), s),
    lambda r: ("X" + r.text(r.randint(5, 18), "0123456789abKZ-. ").strip(),),
    [("no digits",), ("0123456789",), ("a9-b0/c5",), ("12 more digits make it 4",)],
)

medium(
    "MIRROR-MATCHES", "single loop",
    """Look at the first COUNT characters of TEXT (0..24). Compare the first
    of them with the last, the second with the one before the last, and so
    on up to the middle. Return how many of these pairs hold equal
    characters. A middle character without a partner is not counted. Spaces
    are ordinary characters.""",
    "TEXT:t COUNT:n", NUMBER, "I,J,HALF:99",
    """
    MOVE 0 TO RESULT
    DIVIDE L-COUNT BY 2 GIVING WS-HALF
    PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > WS-HALF
        COMPUTE WS-J = L-COUNT + 1 - WS-I
        IF L-TEXT(WS-I:1) = L-TEXT(WS-J:1)
            ADD 1 TO RESULT
        END-IF
    END-PERFORM
    """,
    lambda s, n: sum(a == b for a, b in zip(s[:n], s[:n][::-1])) // 2
    if n % 2 == 0
    else (sum(a == b for a, b in zip(s[:n], s[:n][::-1])) - 1) // 2,
    lambda r: (n := r.randint(6, 24), r.text(n, r.choice(["ab", "abc", "aab"])))[::-1],
    [("aa", 0), ("a", 1), ("abca", 4), ("abcba", 5), ("aabbaa", 5)],
)


def spaced_pair(data, n, gap):
    return min(
        (abs(data[i] - data[j]) for j in range(n) for i in range(j - gap + 1)),
        default=-1,
    )


medium(
    "SPACED-PAIR", "nested loops",
    """Consider every pair of positions among the first COUNT values (0..12)
    that are at least GAP places apart. Return the smallest absolute
    difference between the two values of such a pair. Return -1 if no pair is
    far enough apart. GAP is positive.""",
    "DATA:A COUNT:n GAP:n", NUMBER, "I,J:999 DIFF:9(7)",
    """
    MOVE -1 TO RESULT
    PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
        COMPUTE WS-J = WS-I + L-GAP
        PERFORM UNTIL WS-J > L-COUNT
            COMPUTE WS-DIFF =
                FUNCTION ABS(L-DATA(WS-I) - L-DATA(WS-J))
            IF RESULT = -1 OR WS-DIFF < RESULT
                MOVE WS-DIFF TO RESULT
            END-IF
            ADD 1 TO WS-J
        END-PERFORM
    END-PERFORM
    """,
    spaced_pair,
    lambda r: (n := r.randint(4, 9), r.table(n, -90, 90))[::-1] + (r.randint(1, 4),),
    [([3], 1, 1), ([3, 8], 2, 1), ([3, 8], 2, 2), ([1, 2, 9, 5], 4, 2), ([5, 9, 5], 3, 2)],
)

medium(
    "CLEAR-VIEW", "nested loops",
    """The first COUNT entries (0..12) are the heights of houses in a row.
    A house has a clear view if every house after it is strictly lower. The
    last house always has a clear view. Return the sum of the heights of all
    houses with a clear view.""",
    "DATA:A COUNT:n", NUMBER, "I,J:99 OPEN-VIEW:9",
    """
    MOVE 0 TO RESULT
    PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
        MOVE 1 TO WS-OPEN-VIEW
        COMPUTE WS-J = WS-I + 1
        PERFORM UNTIL WS-J > L-COUNT
            IF L-DATA(WS-J) >= L-DATA(WS-I)
                MOVE 0 TO WS-OPEN-VIEW
            END-IF
            ADD 1 TO WS-J
        END-PERFORM
        IF WS-OPEN-VIEW = 1
            ADD L-DATA(WS-I) TO RESULT
        END-IF
    END-PERFORM
    """,
    lambda d, n: sum({*accumulate(d[:n][::-1], max)}),
    lambda r: (n := r.randint(3, 12), r.table(n, 1, 40))[::-1],
    [([8], 0), ([8], 1), ([5, 5], 2), ([9, 2, 6, 6, 1], 5), ([4, 3, 2, 1], 4)],
)

medium(
    "LETTER-VARIETY", "nested loops",
    """Return how many different letters occur in the first COUNT characters
    of TEXT (0..24). Uppercase and lowercase forms of a letter are the same
    letter. Ignore every character that is not a letter from A to Z.""",
    "TEXT:t COUNT:n", NUMBER, "I,J:99 ABC:X(26) FOUND:9",
    """
    MOVE "ABCDEFGHIJKLMNOPQRSTUVWXYZ" TO WS-ABC
    MOVE 0 TO RESULT
    PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 26
        MOVE 0 TO WS-FOUND
        PERFORM VARYING WS-J FROM 1 BY 1 UNTIL WS-J > L-COUNT
            IF FUNCTION UPPER-CASE(L-TEXT(WS-J:1))
                = WS-ABC(WS-I:1)
                MOVE 1 TO WS-FOUND
            END-IF
        END-PERFORM
        ADD WS-FOUND TO RESULT
    END-PERFORM
    """,
    lambda s, n: len({c for c in s[:n].upper() if c in UPPER}),
    lambda r: (n := r.randint(4, 24), r.text(n, "aAbBcCdDeEfgHiJ .-37"))[::-1],
    [("abc", 0), ("aA", 2), ("12 -", 4), ("Zz Y", 4), ("abcdefghijklmnopqrstuvwx", 24)],
)

medium(
    "ABOVE-AVERAGE", "multiple loops",
    """Return the sum of those values among the first COUNT entries (0..12)
    that are strictly greater than the exact average of these entries. Do not
    round the average. Return zero if COUNT is zero.""",
    "DATA:A COUNT:n", NUMBER, "I:99 TOTAL:S9(8)",
    """
    MOVE 0 TO RESULT WS-TOTAL
    PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
        ADD L-DATA(WS-I) TO WS-TOTAL
    END-PERFORM
    PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
        IF L-DATA(WS-I) * L-COUNT > WS-TOTAL
            ADD L-DATA(WS-I) TO RESULT
        END-IF
    END-PERFORM
    """,
    lambda d, n: sum(v for v in d[:n] if v > Fraction(sum(d[:n]), n)),
    lambda r: (n := r.randint(2, 12), r.table(n, -30, 60))[::-1],
    [([9], 0), ([9], 1), ([1, 2], 2), ([3, 4, 4], 3), ([-5, -2, -2, -4], 4)],
)

medium(
    "BALANCE-POINT", "multiple loops",
    """Return the first position P among the first COUNT values (0..12) for
    which the sum of all values before P equals the sum of all values after
    P. The value at P belongs to neither side, and an empty side has sum
    zero. Return zero if there is no such position.""",
    "DATA:A COUNT:n", NUMBER, "I:99 RIGHT-SUM,LEFT-SUM:S9(8)",
    """
    MOVE 0 TO RESULT WS-LEFT-SUM WS-RIGHT-SUM
    PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
        ADD L-DATA(WS-I) TO WS-RIGHT-SUM
    END-PERFORM
    PERFORM VARYING WS-I FROM 1 BY 1
        UNTIL WS-I > L-COUNT OR RESULT > 0
        SUBTRACT L-DATA(WS-I) FROM WS-RIGHT-SUM
        IF WS-LEFT-SUM = WS-RIGHT-SUM
            MOVE WS-I TO RESULT
        END-IF
        ADD L-DATA(WS-I) TO WS-LEFT-SUM
    END-PERFORM
    """,
    lambda d, n: next(
        (i + 1 for i in range(n) if sum(d[:i]) == sum(d[i + 1 : n])), 0
    ),
    lambda r: (n := r.randint(4, 12), r.table(n, -3, 4))[::-1],
    [([5], 0), ([5], 1), ([2, 2], 2), ([1, 7, 3, 6, 5, 6], 6), ([3, 9, 1, 2], 4)],
)

medium(
    "LATE-PEAKS", "window aggregation",
    """Slide a window of SPAN neighbouring values over the first COUNT
    values (0..12). Return how many full windows end with a value that is
    strictly greater than every other value in the window. SPAN is at least
    2. Return zero if no full window fits.""",
    "DATA:A COUNT:n SPAN:n", NUMBER, "I,J,FIRST-POS:99 OK:9",
    """
    MOVE 0 TO RESULT
    PERFORM VARYING WS-I FROM L-SPAN BY 1 UNTIL WS-I > L-COUNT
        MOVE 1 TO WS-OK
        COMPUTE WS-FIRST-POS = WS-I - L-SPAN + 1
        PERFORM VARYING WS-J FROM WS-FIRST-POS BY 1
            UNTIL WS-J >= WS-I
            IF L-DATA(WS-J) >= L-DATA(WS-I)
                MOVE 0 TO WS-OK
            END-IF
        END-PERFORM
        ADD WS-OK TO RESULT
    END-PERFORM
    """,
    lambda d, n, k: sum(
        max(d[i : i + k - 1]) < d[i + k - 1] for i in range(n - k + 1)
    ),
    lambda r: (
        n := r.randint(6, 12),
        [v + 2 * i for i, v in enumerate(r.table(n, 0, 8))],
    )[::-1] + (r.randint(2, 4),),
    [([1, 2], 2, 3), ([1, 2, 3], 3, 3), ([2, 2, 2], 3, 2), ([4, 1, 5, 5, 6], 5, 2)],
)

medium(
    "PACKING-RATE", "binary search",
    """The first COUNT entries (1..12) are piles of 1..99 parcels. A machine
    packs RATE parcels each hour, but works on only one pile during an hour,
    even if that pile runs out early. Return the smallest whole RATE that
    packs every pile within HOURS hours. HOURS is at least COUNT.""",
    "DATA:A COUNT:n HOURS:9(3)", NUMBER, "I:99 LOW,HIGH,MID:9(3) NEED,ONE:9(4)",
    """
    MOVE 1 TO WS-LOW
    MOVE 99 TO WS-HIGH
    PERFORM UNTIL WS-LOW >= WS-HIGH
        COMPUTE WS-MID = (WS-LOW + WS-HIGH) / 2
        MOVE 0 TO WS-NEED
        PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
            COMPUTE WS-ONE = (L-DATA(WS-I) + WS-MID - 1) / WS-MID
            ADD WS-ONE TO WS-NEED
        END-PERFORM
        IF WS-NEED <= L-HOURS
            MOVE WS-MID TO WS-HIGH
        ELSE
            COMPUTE WS-LOW = WS-MID + 1
        END-IF
    END-PERFORM
    MOVE WS-LOW TO RESULT
    """,
    lambda d, n, h: next(
        k for k in range(1, 100) if sum(len(range(0, v, k)) for v in d[:n]) <= h
    ),
    lambda r: (n := r.randint(2, 8), r.table(n, 1, 99))[::-1] + (r.randint(12, 40),),
    [([99], 1, 1), ([99], 1, 2), ([3, 6, 7, 11], 4, 8), ([5, 5], 2, 10), ([30, 11, 23], 3, 3)],
)


def fewest_canoes(data, n, limit):
    best = {frozenset(): 0}
    people = range(n)

    def solve(left):
        if left not in best:
            first = max(left)
            rest = left - {first}
            options = [solve(rest)]
            options += [
                solve(rest - {j}) for j in rest if data[first] + data[j] <= limit
            ]
            best[left] = 1 + min(options)
        return best[left]

    return solve(frozenset(people))


medium(
    "CANOE-PAIRS", "two pointers",
    """The first COUNT entries (0..12) are the weights of people, in
    nondecreasing order. Each canoe carries one or two people with a total
    weight of at most LIMIT. Nobody weighs more than LIMIT. Return the
    smallest number of canoes that carries everyone.""",
    "DATA:A COUNT:n LIMIT:i", NUMBER, "I,J:99",
    """
    MOVE 0 TO RESULT
    MOVE 1 TO WS-I
    MOVE L-COUNT TO WS-J
    PERFORM UNTIL WS-I > WS-J
        IF WS-I < WS-J
            IF L-DATA(WS-I) + L-DATA(WS-J) <= L-LIMIT
                ADD 1 TO WS-I
            END-IF
        END-IF
        SUBTRACT 1 FROM WS-J
        ADD 1 TO RESULT
    END-PERFORM
    """,
    fewest_canoes,
    lambda r: (
        n := r.randint(3, 11), sorted(r.randint(30, 100) for _ in range(n))
    )[::-1] + (r.randint(100, 150),),
    [([50], 0, 90), ([50], 1, 50), ([40, 60], 2, 100), ([40, 61], 2, 100), ([30] * 12, 12, 60)],
)

medium(
    "EXTREME-GAP", "sorting and selection",
    """From the first COUNT values (1..12), add the TOP largest entries and
    subtract the TOP smallest entries. Equal values count as separate
    entries, and an entry can belong to both groups. TOP is in 1..COUNT.
    Return the result.""",
    "DATA:A COUNT:n TOP:n", NUMBER, "I,J,K:99 T*12:S9(6) SWAP:S9(6)",
    """
    PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
        MOVE L-DATA(WS-I) TO WS-T(WS-I)
    END-PERFORM
    PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I >= L-COUNT
        COMPUTE WS-K = WS-I + 1
        PERFORM VARYING WS-J FROM WS-K BY 1 UNTIL WS-J > L-COUNT
            IF WS-T(WS-J) < WS-T(WS-I)
                MOVE WS-T(WS-I) TO WS-SWAP
                MOVE WS-T(WS-J) TO WS-T(WS-I)
                MOVE WS-SWAP TO WS-T(WS-J)
            END-IF
        END-PERFORM
    END-PERFORM
    MOVE 0 TO RESULT
    PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-TOP
        COMPUTE WS-J = L-COUNT + 1 - WS-I
        COMPUTE RESULT = RESULT + WS-T(WS-J) - WS-T(WS-I)
    END-PERFORM
    """,
    lambda d, n, k: sum(sorted(d[:n])[-k:]) - sum(sorted(d[:n])[:k]),
    lambda r: (n := r.randint(2, 12), r.table(n, -80, 80))[::-1] + (r.randint(1, 2),),
    [([6], 1, 1), ([6, -6], 2, 1), ([4, 4, 9], 3, 2), ([3, 1, 2, 5], 4, 3)],
)

def bounce_sum(cells, count):
    rows, columns = (0, 1, 2, 1), (0, 1, 2, 3, 2, 1)
    return sum(cells[4 * rows[i % 4] + columns[i % 6]] for i in range(count))


medium(
    "BOUNCE-SUM", "grid traversal",
    """CELLS holds a grid with 3 rows and 4 columns, row by row. A ball starts
    on the top left cell and moves diagonally, one row down and one column to
    the right at each step. When the next step would leave the grid at the
    top or bottom, the ball first reverses its row direction. When it would
    leave at the left or right, it first reverses its column direction. Both
    can happen at once. Return the sum of the values of the first COUNT cells
    the ball stands on, including the start. Count a cell again each time the
    ball comes back to it. COUNT is in 0..40.""",
    "CELLS:A COUNT:n", NUMBER, "I,R,C,P:S99 DR,DC:S9",
    """
    MOVE 0 TO RESULT
    MOVE 1 TO WS-R WS-C WS-DR WS-DC
    PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
        COMPUTE WS-P = (WS-R - 1) * 4 + WS-C
        ADD L-CELLS(WS-P) TO RESULT
        IF WS-R + WS-DR < 1 OR WS-R + WS-DR > 3
            COMPUTE WS-DR = 0 - WS-DR
        END-IF
        IF WS-C + WS-DC < 1 OR WS-C + WS-DC > 4
            COMPUTE WS-DC = 0 - WS-DC
        END-IF
        ADD WS-DR TO WS-R
        ADD WS-DC TO WS-C
    END-PERFORM
    """,
    bounce_sum,
    lambda r: ([r.randint(-40, 90) for _ in range(12)], r.randint(3, 40)),
    [([5] * 12, 0), ([1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12], 4),
     ([1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12], 7), ([0, 0, 1, 0, 0, 0, 0, 0, 9, 0, 0, 0], 13)],
)


def turnstile(text, n):
    log = re.sub("CP", "+", re.sub("C+", lambda m: "w" * (len(m[0]) - 1) + "C", text[:n]))
    return 10000 * log.count("+") + 100 * log.count("w") + log.count("P")


medium(
    "TURNSTILE-LOG", "state machine",
    """A turnstile starts locked. Read the first COUNT characters of TEXT
    (0..24), each C for a coin or P for a push. A coin unlocks a locked
    turnstile and is wasted on an unlocked one. A push on an unlocked
    turnstile lets one person pass and locks it again. A push on a locked
    turnstile raises an alarm. Return 10000 times the people who passed plus
    100 times the wasted coins plus the number of alarms.""",
    "TEXT:t COUNT:n", NUMBER, "I:99 OPEN-NOW:9",
    """
    MOVE 0 TO RESULT WS-OPEN-NOW
    PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
        IF L-TEXT(WS-I:1) = "C"
            IF WS-OPEN-NOW = 1
                ADD 100 TO RESULT
            END-IF
            MOVE 1 TO WS-OPEN-NOW
        ELSE
            IF WS-OPEN-NOW = 1
                ADD 10000 TO RESULT
            ELSE
                ADD 1 TO RESULT
            END-IF
            MOVE 0 TO WS-OPEN-NOW
        END-IF
    END-PERFORM
    """,
    turnstile,
    lambda r: (n := r.randint(4, 24), r.text(n, "CP"))[::-1],
    [("CP", 0), ("CC", 2), ("PP", 2), ("CCPPC", 5)],
)


def caret_caps(text):
    return re.sub(r"\^(.?)", lambda m: m[1].upper(), text)


medium(
    "CARET-CAPS", "state machine",
    """Scan TEXT from left to right and build RESULT. A caret (^) is removed
    and the character after it is copied in uppercase. A caret that follows a
    removed caret is copied as an ordinary caret and has no further effect.
    Copy all other characters unchanged. TEXT never ends with a caret that
    should be removed.""",
    "TEXT:t", TEXT, "I,OUT-POS:99 LIFTED:9",
    """
    MOVE SPACES TO RESULT
    MOVE 0 TO WS-OUT-POS WS-LIFTED
    PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 24
        IF L-TEXT(WS-I:1) = "^" AND WS-LIFTED = 0
            MOVE 1 TO WS-LIFTED
        ELSE
            ADD 1 TO WS-OUT-POS
            MOVE L-TEXT(WS-I:1) TO RESULT(WS-OUT-POS:1)
            IF WS-LIFTED = 1
                MOVE FUNCTION UPPER-CASE(L-TEXT(WS-I:1))
                    TO RESULT(WS-OUT-POS:1)
                MOVE 0 TO WS-LIFTED
            END-IF
        END-IF
    END-PERFORM
    """,
    caret_caps,
    lambda r: (r.text(r.randint(5, 17), "^^^abcdeR7 ").strip() + "z",),
    [("plain text",), ("^cobol",), ("a^^b^^^c",), ("^7^Q^x",), ("this one is 24 long ^^^z",)],
)


def snack_machine(data, n, price):
    change = held = 0
    for coin in data[:n]:
        held += coin
        if held >= price:
            change, held = change + held - price, 0
    return change


medium(
    "SNACK-MACHINE", "state machine",
    """A machine sells one snack for PRICE cents. Insert the first COUNT
    coins (0..12) in order. As soon as the inserted money reaches PRICE, the
    machine gives a snack, returns the money above PRICE as change and starts
    again from zero. Return the total change given. Money left in the machine
    at the end is not change.""",
    "DATA:A COUNT:n PRICE:9(3)", NUMBER, "I:99 HELD:9(5)",
    """
    MOVE 0 TO RESULT WS-HELD
    PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
        ADD L-DATA(WS-I) TO WS-HELD
        IF WS-HELD >= L-PRICE
            COMPUTE RESULT = RESULT + WS-HELD - L-PRICE
            MOVE 0 TO WS-HELD
        END-IF
    END-PERFORM
    """,
    snack_machine,
    lambda r: (
        n := r.randint(4, 12), [r.choice([5, 10, 20, 50]) for _ in range(n)]
    )[::-1] + (r.randint(30, 95),),
    [([50], 0, 40), ([50], 1, 40), ([20, 20, 20], 3, 60), ([50, 50, 50, 5], 4, 45)],
)


def pair_collapse(text, n):
    text = text[:n]
    while (shorter := re.sub(r"(.)\1", "", text, count=1)) != text:
        text = shorter
    return text


medium(
    "PAIR-COLLAPSE", "stack or queue",
    """Take the first COUNT characters of TEXT (1..24), all lowercase
    letters. While two neighbouring characters are equal, remove both of
    them, which can bring other equal characters together. Return the letters
    that remain, in order. At least one letter always remains.""",
    "TEXT:t COUNT:n", TEXT, "I,TOP:99",
    """
    MOVE SPACES TO RESULT
    MOVE 0 TO WS-TOP
    PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
        IF WS-TOP = 0
            MOVE 1 TO WS-TOP
            MOVE L-TEXT(WS-I:1) TO RESULT(1:1)
        ELSE
            IF RESULT(WS-TOP:1) = L-TEXT(WS-I:1)
                MOVE SPACE TO RESULT(WS-TOP:1)
                SUBTRACT 1 FROM WS-TOP
            ELSE
                ADD 1 TO WS-TOP
                MOVE L-TEXT(WS-I:1) TO RESULT(WS-TOP:1)
            END-IF
        END-IF
    END-PERFORM
    """,
    pair_collapse,
    lambda r: (n := 2 * r.randint(2, 11) + 1, r.text(n, "aabbc"))[::-1],
    [("abbacde", 7), ("aaa", 3), ("abcd", 3), ("cabbaccb", 7)],
)


def rover(text, n):
    place, step = 5 + 5j, 1j
    for c in text[:n]:
        if c != "F":
            step *= 1j if c == "L" else -1j
        elif 0 <= (place + step).real <= 9 and 0 <= (place + step).imag <= 9:
            place += step
    facing = [1j, 1, -1j, -1].index(step) + 1
    return int(100 * place.real + 10 * place.imag + facing)


medium(
    "ROVER-FACING", "simulation",
    """A rover stands on a square field whose coordinates X and Y both go
    from 0 to 9. It starts at X = 5 and Y = 5 and faces north. Read the first
    COUNT characters of TEXT (0..24): L turns it left by a quarter, R turns it
    right by a quarter, and F moves it one square forward. North increases Y
    and east increases X. A move that would leave the field is skipped.
    Return 100 times X plus 10 times Y plus the final direction, which is 1
    for north, 2 for east, 3 for south and 4 for west.""",
    "TEXT:t COUNT:n", NUMBER, "I:99 X,Y:9(2) DIR:9",
    """
    MOVE 5 TO WS-X WS-Y
    MOVE 1 TO WS-DIR
    PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
        EVALUATE L-TEXT(WS-I:1)
            WHEN "R"
                COMPUTE WS-DIR = FUNCTION MOD(WS-DIR, 4) + 1
            WHEN "L"
                COMPUTE WS-DIR = FUNCTION MOD(WS-DIR + 2, 4) + 1
            WHEN "F"
                EVALUATE TRUE
                    WHEN WS-DIR = 1 AND WS-Y < 9
                        ADD 1 TO WS-Y
                    WHEN WS-DIR = 2 AND WS-X < 9
                        ADD 1 TO WS-X
                    WHEN WS-DIR = 3 AND WS-Y > 0
                        SUBTRACT 1 FROM WS-Y
                    WHEN WS-DIR = 4 AND WS-X > 0
                        SUBTRACT 1 FROM WS-X
                END-EVALUATE
        END-EVALUATE
    END-PERFORM
    COMPUTE RESULT = 100 * WS-X + 10 * WS-Y + WS-DIR
    """,
    rover,
    lambda r: (n := r.randint(6, 24), r.text(n, "FFFFFLR"))[::-1],
    [("F", 0), ("FFFFFFF", 7), ("LFFFFFFFL", 9), ("RFFFFFRFFFFFFFF", 15), ("RR", 2),
     ("LFFFFFFRFFRFFFFLLFRFFLF", 23)],
)


def fuel_route(legs, n, start, cap, fill):
    done, fuel = 0, start
    while done < n and legs[done] <= fuel:
        fuel = min(cap, fuel - legs[done] + fill)
        done += 1
    return done * 1000 + fuel


medium(
    "FUEL-ROUTE", "simulation",
    """A truck starts with START litres in a tank of CAP litres. The first
    COUNT entries (0..12) are the litres needed for each leg. The truck stops
    for good before the first leg that needs more fuel than it has. After
    each finished leg it adds FILL litres, but the tank never holds more than
    CAP. Return 1000 times the number of finished legs plus the litres left
    at the end.""",
    "DATA:A COUNT:n START:9(3) CAP:9(3) FILL:n", NUMBER, "I:99 FUEL:S9(6)",
    """
    MOVE 0 TO RESULT
    MOVE L-START TO WS-FUEL
    PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
        IF L-DATA(WS-I) > WS-FUEL
            EXIT PERFORM
        END-IF
        COMPUTE WS-FUEL = FUNCTION MIN(L-CAP,
            WS-FUEL - L-DATA(WS-I) + L-FILL)
        ADD 1000 TO RESULT
    END-PERFORM
    ADD WS-FUEL TO RESULT
    """,
    fuel_route,
    lambda r: (n := r.randint(3, 12), r.table(n, 10, 60))[::-1]
    + (r.randint(50, 100), 100, r.randint(10, 40)),
    [([5], 0, 30, 90, 9), ([30], 1, 30, 90, 0), ([31], 1, 30, 90, 0), ([1, 1], 2, 88, 90, 20)],
)


def grid_near(i):
    row, col = divmod(i, 4)
    return [
        a * 4 + b
        for a, b in ((row - 1, col), (row + 1, col), (row, col - 1), (row, col + 1))
        if 0 <= a < 3 and 0 <= b < 4
    ]


medium(
    "PEAK-CELLS", "grid traversal",
    """CELLS holds a grid with 3 rows and 4 columns, row by row. A cell is a
    peak if it is strictly greater than every cell that shares a side with
    it. Return the sum of the values of all peaks, or zero if there are
    none.""",
    "CELLS:A", NUMBER, "R,C,P:99 OK:9",
    """
    MOVE 0 TO RESULT
    PERFORM VARYING WS-P FROM 1 BY 1 UNTIL WS-P > 12
        COMPUTE WS-R = (WS-P - 1) / 4
        COMPUTE WS-C = WS-P - 1 - WS-R * 4
        MOVE 1 TO WS-OK
        IF WS-R > 0
            IF L-CELLS(WS-P - 4) >= L-CELLS(WS-P)
                MOVE 0 TO WS-OK
            END-IF
        END-IF
        IF WS-R < 2
            IF L-CELLS(WS-P + 4) >= L-CELLS(WS-P)
                MOVE 0 TO WS-OK
            END-IF
        END-IF
        IF WS-C > 0
            IF L-CELLS(WS-P - 1) >= L-CELLS(WS-P)
                MOVE 0 TO WS-OK
            END-IF
        END-IF
        IF WS-C < 3
            IF L-CELLS(WS-P + 1) >= L-CELLS(WS-P)
                MOVE 0 TO WS-OK
            END-IF
        END-IF
        IF WS-OK = 1
            ADD L-CELLS(WS-P) TO RESULT
        END-IF
    END-PERFORM
    """,
    lambda c: sum(v for i, v in enumerate(c) if all(c[j] < v for j in grid_near(i))),
    lambda r: ([r.randint(-20, 40) for _ in range(12)],),
    [([5] * 12,), ([1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12],),
     ([9, 1, 1, 7, 1, 1, 1, 1, 8, 1, 1, 6],),
     ([-20, 37, -14, 31, 22, 22, 35, -11, -17, -4, -12, -11],),
     ([-12, 33, 39, 8, 39, 20, 14, 12, 39, 20, 28, 15],)],
)


def talk_picker(starts, ends, n):
    best = [0] * (n + 1)
    for i in range(1, n + 1):
        before = sum(e <= starts[i - 1] for e in ends[: i - 1])
        best[i] = max(best[i - 1], best[before] + 1)
    return best[n]


def talks(r):
    n = r.randint(3, 12)
    pairs = sorted(((s := r.randint(0, 40)) + r.randint(1, 12), s) for _ in range(n))
    return [s for _, s in pairs], [e for e, _ in pairs], n


medium(
    "TALK-PICKER", "greedy allocation",
    """There are COUNT talks (0..12). Talk I runs from STARTS(I) to ENDS(I),
    and every talk ends after it starts. The talks are listed in
    nondecreasing order of their ends, and no time is negative. A visitor attends whole talks, one at
    a time, and can start a talk at the moment another one ends. Return the
    largest number of talks one visitor can attend.""",
    "STARTS:A ENDS:A COUNT:n", NUMBER, "I:99 FREE-AT:S9(6)",
    """
    MOVE 0 TO RESULT
    MOVE -999999 TO WS-FREE-AT
    PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
        IF L-STARTS(WS-I) >= WS-FREE-AT
            ADD 1 TO RESULT
            MOVE L-ENDS(WS-I) TO WS-FREE-AT
        END-IF
    END-PERFORM
    """,
    talk_picker,
    talks,
    [([1], [2], 0), ([1, 2], [2, 3], 2), ([1, 1], [2, 3], 2), ([0, 2, 4, 6], [2, 4, 6, 8], 4)],
)


def toll_stairs(data, n):
    def ways(at):
        if at == n:
            return [0]
        return [
            data[at + s - 1] + rest
            for s in (1, 2) if at + s <= n
            for rest in ways(at + s)
        ]
    return min(ways(0))


medium(
    "TOLL-STAIRS", "dynamic programming",
    """A staircase has COUNT steps (0..12). Entry I is the toll for standing
    on step I. Start below step 1 and climb one or two steps at a time. Pay
    the toll of every step you land on, and finish exactly on step COUNT.
    Return the smallest total toll. With no steps the total is zero.""",
    "DATA:A COUNT:n", NUMBER, "I:99 A,B,C:S9(9)",
    """
    MOVE 0 TO WS-A WS-B
    PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
        COMPUTE WS-C = FUNCTION MIN(WS-A, WS-B) + L-DATA(WS-I)
        MOVE WS-B TO WS-A
        MOVE WS-C TO WS-B
    END-PERFORM
    MOVE WS-B TO RESULT
    """,
    toll_stairs,
    lambda r: (n := r.randint(2, 12), r.table(n, 1, 60))[::-1],
    [([8], 0), ([8], 1), ([8, 3], 2), ([1, 9, 1, 1, 9, 1], 6)],
)


def keyed_shift(text, key):
    out, used = "", 0
    for c in text:
        if c in UPPER:
            c = UPPER[(UPPER.index(c) + int(key[used % len(key)])) % 26]
            used += 1
        out += c
    return out


medium(
    "KEYED-SHIFT", "single loop",
    """KEY holds four digits. Replace the first uppercase letter of TEXT with
    the letter that is as many places later in the alphabet as the first
    digit says, the second letter using the second digit, and so on. After
    the fourth digit, start again from the first. After Z continue with A.
    Copy every other character unchanged and without using a digit.""",
    "TEXT:t KEY:X(4)", TEXT, "I,K:99 D:9 N:999 ABC:X(26)",
    """
    MOVE "ABCDEFGHIJKLMNOPQRSTUVWXYZ" TO WS-ABC
    MOVE L-TEXT TO RESULT
    MOVE 1 TO WS-K
    PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 24
        IF L-TEXT(WS-I:1) >= "A" AND L-TEXT(WS-I:1) <= "Z"
            MOVE L-KEY(WS-K:1) TO WS-D
            COMPUTE WS-N = FUNCTION ORD(L-TEXT(WS-I:1))
                - FUNCTION ORD("A") + WS-D
            COMPUTE WS-N = FUNCTION MOD(WS-N, 26) + 1
            MOVE WS-ABC(WS-N:1) TO RESULT(WS-I:1)
            COMPUTE WS-K = FUNCTION MOD(WS-K, 4) + 1
        END-IF
    END-PERFORM
    """,
    keyed_shift,
    lambda r: (
        "Q" + r.text(r.randint(4, 18), "ABCXYZMNT -3").strip(),
        f"{r.randint(1, 9999):04d}",
    ),
    [("ZEBRA", "1000"), ("A-B C", "1234"), ("XYZXYZ", "9035"), ("THE LAST LETTER COUNTS-Z", "4207")],
)


def trail_length(data, n, start):
    seen = []
    while start and start not in seen:
        seen.append(start)
        start = data[start - 1]
    return 100 * len(seen) + (seen[-1] if seen else 0)


medium(
    "TRAIL-LENGTH", "pointer chasing",
    """Each of the first COUNT entries (1..12) holds the number of the next
    stop after that position, in 1..COUNT, or zero if the trail ends there.
    Begin at stop START and follow the trail. End when there is no next stop
    or when the next stop was already visited. Return 100 times the number of
    visited stops plus the number of the last stop visited.""",
    "DATA:A COUNT:n START:n", NUMBER, "AT,LAST-STOP:99 SEEN*12:9",
    """
    PERFORM VARYING WS-AT FROM 1 BY 1 UNTIL WS-AT > 12
        MOVE 0 TO WS-SEEN(WS-AT)
    END-PERFORM
    MOVE 0 TO RESULT
    MOVE L-START TO WS-AT
    PERFORM UNTIL WS-AT = 0
        IF WS-SEEN(WS-AT) = 1
            EXIT PERFORM
        END-IF
        MOVE 1 TO WS-SEEN(WS-AT)
        MOVE WS-AT TO WS-LAST-STOP
        ADD 100 TO RESULT
        MOVE L-DATA(WS-AT) TO WS-AT
    END-PERFORM
    ADD WS-LAST-STOP TO RESULT
    """,
    trail_length,
    lambda r: (n := r.randint(5, 12), [r.randint(0, n) for _ in range(n)])[::-1]
    + (r.randint(1, 5),),
    [([0], 1, 1), ([1], 1, 1), ([2, 3, 1], 3, 2), ([3, 0, 2], 3, 1)],
)


def vote_margin(data, n):
    top = Counter(v for v in data[:n] if 1 <= v <= 5).most_common(2) + [(0, 0)] * 2
    return 10 * top[0][1] + top[0][1] - top[1][1]


medium(
    "VOTE-MARGIN", "tallying",
    """The first COUNT entries (0..12) are votes. A vote for candidate 1
    through 5 is valid and any other number is ignored. Let W be the highest
    number of votes for one candidate, and let S be the highest number of
    votes among the other four candidates. Return 10 times W plus the
    difference W minus S.""",
    "DATA:A COUNT:n", NUMBER, "I:99 V*5:99 W,S:99",
    """
    PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 5
        MOVE 0 TO WS-V(WS-I)
    END-PERFORM
    PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
        IF L-DATA(WS-I) >= 1 AND L-DATA(WS-I) <= 5
            ADD 1 TO WS-V(L-DATA(WS-I))
        END-IF
    END-PERFORM
    MOVE 0 TO WS-W WS-S
    PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 5
        IF WS-V(WS-I) > WS-W
            MOVE WS-W TO WS-S
            MOVE WS-V(WS-I) TO WS-W
        ELSE
            IF WS-V(WS-I) > WS-S
                MOVE WS-V(WS-I) TO WS-S
            END-IF
        END-IF
    END-PERFORM
    COMPUTE RESULT = 10 * WS-W + WS-W - WS-S
    """,
    vote_margin,
    lambda r: (
        n := r.randint(3, 12), [r.choice([0, 1, 2, 2, 3, 4, 5, 5, 5, 6, -1]) for _ in range(n)]
    )[::-1],
    [([1], 0), ([6, 0, -2], 3), ([5, 5, 1, 1], 4), ([1, 1, 1, 2], 4)],
)

medium(
    "UNPACK-RUNS", "decoding",
    """TEXT starts with PAIRS pairs of characters (1..8). Each pair is one
    digit in 1..9 followed by one letter, and means that the letter is
    repeated that many times. Return the unpacked letters in order. They
    never exceed 24 characters.""",
    "TEXT:X(16) PAIRS:n", TEXT, "I,K,P,OUT-POS:99 D:9",
    """
    MOVE SPACES TO RESULT
    MOVE 0 TO WS-OUT-POS
    PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-PAIRS
        COMPUTE WS-P = 2 * WS-I - 1
        MOVE L-TEXT(WS-P:1) TO WS-D
        PERFORM VARYING WS-K FROM 1 BY 1 UNTIL WS-K > WS-D
            ADD 1 TO WS-OUT-POS
            MOVE L-TEXT(WS-P + 1:1) TO RESULT(WS-OUT-POS:1)
        END-PERFORM
    END-PERFORM
    """,
    lambda s, n: "".join(c * int(d) for d, c in re.findall("([1-9])(.)", s)[:n]),
    lambda r: (
        n := r.randint(2, 7),
        "".join(r.choice("112334") + r.choice("abcXYZ") for _ in range(8)),
    )[::-1],
    [("1a", 1), ("9x9y6z", 3), ("3k2k", 2), ("2a3b", 1)],
)

medium(
    "MONEY-TEXT", "number parsing",
    """TEXT holds an amount of money such as 1,234.50 or -12.05, starting in
    the first position. It has an optional minus sign, digits that may be
    grouped with commas, a period and exactly two digits for the cents.
    Spaces follow the amount. Return the amount in cents.""",
    "TEXT:X(13)", NUMBER, "I:99 D:9 NEG:9",
    """
    MOVE 0 TO RESULT WS-NEG
    PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 13
        EVALUATE TRUE
            WHEN L-TEXT(WS-I:1) = "-"
                MOVE 1 TO WS-NEG
            WHEN L-TEXT(WS-I:1) >= "0" AND L-TEXT(WS-I:1) <= "9"
                MOVE L-TEXT(WS-I:1) TO WS-D
                COMPUTE RESULT = RESULT * 10 + WS-D
        END-EVALUATE
    END-PERFORM
    IF WS-NEG = 1
        COMPUTE RESULT = 0 - RESULT
    END-IF
    """,
    lambda s: round(Fraction(s.replace(",", "")) * 100),
    lambda r: (
        f"{r.choice([1, 1, -1]) * r.choice([r.randint(1, 99999), r.randint(1, 9999999)]) / 100:,.2f}",
    ),
    [("0.00",), ("-0.07",), ("1,000.00",), ("-1,234,567.89",), ("25.10",)],
)

medium(
    "THOUSANDS-TEXT", "number formatting",
    """Write the whole number VALUE with a comma between groups of three
    digits, counted from the right. Put a minus sign directly before a
    negative number and write no other signs, leading zeros or leading
    spaces.""",
    "VALUE:S9(8)", "PIC X(12)", "E:---,---,--9",
    """
    MOVE L-VALUE TO WS-E
    MOVE FUNCTION TRIM(WS-E LEADING) TO RESULT
    """,
    lambda v: f"{v:,}",
    lambda r: (r.choice([-1, 1]) * r.randint(10 ** (k := r.randint(3, 7)), 10 ** (k + 1) - 1),),
    [(0,), (-999,), (1000,), (-1000,), (99999999,), (-10203040,)],
)


def weighted_check(text, n):
    total = sum(int(c) * (2 + i % 6) for i, c in enumerate(reversed(text[:n])))
    return next(k for k in range(11) if (total + k) % 11 == 0)


medium(
    "WEIGHTED-CHECK", "check digits",
    """The first COUNT characters of TEXT (1..12) are digits. Starting from
    the last of these digits and moving left, multiply the digits by 2, 3, 4,
    5, 6 and 7, then start again from 2. Add the products. Return the
    smallest number, zero or more, that must be added to reach a multiple of
    11.""",
    "TEXT:X(12) COUNT:n", NUMBER, "I:99 W,D:9 S:9(4)",
    """
    MOVE 0 TO WS-S
    MOVE 2 TO WS-W
    PERFORM VARYING WS-I FROM L-COUNT BY -1 UNTIL WS-I = 0
        MOVE L-TEXT(WS-I:1) TO WS-D
        COMPUTE WS-S = WS-S + WS-D * WS-W
        ADD 1 TO WS-W
        IF WS-W > 7
            MOVE 2 TO WS-W
        END-IF
    END-PERFORM
    COMPUTE RESULT = 11 - FUNCTION MOD(WS-S, 11)
    IF RESULT = 11
        MOVE 0 TO RESULT
    END-IF
    """,
    weighted_check,
    lambda r: (n := r.randint(3, 12), r.text(n, "0123456789", 12))[::-1],
    [("0", 1), ("1", 1), ("6", 1), ("1000000", 7), ("999999999999", 12)],
)

medium(
    "FRACTION-SUM", "fractions",
    """Add the fractions A/B and C/D. The numerators can be negative and the
    denominators are positive. Return the sum in lowest terms, with the
    numerator in RESULT(1) and a positive denominator in RESULT(2). A sum of
    zero is 0/1.""",
    "A:S9(3) B:n C:S9(3) D:n", "OCCURS 2 TIMES PIC S9(9)", "X,Y,T:9(9)",
    """
    COMPUTE RESULT(1) = L-A * L-D + L-C * L-B
    COMPUTE RESULT(2) = L-B * L-D
    COMPUTE WS-X = FUNCTION ABS(RESULT(1))
    MOVE RESULT(2) TO WS-Y
    PERFORM UNTIL WS-Y = 0
        COMPUTE WS-T = FUNCTION MOD(WS-X, WS-Y)
        MOVE WS-Y TO WS-X
        MOVE WS-T TO WS-Y
    END-PERFORM
    DIVIDE WS-X INTO RESULT(1)
    DIVIDE WS-X INTO RESULT(2)
    """,
    lambda a, b, c, d: [*(Fraction(a, b) + Fraction(c, d)).as_integer_ratio()],
    lambda r: (r.randint(-40, 40), r.randint(2, 30), r.randint(-40, 40), r.randint(2, 30)),
    [(1, 2, 1, 2), (1, 2, -1, 2), (1, 6, 1, 3), (-5, 4, 1, 4), (0, 9, 0, 7)],
)


medium(
    "BANK-CODE", "check digits",
    """The first COUNT characters of TEXT (1..12) are digits and uppercase
    letters. Replace each letter with two digits: A becomes 10, B becomes 11,
    and so on up to Z, which becomes 35. Read the resulting row of digits as
    one whole number and find its remainder after division by 97. Return 98
    minus this remainder.""",
    "TEXT:X(12) COUNT:n", NUMBER, "I,V:99 D:9 R:9(5)",
    """
    MOVE 0 TO WS-R
    PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
        IF L-TEXT(WS-I:1) >= "0" AND L-TEXT(WS-I:1) <= "9"
            MOVE L-TEXT(WS-I:1) TO WS-D
            COMPUTE WS-R = WS-R * 10 + WS-D
        ELSE
            COMPUTE WS-V = FUNCTION ORD(L-TEXT(WS-I:1))
                - FUNCTION ORD("A") + 10
            COMPUTE WS-R = WS-R * 100 + WS-V
        END-IF
        COMPUTE WS-R = FUNCTION MOD(WS-R, 97)
    END-PERFORM
    COMPUTE RESULT = 98 - WS-R
    """,
    lambda s, n: 98 - int("".join(str(int(c, 36)) for c in s[:n])) % 97,
    lambda r: (n := r.randint(4, 12), r.text(n, "0123456789" + UPPER, 12))[::-1],
    [("0", 1), ("97", 2), ("96", 2), ("A", 1), ("Z9Z9Z9Z9Z9Z9", 12), ("AE50M9I8L3XR", 12)],
)


def last_chair(n, k):
    people, at = list(range(1, n + 1)), 0
    while len(people) > 1:
        at = (at + k - 1) % len(people)
        people.pop(at)
    return people[0]


medium(
    "LAST-CHAIR", "elimination circle",
    """PEOPLE players sit in a circle and are numbered from 1. Counting
    starts at player 1 and goes up in number, wrapping around. Every
    STEP-th counted player leaves at once, and the count restarts from one at
    the next player still seated. Return the number of the last player left.
    Both inputs are positive.""",
    "PEOPLE:n STEP:n", NUMBER, "SIZE-NOW:99 POS:9(4)",
    """
    MOVE 0 TO WS-POS
    PERFORM VARYING WS-SIZE-NOW FROM 2 BY 1
        UNTIL WS-SIZE-NOW > L-PEOPLE
        COMPUTE WS-POS =
            FUNCTION MOD(WS-POS + L-STEP, WS-SIZE-NOW)
    END-PERFORM
    COMPUTE RESULT = WS-POS + 1
    """,
    last_chair,
    lambda r: (r.randint(4, 60), r.randint(2, 12)),
    [(1, 5), (6, 1), (2, 2), (7, 3), (41, 3)],
)


def rally_games(text, n):
    games, now = Counter(), Counter()
    for c in text[:n]:
        now[c] += 1
        if now[c] >= 5 and 2 * now[c] - now.total() >= 2:
            games[c] += 1
            now.clear()
    return 1000 * games["A"] + 100 * games["B"] + 10 * now["A"] + now["B"]


medium(
    "RALLY-GAMES", "game scoring",
    """The first COUNT characters of TEXT (0..24) are A or B and name the
    winner of each point. A player wins a game with at least 5 points and a
    lead of at least 2 points, and then both scores return to zero. Return
    1000 times the games won by A, plus 100 times the games won by B, plus 10
    times A's points in the unfinished game, plus B's points in it. Both
    scores in the unfinished game are below 10.""",
    "TEXT:t COUNT:n", NUMBER, "I,A,B:99",
    """
    MOVE 0 TO RESULT WS-A WS-B
    PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
        IF L-TEXT(WS-I:1) = "A"
            ADD 1 TO WS-A
        ELSE
            ADD 1 TO WS-B
        END-IF
        IF WS-A >= 5 AND WS-A >= WS-B + 2
            ADD 1000 TO RESULT
            MOVE 0 TO WS-A WS-B
        END-IF
        IF WS-B >= 5 AND WS-B >= WS-A + 2
            ADD 100 TO RESULT
            MOVE 0 TO WS-A WS-B
        END-IF
    END-PERFORM
    COMPUTE RESULT = RESULT + 10 * WS-A + WS-B
    """,
    rally_games,
    lambda r: (n := r.randint(8, 17), r.text(n, "AAB" if r.random() < 0.5 else "ABB"))[::-1],
    [("A", 0), ("AAAAA", 5), ("AAAABBBBAA", 10), ("AAAABBBBAB", 10), ("BBBBBBBBBB", 10)],
)


def clock_gap(first, second):
    a, b = (int(t[:2]) * 60 + int(t[3:]) for t in (first, second))
    return b - a if b > a else b - a + 1440


medium(
    "CLOCK-GAP", "time text",
    """FROM and UNTIL are times on a 24-hour clock, written as HH:MM. Return
    how many minutes pass from FROM until the clock next shows UNTIL. The gap
    can cross midnight. If both times are equal, a full day passes.""",
    "FROM:X(5) UNTIL:X(5)", NUMBER, "H,M:99 A,B:S9(4)",
    """
    MOVE L-FROM(1:2) TO WS-H
    MOVE L-FROM(4:2) TO WS-M
    COMPUTE WS-A = WS-H * 60 + WS-M
    MOVE L-UNTIL(1:2) TO WS-H
    MOVE L-UNTIL(4:2) TO WS-M
    COMPUTE WS-B = WS-H * 60 + WS-M
    COMPUTE RESULT = WS-B - WS-A
    IF RESULT <= 0
        ADD 1440 TO RESULT
    END-IF
    """,
    clock_gap,
    lambda r: tuple(f"{r.randint(0, 23):02d}:{r.randint(0, 59):02d}" for _ in range(2)),
    [("09:30", "09:30"), ("23:59", "00:00"), ("00:00", "23:59"), ("08:15", "17:05"), ("10:09", "10:10")],
)


def column_letters(number):
    out = ""
    while number:
        number, rest = divmod(number - 1, 26)
        out = UPPER[rest] + out
    return out


medium(
    "COLUMN-LETTERS", "positional codes",
    """Spreadsheet columns are named A, B and so on through Z, then AA, AB
    and so on through AZ, BA and so on through ZZ, then AAA. Return the name
    of column NUMBER, counted from 1. NUMBER is in 1..18278 and the name has
    at most three letters.""",
    "NUMBER:9(5)", "PIC X(3)", "N,R:9(5) NAME:X(3) ABC:X(26)",
    """
    MOVE "ABCDEFGHIJKLMNOPQRSTUVWXYZ" TO WS-ABC
    MOVE SPACES TO RESULT
    MOVE L-NUMBER TO WS-N
    PERFORM UNTIL WS-N = 0
        SUBTRACT 1 FROM WS-N
        DIVIDE WS-N BY 26 GIVING WS-N REMAINDER WS-R
        MOVE RESULT TO WS-NAME
        MOVE WS-ABC(WS-R + 1:1) TO RESULT(1:1)
        MOVE WS-NAME(1:2) TO RESULT(2:2)
    END-PERFORM
    """,
    column_letters,
    lambda r: (r.choice([r.randint(27, 702), r.randint(703, 18278)]),),
    [(1,), (26,), (27,), (52,), (702,), (703,), (18278,)],
)
