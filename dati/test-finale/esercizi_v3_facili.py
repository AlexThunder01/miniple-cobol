"""Final test V3, easy level: one formula or one condition."""

from decimal import ROUND_HALF_UP, Decimal
from fractions import Fraction
from functools import partial

from base_v3 import NUMBER, task

easy = partial(task, "easy")
CENT = Decimal("0.01")


def exact(value):
    return Decimal(str(value))


easy(
    "BREAK-MINUTES", "conditional",
    """A shift runs from START to FINISH, given in minutes after midnight
    (0..1439), with FINISH at least START. Return the paid minutes. A shift
    longer than 360 minutes loses 30 unpaid minutes. A shift longer than 540
    minutes loses 45 minutes instead.""",
    "START:9(4) FINISH:9(4)", NUMBER, "",
    """
    COMPUTE RESULT = L-FINISH - L-START
    EVALUATE TRUE
        WHEN RESULT > 540
            SUBTRACT 45 FROM RESULT
        WHEN RESULT > 360
            SUBTRACT 30 FROM RESULT
    END-EVALUATE
    """,
    lambda a, b: b - a - (45 if b - a > 540 else 30 if b - a > 360 else 0),
    lambda r: (
        s := r.randint(0, 700),
        s + r.choice([r.randint(1, 360), r.randint(361, 540), r.randint(541, 739)]),
    ),
    [(0, 360), (0, 361), (60, 600), (60, 601), (5, 5)],
)

easy(
    "PARKING-BLOCKS", "conditional",
    """The first 15 minutes of parking are free. After that, every started
    block of 20 minutes costs RATE. Return the cost of parking for MINUTES.
    MINUTES is in 0..999.""",
    "MINUTES:9(4) RATE:n", NUMBER, "BLOCKS:9(4)",
    """
    MOVE 0 TO RESULT
    IF L-MINUTES > 15
        COMPUTE WS-BLOCKS = (L-MINUTES + 4) / 20
        COMPUTE RESULT = WS-BLOCKS * L-RATE
    END-IF
    """,
    lambda m, rate: len(range(15, m, 20)) * rate,
    lambda r: (r.randint(16, 400), r.randint(1, 30)),
    [(15, 4), (16, 4), (35, 5), (36, 5), (999, 99)],
)

easy(
    "SNAKE-SEAT", "conditional",
    """Seats are numbered from 1 with WIDTH seats in each row. Rows
    are also numbered from 1. Odd rows are numbered from left to right and
    even rows from right to left. Return the
    column of seat SEAT, counted from 1 at the left.""",
    "SEAT:9(3) WIDTH:n", NUMBER, "N,ROW-NO,OFFSET:9(3)",
    """
    COMPUTE WS-N = L-SEAT - 1
    DIVIDE WS-N BY L-WIDTH GIVING WS-ROW-NO REMAINDER WS-OFFSET
    IF FUNCTION MOD(WS-ROW-NO, 2) = 0
        COMPUTE RESULT = WS-OFFSET + 1
    ELSE
        COMPUTE RESULT = L-WIDTH - WS-OFFSET
    END-IF
    """,
    lambda s, w: (([*range(1, w + 1), *range(w, 0, -1)]) * s)[s - 1],
    lambda r: (r.randint(1, 200), r.randint(3, 20)),
    [(6, 6), (7, 6), (12, 6), (13, 7), (5, 1)],
)

easy(
    "COMFORT-GAP", "conditional",
    """The comfort band runs from TARGET minus BAND through TARGET plus BAND.
    Return the smallest change in degrees that brings TEMP inside the band.
    Cooling is a negative change. Return zero if TEMP is already inside.""",
    "TEMP:S9(3) TARGET:S9(3) BAND:n", NUMBER, "",
    """
    EVALUATE TRUE
        WHEN L-TEMP < L-TARGET - L-BAND
            COMPUTE RESULT = L-TARGET - L-BAND - L-TEMP
        WHEN L-TEMP > L-TARGET + L-BAND
            COMPUTE RESULT = L-TARGET + L-BAND - L-TEMP
        WHEN OTHER
            MOVE 0 TO RESULT
    END-EVALUATE
    """,
    lambda t, g, b: min(range(g - b, g + b + 1), key=lambda x: abs(x - t)) - t,
    lambda r: (r.randint(-30, 50), r.randint(5, 28), r.randint(0, 5)),
    [(18, 20, 2), (17, 20, 2), (22, 20, 2), (24, 20, 2), (-5, -9, 0), (19, 20, 2)],
)

easy(
    "CUBES-IN-BOX", "straight-line",
    """A box measures LONG by WIDE by HIGH. Return how many whole cubes with
    side EDGE fit inside it when every cube is aligned with the box. All
    measures are positive integers.""",
    "LONG:9(3) WIDE:9(3) HIGH:9(3) EDGE:n", NUMBER, "A,B,C:9(3)",
    """
    DIVIDE L-LONG BY L-EDGE GIVING WS-A
    DIVIDE L-WIDE BY L-EDGE GIVING WS-B
    DIVIDE L-HIGH BY L-EDGE GIVING WS-C
    COMPUTE RESULT = WS-A * WS-B * WS-C
    """,
    lambda a, b, c, e: (a // e) * (b // e) * (c // e),
    lambda r: (*(r.randint(8, 90) for _ in range(3)), r.randint(2, 8)),
    [(5, 9, 9, 6), (6, 6, 6, 6), (11, 11, 11, 4), (999, 999, 999, 1)],
)

easy(
    "SPLIT-BILL", "conditional",
    """PEOPLE friends share a bill of TOTAL cents as evenly as possible. The
    cents left over after an equal split are paid one each by the first
    friends in order. Return the cents paid by friend number WHO, where WHO
    is in 1..PEOPLE.""",
    "TOTAL:9(6) PEOPLE:n WHO:n", NUMBER, "EXTRA:99",
    """
    DIVIDE L-TOTAL BY L-PEOPLE GIVING RESULT REMAINDER WS-EXTRA
    IF L-WHO <= WS-EXTRA
        ADD 1 TO RESULT
    END-IF
    """,
    lambda t, p, w: len(range(w - 1, t, p)),
    lambda r: (r.randint(10, 20000), p := r.randint(2, 12), r.randint(1, p)),
    [(0, 3, 1), (100, 3, 1), (101, 3, 2), (101, 3, 3), (7, 1, 1), (2, 9, 2)],
)

easy(
    "LIFT-SECONDS", "conditional",
    """A lift waits at floor HERE. It travels to floor PICKUP, then to floor
    DEST. Each floor travelled takes 3 seconds. The stop at PICKUP adds 8
    seconds and the stop at DEST adds 5. Return the total time in seconds. If
    PICKUP equals DEST, the call is cancelled and the answer is zero. Floors below ground are negative.""",
    "HERE:S9(3) PICKUP:S9(3) DEST:S9(3)", NUMBER, "",
    """
    MOVE 0 TO RESULT
    IF L-PICKUP NOT = L-DEST
        COMPUTE RESULT = 13
            + 3 * FUNCTION ABS(L-HERE - L-PICKUP)
            + 3 * FUNCTION ABS(L-PICKUP - L-DEST)
    END-IF
    """,
    lambda h, p, d: 0 if p == d else 8 + 5 + 3 * (abs(h - p) + abs(p - d)),
    lambda r: (r.randint(-3, 20), r.randint(-3, 20), r.randint(-3, 20)),
    [(4, 7, 7), (0, 0, 1), (-2, 5, -1), (9, 2, 0)],
)

easy(
    "LIBRARY-FINE", "conditional",
    """A book is returned DAYS days late. If MEMBER is 1 the first 3 late
    days are free. If MEMBER is 0 every late day counts. Each counted day
    costs 25 cents, but the fine never exceeds PRICE, the price of the book
    in cents. Return the fine.""",
    "DAYS:9(3) MEMBER:9 PRICE:9(4)", NUMBER, "COUNTED:S9(3)",
    """
    MOVE L-DAYS TO WS-COUNTED
    IF L-MEMBER = 1
        COMPUTE WS-COUNTED = FUNCTION MAX(0, L-DAYS - 3)
    END-IF
    COMPUTE RESULT = FUNCTION MIN(L-PRICE, WS-COUNTED * 25)
    """,
    lambda d, m, p: min(p, sum(25 for day in range(1, d + 1) if day > 3 * m)),
    lambda r: (r.randint(1, 80), r.randint(0, 1), r.randint(300, 2500)),
    [(3, 1, 900), (4, 1, 900), (3, 0, 900), (40, 0, 1000), (40, 1, 924)],
)

easy(
    "CLOCK-HANDS", "conditional",
    """An analogue clock shows HOUR (0..23) and MINUTE (0..59). The hour
    hand moves continuously between the hours. Return twice the smaller
    angle between the two hands, in degrees, so the answer is always a whole
    number.""",
    "HOUR:n MINUTE:n", NUMBER, "GAP:S9(4)",
    """
    COMPUTE WS-GAP = 60 * FUNCTION MOD(L-HOUR, 12)
        - 11 * L-MINUTE
    COMPUTE WS-GAP = FUNCTION ABS(WS-GAP)
    IF WS-GAP > 360
        COMPUTE WS-GAP = 720 - WS-GAP
    END-IF
    MOVE WS-GAP TO RESULT
    """,
    lambda h, m: int(
        2 * min((x := (Fraction(30 * h) + Fraction(m, 2) - 6 * m) % 360), 360 - x)
    ),
    lambda r: (r.randint(0, 23), r.randint(0, 59)),
    [(12, 0), (6, 0), (0, 59), (15, 0), (21, 1)],
)

easy(
    "PRICE-NINE", "straight-line",
    """A shop only uses prices that end in the digit 9. Return the smallest
    such price that is at least PRICE. PRICE is in 0..99999.""",
    "PRICE:9(5)", NUMBER, "TENS:9(5)",
    """
    DIVIDE L-PRICE BY 10 GIVING WS-TENS
    COMPUTE RESULT = WS-TENS * 10 + 9
    """,
    lambda p: next(x for x in range(p, p + 10) if x % 10 == 9),
    lambda r: (r.randint(1, 5000),),
    [(0,), (9,), (10,), (119,), (99999,)],
)

easy(
    "QUADRANT-CODE", "conditional",
    """Return the quadrant of the point X, Y. Quadrant 1 has both
    coordinates positive, and the numbering continues counterclockwise
    through 4. Return zero if the point lies on an axis.""",
    "X:S9(3) Y:S9(3)", NUMBER, "",
    """
    EVALUATE TRUE
        WHEN L-X = 0 OR L-Y = 0
            MOVE 0 TO RESULT
        WHEN L-X > 0 AND L-Y > 0
            MOVE 1 TO RESULT
        WHEN L-X < 0 AND L-Y > 0
            MOVE 2 TO RESULT
        WHEN L-X < 0
            MOVE 3 TO RESULT
        WHEN OTHER
            MOVE 4 TO RESULT
    END-EVALUATE
    """,
    lambda x, y: {(1, 1): 1, (-1, 1): 2, (-1, -1): 3, (1, -1): 4}.get(
        ((x > 0) - (x < 0), (y > 0) - (y < 0)), 0
    ),
    lambda r: (r.randint(-50, 50), r.randint(-50, 50)),
    [(0, 5), (-5, 0), (1, 1), (-1, 1), (-1, -1), (1, -1)],
)

easy(
    "PAGE-FILL", "conditional",
    """TOTAL records are printed on pages of SIZE records each. Return the
    number of records on page PAGE, counted from 1. Return zero if there is
    no such page. SIZE and PAGE are positive.""",
    "TOTAL:9(4) SIZE:n PAGE:n", NUMBER, "LEFT-OVER:S9(6)",
    """
    COMPUTE WS-LEFT-OVER = L-TOTAL - (L-PAGE - 1) * L-SIZE
    EVALUATE TRUE
        WHEN WS-LEFT-OVER <= 0
            MOVE 0 TO RESULT
        WHEN WS-LEFT-OVER > L-SIZE
            MOVE L-SIZE TO RESULT
        WHEN OTHER
            MOVE WS-LEFT-OVER TO RESULT
    END-EVALUATE
    """,
    lambda t, s, p: len(range(t)[(p - 1) * s : p * s]),
    lambda r: (
        t := r.randint(20, 300),
        s := r.randint(7, 40),
        max(1, t // s + r.randint(0, 1)),
    ),
    [(20, 10, 2), (20, 10, 3), (21, 10, 3), (0, 5, 1), (99, 25, 1)],
)

easy(
    "DIAL-TURN", "straight-line",
    """A dial has SIZE positions numbered from 0 through SIZE minus 1. It
    points at position AT. Turn it by CLICKS positions. Positive clicks go to
    higher numbers and negative clicks to lower ones, and the dial wraps
    around in both directions. Return its new position.""",
    "SIZE:n AT:n CLICKS:S9(4)", NUMBER, "",
    """
    COMPUTE RESULT = FUNCTION MOD(L-AT + L-CLICKS, L-SIZE)
    """,
    lambda s, a, c: (a + c) % s,
    lambda r: (s := r.randint(5, 60), r.randint(0, s - 1), r.randint(-300, 300)),
    [(10, 9, 1), (10, 0, -1), (12, 5, 24), (12, 5, -29), (1, 0, 7)],
)

easy(
    "COUPON-CHOICE", "conditional",
    """A customer can use one of two coupons on PRICE, in cents. The first
    takes CUT cents off, but the price never drops below zero. The second
    takes PERCENT percent off, with that discount rounded down to a whole
    cent. Return the lower final price.""",
    "PRICE:9(5) CUT:9(4) PERCENT:n", NUMBER, "FIRST-WAY,SECOND-WAY:S9(6)",
    """
    COMPUTE WS-FIRST-WAY = FUNCTION MAX(0, L-PRICE - L-CUT)
    COMPUTE WS-SECOND-WAY = L-PRICE * L-PERCENT / 100
    COMPUTE WS-SECOND-WAY = L-PRICE - WS-SECOND-WAY
    IF WS-FIRST-WAY < WS-SECOND-WAY
        MOVE WS-FIRST-WAY TO RESULT
    ELSE
        MOVE WS-SECOND-WAY TO RESULT
    END-IF
    """,
    lambda p, c, k: min(max(0, p - c), p - p * k // 100),
    lambda r: (p := r.randint(500, 9000), r.randint(0, p // 3), r.randint(0, 35)),
    [(300, 500, 10), (999, 0, 15), (999, 149, 15), (2000, 300, 15), (0, 0, 50)],
)

easy(
    "KEEL-MARGIN", "conditional",
    """A harbour is CHART decimetres deep on the chart. The tide adds the
    signed amount TIDE. A ship needs DRAFT decimetres of water. The clearance
    is the real depth minus DRAFT. Return the clearance minus MARGIN if the
    clearance is at least MARGIN. Otherwise return -1 if the clearance is
    zero or more, and -2 if it is negative.""",
    "CHART:9(3) TIDE:S9(2) DRAFT:9(3) MARGIN:n", NUMBER, "CLEAR:S9(4)",
    """
    COMPUTE WS-CLEAR = L-CHART + L-TIDE - L-DRAFT
    EVALUATE TRUE
        WHEN WS-CLEAR >= L-MARGIN
            COMPUTE RESULT = WS-CLEAR - L-MARGIN
        WHEN WS-CLEAR >= 0
            MOVE -1 TO RESULT
        WHEN OTHER
            MOVE -2 TO RESULT
    END-EVALUATE
    """,
    lambda c, t, d, m: (
        x - m if (x := c + t - d) >= m else -1 if x >= 0 else -2
    ),
    lambda r: (r.randint(60, 150), r.randint(-20, 20), r.randint(30, 90), r.randint(3, 20)),
    [(80, 5, 75, 10), (80, 4, 75, 10), (80, -5, 75, 10), (80, -6, 75, 10)],
)

easy(
    "PLATE-SWAP", "straight-line",
    """A licence plate has three letters, a hyphen and four digits, such as
    ABC-1234. Return the four digits, then a hyphen, then the three letters
    in reverse order.""",
    "PLATE:X(8)", "PIC X(8)", "",
    """
    MOVE L-PLATE(5:4) TO RESULT(1:4)
    MOVE "-" TO RESULT(5:1)
    MOVE L-PLATE(3:1) TO RESULT(6:1)
    MOVE L-PLATE(2:1) TO RESULT(7:1)
    MOVE L-PLATE(1:1) TO RESULT(8:1)
    """,
    lambda p: "-".join([p.split("-")[1], p.split("-")[0][::-1]]),
    lambda r: (
        "".join(r.choice("ABCDEFGHJKLMNPRSTUVWXYZ") for _ in range(3))
        + f"-{r.randint(0, 9999):04d}",
    ),
    [("AAB-0000",)],
)

easy(
    "SHORT-REFERENCE", "straight-line",
    """An account code has ten characters. Return a short reference made of
    the character #, the last four characters of the code, a slash and the
    first two characters of the code.""",
    "ACCOUNT:X(10)", "PIC X(8)", "",
    """
    MOVE "#" TO RESULT(1:1)
    MOVE L-ACCOUNT(7:4) TO RESULT(2:4)
    MOVE "/" TO RESULT(6:1)
    MOVE L-ACCOUNT(1:2) TO RESULT(7:2)
    """,
    lambda a: f"#{a[-4:]}/{a[:2]}",
    lambda r: ("".join(r.choice("ABCDEFGHKMNPRTUX0123456789") for _ in range(10)),),
)

easy(
    "EXAM-RESULT", "conditional",
    """Return the outcome of an exam from MARK and ATTENDANCE, both in
    0..100. A mark of at least 85 with attendance of at least 80 gives
    MERIT. Otherwise a mark of at least 60 with attendance of at least 70
    gives PASS. Otherwise a mark of at least 40 gives RETAKE. Every other
    student gets FAIL.""",
    "MARK:9(3) ATTENDANCE:9(3)", "PIC X(6)", "",
    """
    EVALUATE TRUE
        WHEN L-MARK >= 85 AND L-ATTENDANCE >= 80
            MOVE "MERIT" TO RESULT
        WHEN L-MARK >= 60 AND L-ATTENDANCE >= 70
            MOVE "PASS" TO RESULT
        WHEN L-MARK >= 40
            MOVE "RETAKE" TO RESULT
        WHEN OTHER
            MOVE "FAIL" TO RESULT
    END-EVALUATE
    """,
    lambda m, a: (
        "MERIT" if min(m - 85, a - 80) >= 0
        else "PASS" if min(m - 60, a - 70) >= 0
        else "RETAKE" if m >= 40 else "FAIL"
    ),
    lambda r: (r.randint(20, 100), r.randint(50, 100)),
    [(85, 80), (84, 80), (85, 79), (60, 70), (59, 70), (60, 69), (40, 100), (39, 100)],
)

easy(
    "TRIP-FUEL", "straight-line",
    """A car drives KM kilometres and uses LITRES litres of fuel for every
    100 kilometres. Fuel costs PRICE per litre. Return the cost of the trip.
    Round only the final cost, to the nearest cent, with half a cent rounded
    up.""",
    "KM:9(4) LITRES:9(2)V9 PRICE:9V999", "PIC S9(7)V99", "",
    """
    COMPUTE RESULT ROUNDED = L-KM * L-LITRES * L-PRICE / 100
    """,
    lambda k, u, p: str(
        (k * exact(u) * exact(p) / 100).quantize(CENT, ROUND_HALF_UP)
    ),
    lambda r: (r.randint(5, 900), r.randint(35, 120) / 10, r.randint(1200, 2300) / 1000),
    [(0, 5.5, 1.8), (100, 5.0, 1.001), (1, 5.0, 1.9), (9999, 99.9, 9.999)],
)

easy(
    "CURRENCY-DESK", "conditional",
    """Convert AMOUNT by multiplying it by RATE and round the product to the
    nearest cent, with half a cent rounded up. Then subtract a fee of 0.75.
    Return the money handed over, which is never below zero.""",
    "AMOUNT:9(5)V99 RATE:9V9999", "PIC S9(7)V99", "CASH:S9(7)V99",
    """
    COMPUTE WS-CASH ROUNDED = L-AMOUNT * L-RATE
    SUBTRACT 0.75 FROM WS-CASH
    IF WS-CASH < 0
        MOVE 0 TO WS-CASH
    END-IF
    MOVE WS-CASH TO RESULT
    """,
    lambda a, x: str(
        max(
            Decimal("0.00"),
            (exact(a) * exact(x)).quantize(CENT, ROUND_HALF_UP) - Decimal("0.75"),
        )
    ),
    lambda r: (r.randint(100, 90000) / 100, r.randint(5000, 18000) / 10000),
    [(0.5, 1.2), (0.75, 1.0), (1.0, 0.765), (10.0, 1.0005)],
)

easy(
    "NOTE-BREAKDOWN", "straight-line",
    """Pay AMOUNT with as few notes and coins as possible, using the values
    50, 20, 5 and 1. Return how many of each value are used, in that order,
    in the four entries of RESULT. AMOUNT is in 0..9999.""",
    "AMOUNT:9(4)", "OCCURS 4 TIMES PIC S9(9)", "REST:9(4)",
    """
    DIVIDE L-AMOUNT BY 50 GIVING RESULT(1) REMAINDER WS-REST
    DIVIDE WS-REST BY 20 GIVING RESULT(2) REMAINDER WS-REST
    DIVIDE WS-REST BY 5 GIVING RESULT(3) REMAINDER RESULT(4)
    """,
    lambda a: [a // 50, a % 50 // 20, a % 50 % 20 // 5, a % 5],
    lambda r: (r.randint(1, 900),),
    [(0,), (49,), (50,), (74,), (9999,)],
)

easy(
    "TURN-TO-BEARING", "conditional",
    """A boat has heading HEADING and must turn to bearing TARGET. Both are
    whole degrees in 0..359. Return the smallest turn in degrees. A clockwise
    turn, toward higher bearings, is positive and a counterclockwise turn is
    negative. Return 180 for a half turn.""",
    "HEADING:9(3) TARGET:9(3)", NUMBER, "",
    """
    COMPUTE RESULT = FUNCTION MOD(L-TARGET - L-HEADING, 360)
    IF RESULT > 180
        SUBTRACT 360 FROM RESULT
    END-IF
    """,
    lambda h, t: next(d for d in range(-179, 181) if (h + d - t) % 360 == 0),
    lambda r: (r.randint(0, 359), r.randint(0, 359)),
    [(10, 190), (190, 10), (10, 191), (350, 10), (5, 355), (7, 7)],
)

easy(
    "SALES-BONUS", "conditional",
    """A seller sold SOLD items against a goal of GOAL. Below the goal the
    bonus is zero. At the goal it is 100, plus 10 for every full group
    of 5 items above the goal. If STREAK is at least 3, the bonus is doubled. Return the
    bonus.""",
    "SOLD:9(3) GOAL:9(3) STREAK:n", NUMBER, "FIVES:9(3)",
    """
    MOVE 0 TO RESULT
    IF L-SOLD >= L-GOAL
        COMPUTE WS-FIVES = (L-SOLD - L-GOAL) / 5
        COMPUTE RESULT = 100 + 10 * WS-FIVES
        IF L-STREAK >= 3
            COMPUTE RESULT = RESULT * 2
        END-IF
    END-IF
    """,
    lambda s, g, k: (0 if s < g else 100 + (s - g) // 5 * 10) * (1 + (k > 2)),
    lambda r: (g := r.randint(20, 90)) and (g + r.randint(0, 90), g, r.randint(0, 6)),
    [(49, 50, 5), (50, 50, 2), (50, 50, 3), (54, 50, 0), (55, 50, 1)],
)

easy(
    "TANK-AFTER", "straight-line",
    """A tank holds at most CAP litres and starts with LEVEL. Every minute
    INFLOW litres enter and OUTFLOW litres leave at constant rates. The tank
    can overflow or run dry, and after that it stays full or empty. Return
    its level after MINUTES minutes.""",
    "CAP:9(4) LEVEL:9(4) INFLOW:n OUTFLOW:n MINUTES:9(3)", NUMBER, "",
    """
    COMPUTE RESULT = FUNCTION MAX(0, FUNCTION MIN(L-CAP,
        L-LEVEL + (L-INFLOW - L-OUTFLOW) * L-MINUTES))
    """,
    lambda c, v, i, o, m: sorted((0, c, v + (i - o) * m))[1],
    lambda r: (
        c := r.randint(200, 900),
        r.randint(50, c),
        r.randint(0, 15),
        r.randint(0, 15),
        r.randint(1, 40),
    ),
    [(100, 40, 9, 3, 10), (100, 40, 9, 3, 11), (100, 40, 1, 5, 11), (80, 33, 7, 7, 60)],
)

easy(
    "CLOCK-LABEL", "time text",
    """A clock shows MINUTES minutes after midnight (0..1439). Move it by
    SHIFT minutes, which can be negative, wrapping at midnight. Return the
    new time as HH:MM on a 24-hour clock with two digits in both parts.""",
    "MINUTES:9(4) SHIFT:S9(4)", "PIC X(5)", "T:9(4) H,M:99",
    """
    COMPUTE WS-T = FUNCTION MOD(L-MINUTES + L-SHIFT, 1440)
    DIVIDE WS-T BY 60 GIVING WS-H REMAINDER WS-M
    MOVE WS-H TO RESULT(1:2)
    MOVE ":" TO RESULT(3:1)
    MOVE WS-M TO RESULT(4:2)
    """,
    lambda m, s: "{:02d}:{:02d}".format(*divmod((m + s) % 1440, 60)),
    lambda r: (r.randint(0, 1439), r.randint(-2000, 2000)),
    [(1439, 1), (0, -1), (605, 0), (59, 1)],
)

easy(
    "TWELVE-HOUR", "time text",
    """Convert a time given as HOUR (0..23) and MINUTE (0..59) to a 12-hour
    clock. Return the hour without a leading zero, a colon, two digits for
    the minutes, one space and AM or PM. Midnight is 12:00 AM and noon is
    12:00 PM.""",
    "HOUR:n MINUTE:n", "PIC X(8)", "H:99 E:Z9 M:99 HALF:X(2)",
    """
    MOVE "AM" TO WS-HALF
    IF L-HOUR >= 12
        MOVE "PM" TO WS-HALF
    END-IF
    COMPUTE WS-H = FUNCTION MOD(L-HOUR, 12)
    IF WS-H = 0
        MOVE 12 TO WS-H
    END-IF
    MOVE WS-H TO WS-E
    MOVE L-MINUTE TO WS-M
    MOVE SPACES TO RESULT
    STRING FUNCTION TRIM(WS-E) ":" WS-M " " WS-HALF
        DELIMITED BY SIZE INTO RESULT
    """,
    lambda h, m: f"{(h + 11) % 12 + 1}:{m:02d} {'AP'[h // 12]}M",
    lambda r: (r.randint(0, 23), r.randint(0, 59)),
    [(0, 0), (12, 0), (11, 59), (13, 5), (23, 9)],
)

easy(
    "WHOLE-FROM-PARTS", "fractions",
    """Add the fractions A/B and C/D, whose denominators are positive. Return
    how many whole units the exact sum contains, ignoring the part of a unit
    that is left.""",
    "A:9(3) B:n C:9(3) D:n", NUMBER, "",
    """
    COMPUTE RESULT = (L-A * L-D + L-C * L-B) / (L-B * L-D)
    """,
    lambda a, b, c, d: (Fraction(a, b) + Fraction(c, d)).__floor__(),
    lambda r: (r.randint(1, 200), r.randint(2, 15), r.randint(1, 200), r.randint(2, 15)),
    [(1, 2, 1, 2), (1, 3, 2, 3), (1, 2, 1, 3), (5, 6, 7, 6), (999, 1, 999, 1)],
)

easy(
    "CODE-CHECK-DIGIT", "check digits",
    """NUMBER has four digits, including leading zeros. Multiply the digits
    from left to right by 3, 7, 1 and 3 and add the products. Return the
    digit in 0..9 that must be added to that sum to reach a multiple of
    10.""",
    "NUMBER:9(4)", NUMBER, "A,B,C,D:9 S:9(3)",
    """
    MOVE L-NUMBER(1:1) TO WS-A
    MOVE L-NUMBER(2:1) TO WS-B
    MOVE L-NUMBER(3:1) TO WS-C
    MOVE L-NUMBER(4:1) TO WS-D
    COMPUTE WS-S = 3 * WS-A + 7 * WS-B + WS-C + 3 * WS-D
    COMPUTE RESULT = 10 - FUNCTION MOD(WS-S, 10)
    IF RESULT = 10
        MOVE 0 TO RESULT
    END-IF
    """,
    lambda n: -sum(int(d) * w for d, w in zip(f"{n:04d}", (3, 7, 1, 3))) % 10,
    lambda r: (r.randint(0, 9999),),
    [(0,), (9999,), (70,), (1000,)],
)

easy(
    "PACKED-STOCK", "packed codes",
    """CODE has eight digits. From left to right they hold a two-digit
    warehouse number, a two-digit shelf number and a four-digit quantity.
    Return the quantity minus the shelf number if the warehouse number is
    odd, and the quantity plus the shelf number if it is even.""",
    "CODE:9(8)", NUMBER, "HOUSE,SHELF:99 QTY:9(4)",
    """
    MOVE L-CODE(1:2) TO WS-HOUSE
    MOVE L-CODE(3:2) TO WS-SHELF
    MOVE L-CODE(5:4) TO WS-QTY
    IF FUNCTION MOD(WS-HOUSE, 2) = 1
        COMPUTE RESULT = WS-QTY - WS-SHELF
    ELSE
        COMPUTE RESULT = WS-QTY + WS-SHELF
    END-IF
    """,
    lambda c: c % 10**4 + (c // 10**4 % 100) * (-1 if c // 10**6 % 2 else 1),
    lambda r: (r.randint(1000000, 99999999),),
    [(1990005,), (2990005,), (10000000,), (11019999,)],
)

easy(
    "ANGLE-PACK", "packed codes",
    """SECONDS is an angle in seconds of arc, in 0..999999. Split it into
    degrees, minutes and seconds, with 60 minutes in a degree and 60 seconds
    in a minute. Return one number whose last two digits are the seconds, the
    two digits before them the minutes, and the leading digits the
    degrees.""",
    "SECONDS:9(6)", NUMBER, "DEG,M,S:9(6)",
    """
    DIVIDE L-SECONDS BY 60 GIVING WS-M REMAINDER WS-S
    DIVIDE WS-M BY 60 GIVING WS-DEG REMAINDER WS-M
    COMPUTE RESULT = WS-DEG * 10000 + WS-M * 100 + WS-S
    """,
    lambda s: int(f"{s // 3600}{s // 60 % 60:02d}{s % 60:02d}"),
    lambda r: (r.randint(61, 999999),),
    [(0,), (59,), (60,), (3599,), (3600,), (999999,)],
)
