"""Final test V3, hard level: nested loops, queues, parsing and planning."""

from collections import Counter, deque
from functools import cache, partial
from heapq import heappop, heappush
from itertools import combinations, permutations, product
from textwrap import wrap

from base_v3 import NUMBER, TABLE, TEXT, task

hard = partial(task, "hard")
UPPER = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"


hard(
    "EVEN-SPLIT", "dynamic programming",
    """The first COUNT entries (1..12) are weights in 1..99. Put every weight
    into one of two boxes so that the total weights of the boxes are as close
    as possible. A box may stay empty. Return the smallest possible difference
    between the two totals.""",
    "DATA:A COUNT:n", NUMBER, "I:99 S,P,TOTAL,GAP:9(4) R*1189:9",
    """
    PERFORM VARYING WS-S FROM 1 BY 1 UNTIL WS-S > 1189
        MOVE 0 TO WS-R(WS-S)
    END-PERFORM
    MOVE 1 TO WS-R(1)
    MOVE 0 TO WS-TOTAL
    PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
        ADD L-DATA(WS-I) TO WS-TOTAL
        COMPUTE WS-S = WS-TOTAL + 1
        PERFORM UNTIL WS-S <= L-DATA(WS-I)
            COMPUTE WS-P = WS-S - L-DATA(WS-I)
            IF WS-R(WS-P) = 1
                MOVE 1 TO WS-R(WS-S)
            END-IF
            SUBTRACT 1 FROM WS-S
        END-PERFORM
    END-PERFORM
    MOVE WS-TOTAL TO RESULT
    PERFORM VARYING WS-S FROM 1 BY 1 UNTIL WS-S > WS-TOTAL
        IF WS-R(WS-S) = 1
            COMPUTE WS-GAP =
                FUNCTION ABS(WS-TOTAL - 2 * (WS-S - 1))
            IF WS-GAP < RESULT
                MOVE WS-GAP TO RESULT
            END-IF
        END-IF
    END-PERFORM
    """,
    lambda d, n: min(
        abs(sum(s * v for s, v in zip(signs, d[:n])))
        for signs in product((1, -1), repeat=n)
    ),
    lambda r: (n := r.randint(2, 7), r.table(n, 5, 99))[::-1],
    [([7], 1), ([5, 5], 2), ([8, 7, 6, 5, 4], 5), ([90, 10, 11, 12], 4), ([1] * 11, 11)],
)


def word_edits(first, second):
    @cache
    def cost(a, b):
        if not a or not b:
            return 2 * len(a + b)
        return min(
            cost(a[1:], b) + 2,
            cost(a, b[1:]) + 2,
            cost(a[1:], b[1:]) + 3 * (a[0] != b[0]),
        )
    return cost(first, second)


hard(
    "WORD-EDITS", "dynamic programming",
    """FIRST and SECOND each hold one word of 1 to 8 letters, followed by
    spaces. Turn the first word into the second one. Inserting a letter costs
    2, deleting a letter costs 2, and replacing a letter with another one
    costs 3. Return the lowest total cost.""",
    "FIRST:X(8) SECOND:X(8)", NUMBER, "I,J,N,M,UP,DIAG:99 V*9:99",
    """
    MOVE 0 TO WS-N WS-M
    INSPECT L-FIRST TALLYING WS-N
        FOR CHARACTERS BEFORE INITIAL SPACE
    INSPECT L-SECOND TALLYING WS-M
        FOR CHARACTERS BEFORE INITIAL SPACE
    PERFORM VARYING WS-J FROM 0 BY 1 UNTIL WS-J > WS-M
        COMPUTE WS-V(WS-J + 1) = 2 * WS-J
    END-PERFORM
    PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > WS-N
        MOVE WS-V(1) TO WS-DIAG
        COMPUTE WS-V(1) = 2 * WS-I
        PERFORM VARYING WS-J FROM 1 BY 1 UNTIL WS-J > WS-M
            MOVE WS-V(WS-J + 1) TO WS-UP
            IF L-FIRST(WS-I:1) NOT = L-SECOND(WS-J:1)
                ADD 3 TO WS-DIAG
            END-IF
            COMPUTE WS-V(WS-J + 1) = FUNCTION MIN(WS-DIAG,
                WS-UP + 2, WS-V(WS-J) + 2)
            MOVE WS-UP TO WS-DIAG
        END-PERFORM
    END-PERFORM
    MOVE WS-V(WS-M + 1) TO RESULT
    """,
    word_edits,
    lambda r: tuple(r.text(r.randint(3, 8), "abcde", 8)[:8] for _ in range(2)),
    [("same", "same"), ("a", "b"), ("cart", "car"), ("abcdefgh", "z"), ("abcd", "bcde"),
     ("adcbebac", "ecacac")],
)


def day_readings(text, n):
    def split(rest):
        if not rest:
            return 1
        return sum(
            split(rest[k:])
            for k in (1, 2)
            if len(rest) >= k and rest[0] != "0" and int(rest[:k]) <= 31
        )
    return split(text[:n])


hard(
    "DAY-READINGS", "dynamic programming",
    """The first COUNT characters of TEXT (1..12) are digits. They are a list
    of days of the month written without separators. Every day is a number
    from 1 through 31 without a leading zero. Return in how many ways the
    digits can be split into such days. Return zero if it is impossible.""",
    "TEXT:X(12) COUNT:n", NUMBER, "I,PAIR:99 D:9 A,B,C:9(4)",
    """
    MOVE 1 TO WS-A WS-B
    PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
        MOVE 0 TO WS-C
        MOVE L-TEXT(WS-I:1) TO WS-D
        IF WS-D > 0
            ADD WS-B TO WS-C
        END-IF
        IF WS-I > 1
            MOVE L-TEXT(WS-I - 1:2) TO WS-PAIR
            IF WS-PAIR >= 10 AND WS-PAIR <= 31
                ADD WS-A TO WS-C
            END-IF
        END-IF
        MOVE WS-B TO WS-A
        MOVE WS-C TO WS-B
    END-PERFORM
    MOVE WS-B TO RESULT
    """,
    day_readings,
    lambda r: (n := r.randint(5, 12), r.text(n, "1111222233045", 12))[::-1],
    [("0", 1), ("31", 2), ("32", 2), ("1001", 4), ("111111111111", 12), ("2730", 4),
     ("225310411125", 10)],
)


def rest_trades(prices, n, rest):
    @cache
    def best(day, bought):
        if day >= n:
            return 0 if bought is None else -(10**9)
        wait = best(day + 1, bought)
        if bought is None:
            return max(wait, best(day + 1, day))
        return max(wait, prices[day] - prices[bought] + best(day + rest + 1, None))
    return best(0, None)


hard(
    "REST-DAY-TRADES", "dynamic programming",
    """The first COUNT entries (1..12) are the prices of one item on
    consecutive days. You can own at most one item. You buy it on one day and
    sell it on a later day. After a sale on day D, the next purchase is
    allowed on day D + REST + 1 at the earliest. Return the largest total
    profit, or zero if no trade makes a profit. REST is zero or more.""",
    "DATA:A COUNT:n REST:n", NUMBER, "I,J:99 K:S9(3) B*12:S9(8) GAIN:S9(8)",
    """
    MOVE 0 TO WS-B(1)
    PERFORM VARYING WS-I FROM 2 BY 1 UNTIL WS-I > L-COUNT
        MOVE WS-B(WS-I - 1) TO WS-B(WS-I)
        PERFORM VARYING WS-J FROM 1 BY 1 UNTIL WS-J >= WS-I
            COMPUTE WS-GAIN = L-DATA(WS-I) - L-DATA(WS-J)
            COMPUTE WS-K = WS-J - L-REST - 1
            IF WS-K > 0
                ADD WS-B(WS-K) TO WS-GAIN
            END-IF
            IF WS-GAIN > WS-B(WS-I)
                MOVE WS-GAIN TO WS-B(WS-I)
            END-IF
        END-PERFORM
    END-PERFORM
    MOVE WS-B(L-COUNT) TO RESULT
    """,
    rest_trades,
    lambda r: (n := r.randint(5, 12), r.table(n, 1, 60))[::-1] + (r.randint(0, 3),),
    [([5], 1, 1), ([9, 4, 2], 3, 0), ([1, 5, 2, 8], 4, 0), ([1, 5, 2, 8], 4, 1),
     ([1, 5, 2, 8, 1, 9], 6, 2)],
)


def near(i):
    row, col = divmod(i, 4)
    return [
        a * 4 + b
        for a, b in ((row - 1, col), (row + 1, col), (row, col - 1), (row, col + 1))
        if 0 <= a < 3 and 0 <= b < 4
    ]


def largest_patch(cells):
    def grow(patch):
        more = patch | {j for i in patch for j in near(i) if cells[j] == cells[i]}
        return patch if more == patch else grow(more)
    size, value = max((len(grow({i})), cells[i]) for i in range(12))
    return 100 * size + value


hard(
    "LARGEST-PATCH", "grid traversal",
    """CELLS holds a grid with 3 rows and 4 columns, row by row. Its values
    are in 1..9. A patch is a group of cells with the same value in which
    every cell can be reached from every other one by steps between cells
    that share a side. Find the patch with the most cells and, on a tie, the
    one with the larger value. Return 100 times its number of cells plus its
    value.""",
    "CELLS:A", NUMBER, "I,P,Q,K:99 G*12:99 N*12:99 SCORE:9(5)",
    """
    PERFORM VARYING WS-P FROM 1 BY 1 UNTIL WS-P > 12
        MOVE WS-P TO WS-G(WS-P)
        MOVE 0 TO WS-N(WS-P)
    END-PERFORM
    PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 12
        PERFORM VARYING WS-P FROM 1 BY 1 UNTIL WS-P > 12
            PERFORM VARYING WS-K FROM 1 BY 3 UNTIL WS-K > 4
                COMPUTE WS-Q = WS-P + WS-K
                IF WS-K = 1 AND FUNCTION MOD(WS-P, 4) = 0
                    MOVE 13 TO WS-Q
                END-IF
                IF WS-Q <= 12
                    IF L-CELLS(WS-P) = L-CELLS(WS-Q)
                        IF WS-G(WS-P) < WS-G(WS-Q)
                            MOVE WS-G(WS-P) TO WS-G(WS-Q)
                        ELSE
                            MOVE WS-G(WS-Q) TO WS-G(WS-P)
                        END-IF
                    END-IF
                END-IF
            END-PERFORM
        END-PERFORM
    END-PERFORM
    MOVE 0 TO RESULT
    PERFORM VARYING WS-P FROM 1 BY 1 UNTIL WS-P > 12
        MOVE WS-G(WS-P) TO WS-Q
        ADD 1 TO WS-N(WS-Q)
        COMPUTE WS-SCORE = 100 * WS-N(WS-Q) + L-CELLS(WS-P)
        IF WS-SCORE > RESULT
            MOVE WS-SCORE TO RESULT
        END-IF
    END-PERFORM
    """,
    largest_patch,
    lambda r: ([r.randint(1, r.choice([2, 3, 4])) for _ in range(12)],),
    [([7] * 12,), ([1, 2, 3, 4, 5, 6, 7, 8, 9, 1, 2, 3],),
     ([1, 1, 1, 1, 2, 2, 2, 1, 1, 1, 1, 1],), ([3, 5, 5, 3, 3, 5, 1, 3, 3, 1, 1, 3],)],
)


def bounce_sum(cells, count):
    rows, columns = (0, 1, 2, 1), (0, 1, 2, 3, 2, 1)
    return sum(cells[4 * rows[i % 4] + columns[i % 6]] for i in range(count))


hard(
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

def rover(text, n):
    place, step = 5 + 5j, 1j
    for c in text[:n]:
        if c != "F":
            step *= 1j if c == "L" else -1j
        elif 0 <= (place + step).real <= 9 and 0 <= (place + step).imag <= 9:
            place += step
    facing = [1j, 1, -1j, -1].index(step) + 1
    return int(100 * place.real + 10 * place.imag + facing)


hard(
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


def shortest_job(arrive, length, n):
    order = sorted(range(n), key=lambda i: arrive[i])
    ready, clock, waited, at = [], 0, 0, 0
    while at < n or ready:
        if not ready:
            clock = max(clock, arrive[order[at]])
        while at < n and arrive[order[at]] <= clock:
            heappush(ready, (length[order[at]], order[at]))
            at += 1
        size, job = heappop(ready)
        waited += clock - arrive[job]
        clock += size
    return waited


hard(
    "SHORTEST-JOB", "greedy allocation",
    """Job I arrives at time ARRIVALS(I) and needs LENGTHS(I) minutes, for
    the first COUNT jobs (0..12). Jobs can be listed in any order of arrival.
    One machine starts at time zero and finishes each job it starts. When it
    is free, it takes the job with the smallest length among those that have
    arrived, and the one with the lower position on a tie. If none is
    waiting, it idles until the next arrival. Return the sum over all jobs of
    the start time minus the arrival time.""",
    "ARRIVALS:A LENGTHS:A COUNT:n", NUMBER, "I,J,B:99 CLOCK,NXT:9(7) DONE*12:9",
    """
    MOVE 0 TO RESULT WS-CLOCK
    PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 12
        MOVE 0 TO WS-DONE(WS-I)
    END-PERFORM
    PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
        MOVE 9999999 TO WS-NXT
        PERFORM VARYING WS-J FROM 1 BY 1 UNTIL WS-J > L-COUNT
            IF WS-DONE(WS-J) = 0 AND L-ARRIVALS(WS-J) < WS-NXT
                MOVE L-ARRIVALS(WS-J) TO WS-NXT
            END-IF
        END-PERFORM
        IF WS-NXT > WS-CLOCK
            MOVE WS-NXT TO WS-CLOCK
        END-IF
        MOVE 0 TO WS-B
        PERFORM VARYING WS-J FROM 1 BY 1 UNTIL WS-J > L-COUNT
            IF WS-DONE(WS-J) = 0
                AND L-ARRIVALS(WS-J) <= WS-CLOCK
                IF WS-B = 0
                    MOVE WS-J TO WS-B
                ELSE
                    IF L-LENGTHS(WS-J) < L-LENGTHS(WS-B)
                        MOVE WS-J TO WS-B
                    END-IF
                END-IF
            END-IF
        END-PERFORM
        MOVE 1 TO WS-DONE(WS-B)
        COMPUTE RESULT = RESULT + WS-CLOCK - L-ARRIVALS(WS-B)
        ADD L-LENGTHS(WS-B) TO WS-CLOCK
    END-PERFORM
    """,
    shortest_job,
    lambda r: (
        n := r.randint(3, 10),
        [r.randint(1, 15) for _ in range(n)],
        [r.randint(0, 30) for _ in range(n)],
    )[::-1],
    [([4], [3], 0), ([4], [3], 1), ([0, 1, 2], [9, 5, 2], 3), ([9, 0], [4, 12], 2),
     ([3, 3, 20], [5, 5, 1], 3)],
)


def time_slices(work, n, size, who):
    queue, clock = deque(enumerate(work[:n], 1)), 0
    while True:
        job, left = queue.popleft()
        clock += min(size, left)
        if left > size:
            queue.append((job, left - size))
        elif job == who:
            return clock


hard(
    "TIME-SLICES", "stack or queue",
    """The first COUNT entries (1..12) are the seconds of work that jobs 1,
    2 and so on need. All jobs wait in a queue in this order at time zero.
    The computer takes the job at the front and works on it for SLICE
    seconds, or less if the job finishes earlier. An unfinished job then goes
    to the back of the queue. Return the time at which job WHO finishes. All
    inputs are positive and WHO is in 1..COUNT.""",
    "DATA:A COUNT:n SLICE:n WHO:n", NUMBER, "I:99 CLOCK:9(8) LEFT-NOW*12:9(6)",
    """
    MOVE 0 TO RESULT WS-CLOCK
    PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
        MOVE L-DATA(WS-I) TO WS-LEFT-NOW(WS-I)
    END-PERFORM
    PERFORM UNTIL WS-LEFT-NOW(L-WHO) = 0
        PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
            IF WS-LEFT-NOW(WS-I) > L-SLICE
                ADD L-SLICE TO WS-CLOCK
                SUBTRACT L-SLICE FROM WS-LEFT-NOW(WS-I)
            ELSE
                ADD WS-LEFT-NOW(WS-I) TO WS-CLOCK
                MOVE 0 TO WS-LEFT-NOW(WS-I)
            END-IF
            IF WS-I = L-WHO AND WS-LEFT-NOW(WS-I) = 0
                MOVE WS-CLOCK TO RESULT
                EXIT PERFORM
            END-IF
        END-PERFORM
    END-PERFORM
    """,
    time_slices,
    lambda r: (n := r.randint(3, 11), r.table(n, 1, 30))[::-1]
    + (r.randint(2, 9), r.randint(1, 3)),
    [([7], 1, 3, 1), ([4, 4], 2, 4, 1), ([5, 2, 9], 3, 3, 1), ([5, 2, 9], 3, 3, 3)],
)


def warmer(data, n):
    return [
        next((later - v for later in data[i + 1 : n] if later > v), 0)
        for i, v in enumerate(data[:n])
    ]


hard(
    "WARMER-WAIT", "stack or queue",
    """The first COUNT entries (0..12) are the temperatures of consecutive
    days. For each day, find the next later day that is strictly warmer.
    Store in RESULT at the position of the day by how many degrees that later
    day is warmer. Store zero if no later day is warmer. Leave the unused
    entries of RESULT at zero.""",
    "DATA:A COUNT:n", TABLE, "I,K,TOP:99 ST*12:99",
    """
    PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 12
        MOVE 0 TO RESULT(WS-I)
    END-PERFORM
    MOVE 0 TO WS-TOP
    PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
        PERFORM UNTIL WS-TOP = 0
            MOVE WS-ST(WS-TOP) TO WS-K
            IF L-DATA(WS-I) <= L-DATA(WS-K)
                EXIT PERFORM
            END-IF
            COMPUTE RESULT(WS-K) = L-DATA(WS-I) - L-DATA(WS-K)
            SUBTRACT 1 FROM WS-TOP
        END-PERFORM
        ADD 1 TO WS-TOP
        MOVE WS-I TO WS-ST(WS-TOP)
    END-PERFORM
    """,
    warmer,
    lambda r: (n := r.randint(4, 12), r.table(n, -10, 35))[::-1],
    [([5, 9], 0), ([5, 9], 2), ([9, 5, 5, 7], 4), ([3, 1, 2, 4], 4)],
)


hard(
    "WIDEST-BANNER", "nested loops",
    """The first COUNT entries (0..12) are the heights of boards that stand
    side by side, each one metre wide. A rectangular banner is hung on two or
    more neighbouring boards. It cannot be higher than the lowest board
    behind it. Return the largest possible area of the banner, or zero if
    there are fewer than two boards.""",
    "DATA:A COUNT:n", NUMBER, "I,J:99 LOW,AREA:9(7)",
    """
    MOVE 0 TO RESULT
    PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
        MOVE L-DATA(WS-I) TO WS-LOW
        PERFORM VARYING WS-J FROM WS-I BY 1 UNTIL WS-J > L-COUNT
            IF L-DATA(WS-J) < WS-LOW
                MOVE L-DATA(WS-J) TO WS-LOW
            END-IF
            COMPUTE WS-AREA = WS-LOW * (WS-J - WS-I + 1)
            IF WS-J > WS-I AND WS-AREA > RESULT
                MOVE WS-AREA TO RESULT
            END-IF
        END-PERFORM
    END-PERFORM
    """,
    lambda d, n: max(
        (min(d[i:j]) * (j - i) for i in range(n) for j in range(i + 2, n + 1)),
        default=0,
    ),
    lambda r: (n := r.randint(3, 12), r.table(n, 1, 30))[::-1],
    [([9, 9], 1), ([9, 4], 2), ([30, 1, 1, 30], 4), ([2, 1, 5, 6, 2, 3], 6), ([3] * 12, 12)],
)


def short_lines(data, n, lanes):
    heap = [(0, lane) for lane in range(lanes)]
    for minutes in data[:n]:
        load, lane = heappop(heap)
        heappush(heap, (load + minutes, lane))
    loads = [load for load, _ in heap]
    return 1000 * max(loads) + min(loads)


hard(
    "SHORT-LINES", "greedy allocation",
    """A shop has LANES checkout lanes (1..5), all empty. The first COUNT
    entries (0..12) are the minutes that arriving customers need, in order.
    Each customer joins the lane with the smallest total of minutes so far,
    and the lowest-numbered one on a tie. Nobody leaves until all customers
    have joined. Return 1000 times the largest lane total plus the smallest
    lane total.""",
    "DATA:A COUNT:n LANES:n", NUMBER, "I,J,B:99 T*5:9(6) HI,LO:9(6)",
    """
    PERFORM VARYING WS-J FROM 1 BY 1 UNTIL WS-J > 5
        MOVE 0 TO WS-T(WS-J)
    END-PERFORM
    PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
        MOVE 1 TO WS-B
        PERFORM VARYING WS-J FROM 2 BY 1 UNTIL WS-J > L-LANES
            IF WS-T(WS-J) < WS-T(WS-B)
                MOVE WS-J TO WS-B
            END-IF
        END-PERFORM
        ADD L-DATA(WS-I) TO WS-T(WS-B)
    END-PERFORM
    MOVE WS-T(1) TO WS-HI WS-LO
    PERFORM VARYING WS-J FROM 2 BY 1 UNTIL WS-J > L-LANES
        COMPUTE WS-HI = FUNCTION MAX(WS-HI, WS-T(WS-J))
        COMPUTE WS-LO = FUNCTION MIN(WS-LO, WS-T(WS-J))
    END-PERFORM
    COMPUTE RESULT = 1000 * WS-HI + WS-LO
    """,
    short_lines,
    lambda r: (n := r.randint(4, 12), r.table(n, 1, 25))[::-1] + (r.randint(2, 5),),
    [([5], 0, 3), ([5, 6], 2, 1), ([5, 6], 2, 3), ([4, 4, 9, 1], 4, 2)],
)


hard(
    "BIGGEST-LABEL", "sorting and selection",
    """Write the first COUNT numbers (1..8), each in 1..999, directly after
    each other without leading zeros or separators. Choose their order so
    that the resulting number is as large as possible. Return its digits as
    text. For example, 3 and 30 give 330.""",
    "DATA:A COUNT:n", TEXT,
    "I,J,K,P:99 T*8:9(3) X,Y:9(6) SX,SY:9(4) SWAP:9(3) E:ZZ9",
    """
    PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
        MOVE L-DATA(WS-I) TO WS-T(WS-I)
    END-PERFORM
    PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I >= L-COUNT
        COMPUTE WS-K = WS-I + 1
        PERFORM VARYING WS-J FROM WS-K BY 1 UNTIL WS-J > L-COUNT
            MOVE 1000 TO WS-SX WS-SY
            IF WS-T(WS-I) < 100
                MOVE 100 TO WS-SX
            END-IF
            IF WS-T(WS-I) < 10
                MOVE 10 TO WS-SX
            END-IF
            IF WS-T(WS-J) < 100
                MOVE 100 TO WS-SY
            END-IF
            IF WS-T(WS-J) < 10
                MOVE 10 TO WS-SY
            END-IF
            COMPUTE WS-X = WS-T(WS-I) * WS-SY + WS-T(WS-J)
            COMPUTE WS-Y = WS-T(WS-J) * WS-SX + WS-T(WS-I)
            IF WS-Y > WS-X
                MOVE WS-T(WS-I) TO WS-SWAP
                MOVE WS-T(WS-J) TO WS-T(WS-I)
                MOVE WS-SWAP TO WS-T(WS-J)
            END-IF
        END-PERFORM
    END-PERFORM
    MOVE SPACES TO RESULT
    MOVE 1 TO WS-P
    PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
        MOVE WS-T(WS-I) TO WS-E
        STRING FUNCTION TRIM(WS-E) DELIMITED BY SIZE
            INTO RESULT WITH POINTER WS-P
        END-STRING
    END-PERFORM
    """,
    lambda d, n: str(max(int("".join(p)) for p in permutations(map(str, d[:n])))),
    lambda r: (
        n := r.randint(2, 6),
        [r.choice([r.randint(1, 9), r.randint(10, 99), r.randint(100, 999)]) for _ in range(n)],
    )[::-1],
    [([70], 1), ([3, 30], 2), ([12, 121], 2), ([9, 91, 919], 3), ([5, 5, 55], 3),
     ([100, 10], 2), ([818, 9, 100, 9], 4), ([1, 10, 571, 473, 59, 54], 6), ([636, 3, 446, 64, 6], 5)],
)


def team_blocks(data, n, groups):
    return min(
        max(sum(data[a:b]) for a, b in zip((0, *cuts), (*cuts, n)))
        for k in range(groups)
        for cuts in combinations(range(1, n), k)
    )


hard(
    "TEAM-BLOCKS", "binary search",
    """The first COUNT entries (1..12) are positive amounts of work in a
    fixed order. Cut the row into at most TEAMS blocks of neighbouring
    entries, one block for each team. TEAMS is in 1..COUNT. Return the
    smallest possible total of the block with the most work.""",
    "DATA:A COUNT:n TEAMS:n", NUMBER, "I,BLOCKS:99 LOW,HIGH,MID,S:9(7)",
    """
    MOVE 0 TO WS-LOW WS-HIGH
    PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
        ADD L-DATA(WS-I) TO WS-HIGH
        IF L-DATA(WS-I) > WS-LOW
            MOVE L-DATA(WS-I) TO WS-LOW
        END-IF
    END-PERFORM
    PERFORM UNTIL WS-LOW >= WS-HIGH
        COMPUTE WS-MID = (WS-LOW + WS-HIGH) / 2
        MOVE 1 TO WS-BLOCKS
        MOVE 0 TO WS-S
        PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
            IF WS-S + L-DATA(WS-I) > WS-MID
                ADD 1 TO WS-BLOCKS
                MOVE 0 TO WS-S
            END-IF
            ADD L-DATA(WS-I) TO WS-S
        END-PERFORM
        IF WS-BLOCKS <= L-TEAMS
            MOVE WS-MID TO WS-HIGH
        ELSE
            COMPUTE WS-LOW = WS-MID + 1
        END-IF
    END-PERFORM
    MOVE WS-LOW TO RESULT
    """,
    team_blocks,
    lambda r: (n := r.randint(4, 12), r.table(n, 1, 40))[::-1] + (r.randint(2, 4),),
    [([8], 1, 1), ([7, 2, 5, 10, 8], 5, 2), ([1, 2, 3], 3, 1), ([4, 4, 4], 3, 3),
     ([6, 19, 2, 7], 4, 4)],
)


def line_wrap(text, width):
    lines = wrap(text, width)
    return 100 * len(lines) + len(lines[-1])


hard(
    "LINE-WRAP", "greedy allocation",
    """TEXT holds one or more words of letters. Single spaces separate the
    words, the first word starts in the first position, and spaces fill the
    rest. Print the words in order on lines of at most WIDTH characters. Put
    a word on the current line if it fits after one separating space, and
    start a new line otherwise. No word is longer than WIDTH. Return 100
    times the number of lines plus the length of the last line.""",
    "TEXT:X(40) WIDTH:n", NUMBER, "I,LINES-NOW,USED,LEN:99 C:X",
    """
    MOVE 0 TO WS-LINES-NOW WS-USED WS-LEN
    PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 41
        MOVE SPACE TO WS-C
        IF WS-I <= 40
            MOVE L-TEXT(WS-I:1) TO WS-C
        END-IF
        IF WS-C NOT = SPACE
            ADD 1 TO WS-LEN
        ELSE
            IF WS-LEN > 0
                IF WS-LINES-NOW > 0
                    AND WS-USED + 1 + WS-LEN <= L-WIDTH
                    COMPUTE WS-USED = WS-USED + 1 + WS-LEN
                ELSE
                    ADD 1 TO WS-LINES-NOW
                    MOVE WS-LEN TO WS-USED
                END-IF
                MOVE 0 TO WS-LEN
            END-IF
        END-IF
    END-PERFORM
    COMPUTE RESULT = 100 * WS-LINES-NOW + WS-USED
    """,
    line_wrap,
    lambda r: (
        " ".join("".join(r.choice("abcdeo") for _ in range(r.randint(1, 7))) for _ in range(9))[
            : r.randint(20, 40)
        ].strip(),
        r.randint(7, 18),
    ),
    [("word", 4), ("ab cd", 5), ("ab cd", 4), ("a b c d e f", 3),
     ("abcde fghij klmno pqrst uvwxy zabcd efgh", 40)],
)


hard(
    "VARIETY-WINDOW", "window aggregation",
    """Find the shortest run of neighbouring values among the first COUNT
    values (0..12) that contains at least KINDS different values. Return its
    length, or zero if there is no such run. KINDS is positive.""",
    "DATA:A COUNT:n KINDS:n", NUMBER, "I,J,K,KINDS-NOW,LEN:99 FRESH:9",
    """
    MOVE 0 TO RESULT
    PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
        MOVE 0 TO WS-KINDS-NOW
        PERFORM VARYING WS-J FROM WS-I BY 1 UNTIL WS-J > L-COUNT
            MOVE 1 TO WS-FRESH
            PERFORM VARYING WS-K FROM WS-I BY 1
                UNTIL WS-K >= WS-J
                IF L-DATA(WS-K) = L-DATA(WS-J)
                    MOVE 0 TO WS-FRESH
                END-IF
            END-PERFORM
            ADD WS-FRESH TO WS-KINDS-NOW
            IF WS-KINDS-NOW >= L-KINDS
                COMPUTE WS-LEN = WS-J - WS-I + 1
                IF RESULT = 0 OR WS-LEN < RESULT
                    MOVE WS-LEN TO RESULT
                END-IF
                EXIT PERFORM
            END-IF
        END-PERFORM
    END-PERFORM
    """,
    lambda d, n, k: next(
        (
            size
            for size in range(1, n + 1)
            if any(len({*d[i : i + size]}) >= k for i in range(n - size + 1))
        ),
        0,
    ),
    lambda r: (n := r.randint(6, 12), sorted(r.table(n, 1, 6, n), key=lambda v: r.choice([v, 3])))[
        ::-1
    ] + (r.randint(2, 5),),
    [([4], 0, 1), ([4], 1, 1), ([4, 4, 4], 3, 2), ([1, 1, 2, 2, 3], 5, 3), ([1, 2, 1, 3, 4], 5, 4)],
)


def shared_chunk(first, second):
    return next(
        first[i : i + size]
        for size in range(len(first), 0, -1)
        for i in range(len(first) - size + 1)
        if first[i : i + size] in second
    )


hard(
    "SHARED-CHUNK", "dynamic programming",
    """FIRST and SECOND each hold a word of letters, followed by spaces. Find
    the longest piece of neighbouring letters that occurs in both words.
    Return that piece. If several pieces have this length, return the one
    that starts earliest in FIRST. The words share at least one letter.""",
    "FIRST:X(12) SECOND:X(12)", "PIC X(12)", "I,J,BEST,LAST-POS,P:99 V*13:99",
    """
    MOVE 0 TO WS-BEST WS-LAST-POS
    PERFORM VARYING WS-J FROM 1 BY 1 UNTIL WS-J > 13
        MOVE 0 TO WS-V(WS-J)
    END-PERFORM
    PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 12
        PERFORM VARYING WS-J FROM 12 BY -1 UNTIL WS-J = 0
            IF L-FIRST(WS-I:1) = L-SECOND(WS-J:1)
                AND L-FIRST(WS-I:1) NOT = SPACE
                COMPUTE WS-V(WS-J + 1) = WS-V(WS-J) + 1
            ELSE
                MOVE 0 TO WS-V(WS-J + 1)
            END-IF
            IF WS-V(WS-J + 1) > WS-BEST
                MOVE WS-V(WS-J + 1) TO WS-BEST
                MOVE WS-I TO WS-LAST-POS
            END-IF
        END-PERFORM
    END-PERFORM
    COMPUTE WS-P = WS-LAST-POS - WS-BEST + 1
    MOVE L-FIRST(WS-P:WS-BEST) TO RESULT
    """,
    shared_chunk,
    lambda r: tuple("".join(r.choice("abcd") for _ in range(r.randint(6, 12))) for _ in range(2)),
    [("abc", "xbz"), ("banana", "ananas"), ("abxcd", "cdyab"), ("cobol", "cobol"),
     ("aaaaaaaaaabc", "xbcx")],
)


hard(
    "TRIPLE-TARGET", "two pointers",
    """The first COUNT values (0..12) are in nondecreasing order. Return how
    many groups of three different positions have values whose sum is strictly
    less than TARGET. The order inside a group does not matter, and equal
    values at different positions are different entries.""",
    "DATA:A COUNT:n TARGET:i", NUMBER, "I,J,K:99",
    """
    MOVE 0 TO RESULT
    PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I + 2 > L-COUNT
        COMPUTE WS-J = WS-I + 1
        MOVE L-COUNT TO WS-K
        PERFORM UNTIL WS-J >= WS-K
            IF L-DATA(WS-I) + L-DATA(WS-J) + L-DATA(WS-K)
                < L-TARGET
                COMPUTE RESULT = RESULT + WS-K - WS-J
                ADD 1 TO WS-J
            ELSE
                SUBTRACT 1 FROM WS-K
            END-IF
        END-PERFORM
    END-PERFORM
    """,
    lambda d, n, t: sum(sum(c) < t for c in combinations(d[:n], 3)),
    lambda r: (n := r.randint(4, 12), sorted(r.randint(-20, 40) for _ in range(n)))[::-1]
    + (r.randint(0, 60),),
    [([1, 2], 2, 90), ([1, 2, 3], 3, 6), ([1, 2, 3], 3, 7), ([2] * 5, 5, 7), ([-4, -1, 0, 3], 4, 0)],
)


def postfix_value(text, n):
    def read(end):
        """Return the value that ends at this position and where it starts."""
        c = text[end]
        if c.isdigit():
            return int(c), end
        right, start = read(end - 1)
        left, start = read(start - 1)
        return {"+": left + right, "-": left - right, "*": left * right}[c], start
    return read(n - 1)[0]


def postfix(r):
    def tree(size):
        if size == 1:
            return r.choice("123456789")
        k = r.randint(1, size - 1)
        return tree(k) + tree(size - k) + r.choice("+-*")
    text = tree(r.randint(3, 8))
    return text + r.choice(["", "+", "7-"]) * r.tail, len(text)


hard(
    "POSTFIX-VALUE", "expression evaluation",
    """The first COUNT characters of TEXT (1..23) are a valid expression in
    which every operator follows its two operands. Each operand is a single
    digit or the value of an earlier part, and the operators are +, - and *.
    For example, 72-3* means (7 - 2) * 3. Return the value of the
    expression. All values fit in RESULT.""",
    "TEXT:t COUNT:n", NUMBER, "I,TOP:99 D:9 S*12:S9(9) C:X",
    """
    MOVE 0 TO WS-TOP
    PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
        MOVE L-TEXT(WS-I:1) TO WS-C
        IF WS-C >= "0" AND WS-C <= "9"
            ADD 1 TO WS-TOP
            MOVE WS-C TO WS-D
            MOVE WS-D TO WS-S(WS-TOP)
        ELSE
            SUBTRACT 1 FROM WS-TOP
            EVALUATE WS-C
                WHEN "+"
                    ADD WS-S(WS-TOP + 1) TO WS-S(WS-TOP)
                WHEN "-"
                    SUBTRACT WS-S(WS-TOP + 1) FROM WS-S(WS-TOP)
                WHEN "*"
                    COMPUTE WS-S(WS-TOP) =
                        WS-S(WS-TOP) * WS-S(WS-TOP + 1)
            END-EVALUATE
        END-IF
    END-PERFORM
    MOVE WS-S(1) TO RESULT
    """,
    postfix_value,
    postfix,
    [("8", 1), ("29-", 3), ("72-3*", 5), ("9123*-+", 7), ("56*4", 3), ("95-0*4+", 7)],
)


hard(
    "INFIX-VALUE", "expression evaluation",
    """The first COUNT characters of TEXT (1..17) are single digits with one
    of the operators +, - and * between each pair of neighbouring digits.
    Return the value of this expression. Multiply before you add or subtract,
    and otherwise work from left to right.""",
    "TEXT:t COUNT:n", NUMBER, "I:99 D:9 TERM:S9(10) OP:X",
    """
    MOVE 0 TO RESULT
    MOVE L-TEXT(1:1) TO WS-D
    MOVE WS-D TO WS-TERM
    PERFORM VARYING WS-I FROM 2 BY 2 UNTIL WS-I > L-COUNT
        MOVE L-TEXT(WS-I:1) TO WS-OP
        MOVE L-TEXT(WS-I + 1:1) TO WS-D
        IF WS-OP = "*"
            COMPUTE WS-TERM = WS-TERM * WS-D
        ELSE
            ADD WS-TERM TO RESULT
            IF WS-OP = "+"
                MOVE WS-D TO WS-TERM
            ELSE
                COMPUTE WS-TERM = 0 - WS-D
            END-IF
        END-IF
    END-PERFORM
    ADD WS-TERM TO RESULT
    """,
    lambda s, n: eval(s[:n], {"__builtins__": {}}),
    lambda r: (
        n := 2 * r.randint(2, 8) + 1,
        "".join(r.choice("0123456789") + r.choice("+-*") for _ in range(12))[
            : n + r.randint(0, 3) * r.tail
        ],
    )[::-1],
    [("6", 1), ("2-9", 3), ("2+3*4", 5), ("9-2*3-1", 7), ("4*5*2-7*8", 9), ("8-3+2", 5)],
)


def friend_groups(a, b, n, people):
    groups = [{p} for p in range(1, people + 1)]
    for pair in zip(a[:n], b[:n]):
        touched = [g for g in groups if g & {*pair}]
        groups = [g for g in groups if not g & {*pair}] + [set().union(*touched)]
    return 100 * len(groups) + max(map(len, groups))


def friends(r):
    n, people = r.randint(2, 9), r.randint(5, 12)
    a, b = zip(*(r.sample(range(1, people + 1), 2) for _ in range(n)))
    return [*a], [*b], n, people


hard(
    "FRIEND-GROUPS", "connected groups",
    """There are PEOPLE people (1..12), numbered from 1. For each I in
    1..COUNT, persons FIRSTS(I) and SECONDS(I) are friends. COUNT is in
    0..12. Two people belong to the same group if a chain of friendships
    connects them, and a person without friends is a group of one. Return 100
    times the number of groups plus the size of the largest group.""",
    "FIRSTS:A SECONDS:A COUNT:n PEOPLE:n", NUMBER,
    "I,J,A,B:99 G*12:99 N*12:99 BIG:99",
    """
    PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 12
        MOVE WS-I TO WS-G(WS-I)
        MOVE 0 TO WS-N(WS-I)
    END-PERFORM
    PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
        MOVE WS-G(L-FIRSTS(WS-I)) TO WS-A
        MOVE WS-G(L-SECONDS(WS-I)) TO WS-B
        PERFORM VARYING WS-J FROM 1 BY 1 UNTIL WS-J > L-PEOPLE
            IF WS-G(WS-J) = WS-B
                MOVE WS-A TO WS-G(WS-J)
            END-IF
        END-PERFORM
    END-PERFORM
    MOVE 0 TO RESULT WS-BIG
    PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-PEOPLE
        MOVE WS-G(WS-I) TO WS-A
        ADD 1 TO WS-N(WS-A)
        IF WS-N(WS-A) = 1
            ADD 100 TO RESULT
        END-IF
        IF WS-N(WS-A) > WS-BIG
            MOVE WS-N(WS-A) TO WS-BIG
        END-IF
    END-PERFORM
    ADD WS-BIG TO RESULT
    """,
    friend_groups,
    friends,
    [([1], [2], 0, 4), ([1], [2], 1, 2), ([1, 3, 2], [2, 4, 3], 3, 5), ([1, 2], [2, 1], 2, 3),
     ([6, 7, 11, 7, 4, 10], [9, 10, 4, 3, 1, 4], 6, 12)],
)


def cheapest_route(a, b, cost, n, goal):
    heap, done = [(0, 1)], set()
    while heap:
        spent, town = heappop(heap)
        if town == goal:
            return spent
        if town not in done:
            done.add(town)
            for i in range(n):
                if a[i] == town:
                    heappush(heap, (spent + cost[i], b[i]))
    return -1


def roads(r):
    n = r.randint(6, 12)
    pairs = [r.sample(range(1, 7), 2) for _ in range(n)]
    a, b = zip(*pairs)
    return [*a], [*b], [r.randint(1, 40) for _ in range(n)], n, r.randint(2, 6)


hard(
    "CHEAPEST-ROUTE", "shortest path",
    """Towns are numbered 1..12. For each I in 1..COUNT, a one-way road leads
    from town STARTS(I) to town ENDS(I) and costs TOLLS(I), which is
    positive. COUNT is in 0..12. Travel from town 1 to town GOAL along these
    roads. Return the lowest total cost, or -1 if GOAL cannot be reached.
    The cost is zero if GOAL is 1.""",
    "STARTS:A ENDS:A TOLLS:A COUNT:n GOAL:n", NUMBER,
    "I,R,A,B:99 D*12:9(8) NEW-COST:9(8)",
    """
    PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 12
        MOVE 99999999 TO WS-D(WS-I)
    END-PERFORM
    MOVE 0 TO WS-D(1)
    PERFORM VARYING WS-R FROM 1 BY 1 UNTIL WS-R > 11
        PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
            MOVE L-STARTS(WS-I) TO WS-A
            MOVE L-ENDS(WS-I) TO WS-B
            IF WS-D(WS-A) < 99999999
                COMPUTE WS-NEW-COST = WS-D(WS-A) + L-TOLLS(WS-I)
                IF WS-NEW-COST < WS-D(WS-B)
                    MOVE WS-NEW-COST TO WS-D(WS-B)
                END-IF
            END-IF
        END-PERFORM
    END-PERFORM
    IF WS-D(L-GOAL) = 99999999
        MOVE -1 TO RESULT
    ELSE
        MOVE WS-D(L-GOAL) TO RESULT
    END-IF
    """,
    cheapest_route,
    roads,
    [([1], [2], [5], 0, 2), ([1], [2], [5], 1, 1), ([1, 2, 1], [2, 3, 3], [4, 5, 10], 3, 3),
     ([2], [1], [5], 1, 2), ([3, 2, 1], [4, 3, 2], [1, 2, 3], 3, 4)],
)


def project_end(days, first, second, n):
    @cache
    def finish(i):
        return days[i - 1] + max(finish(j) if j else 0 for j in (first[i - 1], second[i - 1]))
    return max(finish(i) for i in range(1, n + 1))


def project(r):
    n = r.randint(4, 12)
    order = r.sample(range(1, n + 1), n)
    first, second = [0] * n, [0] * n
    for k, i in enumerate(order):
        first[i - 1] = r.choice([0, *order[:k][-3:]])
        second[i - 1] = r.choice([0, *order[:k][-3:]])
    return [r.randint(1, 20) for _ in range(n)], first, second, n


hard(
    "PROJECT-END", "dependency ordering",
    """A project has COUNT tasks (1..12), numbered from 1. Task I takes
    DAYS(I) days. It can start only when tasks NEEDS-A(I) and NEEDS-B(I) are
    both finished, and a zero there means no such task. A needed task can
    have a higher number, but tasks never wait for each other in a circle.
    Any number of tasks can run at the same time. Return the smallest number
    of days that finishes the project.""",
    "DAYS:A NEEDS-A:A NEEDS-B:A COUNT:n", NUMBER,
    "I,R,A,B:99 F*12:9(8) S:9(8)",
    """
    PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 12
        MOVE 0 TO WS-F(WS-I)
    END-PERFORM
    PERFORM VARYING WS-R FROM 1 BY 1 UNTIL WS-R > L-COUNT
        PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
            MOVE L-NEEDS-A(WS-I) TO WS-A
            MOVE L-NEEDS-B(WS-I) TO WS-B
            MOVE 0 TO WS-S
            IF WS-A > 0
                MOVE WS-F(WS-A) TO WS-S
            END-IF
            IF WS-B > 0
                COMPUTE WS-S = FUNCTION MAX(WS-S, WS-F(WS-B))
            END-IF
            COMPUTE WS-F(WS-I) = WS-S + L-DAYS(WS-I)
        END-PERFORM
    END-PERFORM
    MOVE 0 TO RESULT
    PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
        IF WS-F(WS-I) > RESULT
            MOVE WS-F(WS-I) TO RESULT
        END-IF
    END-PERFORM
    """,
    project_end,
    project,
    [([5], [0], [0], 1), ([5, 7], [0, 0], [0, 0], 2), ([5, 7, 2], [3, 1, 0], [0, 0, 0], 3),
     ([4, 9, 1], [0, 0, 1], [0, 0, 2], 3),
     ([7, 10, 5, 12, 17, 12], [5, 0, 4, 5, 0, 0], [3, 3, 5, 0, 0, 2], 6)],
)


def recent_pages(data, n, slots):
    misses = 0
    for i, page in enumerate(data[:n]):
        before = data[:i]
        last = i - 1 - before[::-1].index(page) if page in before else None
        misses += last is None or len({*data[last + 1 : i]}) >= slots
    return misses


hard(
    "RECENT-PAGES", "caching",
    """A memory with SLOTS places (1..6) starts empty. Read the first COUNT
    page numbers (0..12) in order. If a page is in the memory, it is a hit.
    Otherwise it is a miss and the page is stored. If the memory is full, the
    new page replaces the page whose latest use, as a hit or a miss, is
    longest ago. Return the number of misses.""",
    "DATA:A COUNT:n SLOTS:n", NUMBER, "I,J,FOUND,OLD:99 P*6:S9(6) U*6:99",
    """
    MOVE 0 TO RESULT
    PERFORM VARYING WS-J FROM 1 BY 1 UNTIL WS-J > 6
        MOVE 0 TO WS-U(WS-J)
    END-PERFORM
    PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
        MOVE 0 TO WS-FOUND
        MOVE 1 TO WS-OLD
        PERFORM VARYING WS-J FROM 1 BY 1 UNTIL WS-J > L-SLOTS
            IF WS-U(WS-J) > 0
                IF WS-P(WS-J) = L-DATA(WS-I)
                    MOVE WS-J TO WS-FOUND
                END-IF
            END-IF
            IF WS-U(WS-J) < WS-U(WS-OLD)
                MOVE WS-J TO WS-OLD
            END-IF
        END-PERFORM
        IF WS-FOUND = 0
            ADD 1 TO RESULT
            MOVE WS-OLD TO WS-FOUND
            MOVE L-DATA(WS-I) TO WS-P(WS-FOUND)
        END-IF
        MOVE WS-I TO WS-U(WS-FOUND)
    END-PERFORM
    """,
    recent_pages,
    lambda r: (n := r.randint(8, 12), r.table(n, 1, r.randint(3, 6)))[::-1]
    + (r.randint(2, 4),),
    [([5], 0, 2), ([5, 5, 5], 3, 1), ([1, 2, 1, 3, 1, 2], 6, 2), ([1, 2, 3, 1, 2, 3], 6, 2),
     ([0, 0, 7, 0], 4, 3)],
)


def tenpin(rolls):
    frames, at = [], 0
    for _ in range(5):
        size = 1 if rolls[at] == 10 else 2
        frames.append((at, size))
        at += size
    return sum(
        sum(rolls[at : at + (3 if sum(rolls[at : at + size]) == 10 else size)])
        for at, size in frames
    )


def bowling(r):
    rolls = []
    for frame in range(5):
        first = r.choice([10, r.randint(0, 9), r.randint(0, 9)])
        second = r.choice([10 - first, r.randint(0, 10 - first)])
        rolls += [first] if first == 10 else [first, second]
    if first == 10:
        a = r.randint(0, 10)
        rolls += [a, r.randint(0, 10 if a == 10 else 10 - a)]
    elif first + second == 10:
        rolls.append(r.randint(0, 10))
    return ([*rolls, *[0] * (12 - len(rolls))],)


hard(
    "TENPIN-TOTAL", "game scoring",
    """ROLLS holds the pins knocked down by each roll of a complete bowling
    game with 5 frames, in order, and then zeros. A frame is one roll that
    knocks down 10 pins (a strike), or else two rolls. A strike scores 10
    plus the pins of the next two rolls. Two rolls that knock down 10 pins
    together (a spare) score 10 plus the pins of the next roll. Any other
    frame scores its own pins. Extra rolls after a strike or spare in frame 5
    only count toward the score of that frame. Return the total score.""",
    "ROLLS:A", NUMBER, "I,P:99 PINS:99",
    """
    MOVE 0 TO RESULT
    MOVE 1 TO WS-P
    PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 5
        COMPUTE WS-PINS = L-ROLLS(WS-P) + L-ROLLS(WS-P + 1)
        IF L-ROLLS(WS-P) = 10
            COMPUTE RESULT = RESULT + WS-PINS + L-ROLLS(WS-P + 2)
            ADD 1 TO WS-P
        ELSE
            ADD WS-PINS TO RESULT
            IF WS-PINS = 10
                ADD L-ROLLS(WS-P + 2) TO RESULT
            END-IF
            ADD 2 TO WS-P
        END-IF
    END-PERFORM
    """,
    tenpin,
    bowling,
    [([0] * 12,), ([10] * 7 + [0] * 5,), ([5] * 11 + [0],), ([3, 4] * 5 + [0, 0],),
     ([0, 10, 4, 0, 10, 10, 1, 2, 0, 0, 0, 0],)],
)


hard(
    "LONG-ADD", "long arithmetic",
    """FIRST and SECOND each hold a whole number of 1 to 24 digits, written
    from the first position without leading zeros and followed by spaces.
    Return the exact sum as text, starting at the first position and without
    leading zeros.""",
    "FIRST:t SECOND:t", "PIC X(25)", "N,M,P,S:99 D:9 LINE-OUT:X(25)",
    """
    MOVE 0 TO WS-N WS-M WS-S
    INSPECT L-FIRST TALLYING WS-N
        FOR CHARACTERS BEFORE INITIAL SPACE
    INSPECT L-SECOND TALLYING WS-M
        FOR CHARACTERS BEFORE INITIAL SPACE
    MOVE SPACES TO WS-LINE-OUT
    MOVE 25 TO WS-P
    PERFORM UNTIL WS-N = 0 AND WS-M = 0 AND WS-S = 0
        IF WS-N > 0
            MOVE L-FIRST(WS-N:1) TO WS-D
            ADD WS-D TO WS-S
            SUBTRACT 1 FROM WS-N
        END-IF
        IF WS-M > 0
            MOVE L-SECOND(WS-M:1) TO WS-D
            ADD WS-D TO WS-S
            SUBTRACT 1 FROM WS-M
        END-IF
        DIVIDE WS-S BY 10 GIVING WS-S REMAINDER WS-D
        MOVE WS-D TO WS-LINE-OUT(WS-P:1)
        SUBTRACT 1 FROM WS-P
    END-PERFORM
    MOVE WS-LINE-OUT(WS-P + 1:) TO RESULT
    """,
    lambda a, b: str(int(a) + int(b)),
    lambda r: tuple(str(r.randint(1, 10 ** r.randint(8, 24) - 1)) for _ in range(2)),
    [("0", "0"), ("95", "5"), ("9" * 24, "1"), ("7", "123456789012345678901234"), ("9" * 24, "9" * 24)],
)


def peg_feedback(secret, guess):
    exact = sum(map(str.__eq__, secret, guess))
    return 10 * exact + (Counter(secret) & Counter(guess)).total() - exact


hard(
    "PEG-FEEDBACK", "code breaking",
    """SECRET and GUESS each hold six letters. First count the positions with
    equal letters. Then set these positions aside and match the letters that
    remain in GUESS with equal letters that remain in SECRET. Each letter can
    be used in only one match. Return 10 times the number of equal positions
    plus the number of the other matches.""",
    "SECRET:X(6) GUESS:X(6)", NUMBER, "I,J:99 A,B:X(6)",
    """
    MOVE 0 TO RESULT
    MOVE L-SECRET TO WS-A
    MOVE L-GUESS TO WS-B
    PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 6
        IF WS-A(WS-I:1) = WS-B(WS-I:1)
            ADD 10 TO RESULT
            MOVE "." TO WS-A(WS-I:1)
            MOVE "/" TO WS-B(WS-I:1)
        END-IF
    END-PERFORM
    PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 6
        PERFORM VARYING WS-J FROM 1 BY 1 UNTIL WS-J > 6
            IF WS-A(WS-J:1) = WS-B(WS-I:1)
                ADD 1 TO RESULT
                MOVE "." TO WS-A(WS-J:1)
                EXIT PERFORM
            END-IF
        END-PERFORM
    END-PERFORM
    """,
    peg_feedback,
    lambda r: tuple("".join(r.choice(r.choice(["ABC", "ABCDEF"])) for _ in range(6)) for _ in range(2)),
    [("ABCDEF", "GHIJKL"), ("ABCABC", "ABCABC"), ("AABBCC", "CCAABB"), ("AAAAAB", "BAAAAA"),
     ("ABCDEF", "AAAAAA")],
)


def next_order(data, n):
    orders = sorted({*permutations(data[:n])})
    return [*orders[(orders.index(tuple(data[:n])) + 1) % len(orders)]]


hard(
    "NEXT-ORDER", "permutations",
    """List all different orders of the first COUNT values (1..8) from
    smallest to largest. Compare two orders by the first position where they
    differ. Return the order that comes directly after the given one. After
    the last order comes the first. Values can repeat. Leave the unused
    entries of RESULT at zero.""",
    "DATA:A COUNT:n", TABLE, "I,J,P:99 SWAP:S9(9)",
    """
    PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 12
        MOVE 0 TO RESULT(WS-I)
        IF WS-I <= L-COUNT
            MOVE L-DATA(WS-I) TO RESULT(WS-I)
        END-IF
    END-PERFORM
    MOVE 0 TO WS-P
    PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I >= L-COUNT
        IF RESULT(WS-I) < RESULT(WS-I + 1)
            MOVE WS-I TO WS-P
        END-IF
    END-PERFORM
    IF WS-P > 0
        MOVE L-COUNT TO WS-J
        PERFORM UNTIL RESULT(WS-J) > RESULT(WS-P)
            SUBTRACT 1 FROM WS-J
        END-PERFORM
        MOVE RESULT(WS-P) TO WS-SWAP
        MOVE RESULT(WS-J) TO RESULT(WS-P)
        MOVE WS-SWAP TO RESULT(WS-J)
    END-IF
    COMPUTE WS-I = WS-P + 1
    MOVE L-COUNT TO WS-J
    PERFORM UNTIL WS-I >= WS-J
        MOVE RESULT(WS-I) TO WS-SWAP
        MOVE RESULT(WS-J) TO RESULT(WS-I)
        MOVE WS-SWAP TO RESULT(WS-J)
        ADD 1 TO WS-I
        SUBTRACT 1 FROM WS-J
    END-PERFORM
    """,
    next_order,
    lambda r: (n := r.randint(4, 6), r.table(n, 1, 5))[::-1],
    [([6], 1), ([3, 2, 1], 3), ([1, 3, 2], 3), ([2, 2, 5], 3), ([1, 5, 4, 3, 2], 5),
     ([3, 4, 5, 4, 1], 5), ([2, 8, 7, 6, 5, 4, 3, 1], 8)],
)


def life(cells, rounds):
    alive = {divmod(i, 4) for i, v in enumerate(cells) if v}
    for _ in range(rounds):
        counts = Counter(
            (a + da, b + db)
            for a, b in alive
            for da, db in product((-1, 0, 1), repeat=2)
            if (da, db) != (0, 0)
        )
        alive = {
            (a, b)
            for (a, b), k in counts.items()
            if 0 <= a < 3 and 0 <= b < 4 and (k == 3 or (k == 2 and (a, b) in alive))
        }
    return [int(divmod(i, 4) in alive) for i in range(12)]


hard(
    "LIFE-GRID", "cellular automata",
    """CELLS holds a grid with 3 rows and 4 columns of zeros and ones, row by
    row. The neighbours of a cell are the up to eight cells that touch it by
    a side or a corner. In each round all cells change at the same time. A
    cell becomes 1 if exactly three neighbours were 1, or if it was 1 and
    exactly two neighbours were 1. Otherwise it becomes 0. Return the grid
    after ROUNDS rounds (0..9).""",
    "CELLS:A ROUNDS:n", TABLE, "I,K,R,C,P,Q,S:99 B*30:9",
    """
    PERFORM VARYING WS-P FROM 1 BY 1 UNTIL WS-P > 12
        MOVE L-CELLS(WS-P) TO RESULT(WS-P)
    END-PERFORM
    PERFORM VARYING WS-K FROM 1 BY 1 UNTIL WS-K > L-ROUNDS
        PERFORM VARYING WS-Q FROM 1 BY 1 UNTIL WS-Q > 30
            MOVE 0 TO WS-B(WS-Q)
        END-PERFORM
        PERFORM VARYING WS-R FROM 1 BY 1 UNTIL WS-R > 3
            PERFORM VARYING WS-C FROM 1 BY 1 UNTIL WS-C > 4
                COMPUTE WS-P = (WS-R - 1) * 4 + WS-C
                COMPUTE WS-Q = WS-R * 6 + WS-C + 1
                MOVE RESULT(WS-P) TO WS-B(WS-Q)
            END-PERFORM
        END-PERFORM
        PERFORM VARYING WS-R FROM 1 BY 1 UNTIL WS-R > 3
            PERFORM VARYING WS-C FROM 1 BY 1 UNTIL WS-C > 4
                COMPUTE WS-P = (WS-R - 1) * 4 + WS-C
                COMPUTE WS-Q = WS-R * 6 + WS-C + 1
                COMPUTE WS-S = WS-B(WS-Q - 7) + WS-B(WS-Q - 6)
                    + WS-B(WS-Q - 5) + WS-B(WS-Q - 1)
                    + WS-B(WS-Q + 1) + WS-B(WS-Q + 5)
                    + WS-B(WS-Q + 6) + WS-B(WS-Q + 7)
                IF WS-S = 3 OR (WS-S = 2 AND WS-B(WS-Q) = 1)
                    MOVE 1 TO RESULT(WS-P)
                ELSE
                    MOVE 0 TO RESULT(WS-P)
                END-IF
            END-PERFORM
        END-PERFORM
    END-PERFORM
    """,
    life,
    lambda r: ([int(r.random() < 0.45) for _ in range(12)], r.randint(1, 3)),
    [([0, 1, 1, 0] * 3, 0), ([1] * 12, 1), ([0, 0, 0, 0, 1, 1, 1, 0, 0, 0, 0, 0], 1),
     ([0, 1, 1, 0, 0, 1, 1, 0, 0, 0, 0, 0], 9)],
)


hard(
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
