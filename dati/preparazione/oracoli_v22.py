"""Python functions and input generators for the cases added in development v2.2.

SPECS maps a family, or a single task when it differs from its family, to:

- the function that calculates the expected result from the inputs,
- the function that draws random inputs,
- hand-picked inputs, used first.

The inputs stay where the description gives one answer. For example, medians
have an odd count unless the prompt shows the rule for even counts, percentages
have at most two decimals, and interleaved strings have equal lengths.
"""

from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from math import factorial, gcd, isqrt, lcm, pi, prod
import re
from statistics import pvariance

WORDS = (
    "apple river stone cloud green table paper light chair music garden window "
    "bridge silver market planet summer winter butter little hammer rabbit coffee "
    "kitchen balloon village station morning picture teacher harbor forest cotton "
    "pepper mirror basket copper ladder ticket yellow orange rocket tunnel valley "
    "desk lamp bird milk road snow wind gold king moon tree fish hill salt"
).split()
VOWELS = "aeiou"
SPECS = {}
# Families with two possible answers: at best, half of the cases share one.
YES_NO = {
    "F-ARRAY-CONTAINS", "F-IS-ALPHA", "F-LST-ANYGTK",
    "F-MIR-EXACTLY-ONE-ZERO", "F-PARITY-BIT", "F-PRIME-FLAG",
}


def spec(names, oracle, draw, edges=()):
    for name in names.split():
        SPECS[name] = (oracle, draw, edges)


# Drawing helpers. Each one takes the random generator first.


def word(r):
    return r.choice(WORDS)


def phrase(r, low=2, high=4):
    return " ".join(r.sample(WORDS, r.randint(low, high)))


def mixed(r, letters="abcxyzABCXYZ", digits=3):
    """Letters with some digits among them."""
    text = [r.choice(letters) for _ in range(r.randint(3, 8))]
    for _ in range(r.randint(0, digits)):
        text.insert(r.randint(0, len(text)), r.choice("0123456789"))
    return "".join(text)


def array(r, low=-50, high=50, least=1, most=9, junk=True):
    """Values and their count. Half of the arrays hold more values than counted."""
    n = r.randint(least, most)
    more = r.randint(1, 3) if junk and r.random() < 0.5 else 0
    return [r.randint(low, high) for _ in range(n + more)], n


def step(r, low, high, unit):
    """A number between low and high in steps of unit, exact in the JSON file."""
    n = r.randint(round(low / unit), round(high / unit))
    return float(Decimal(str(unit)) * n)


def rounded(value):
    return float(Decimal(value).quantize(Decimal("0.01"), ROUND_HALF_UP))


def exact(value):
    return Decimal(str(value))


def described(row, pattern):
    return [int(n) for n in re.search(pattern, row["messages"][0]["content"]).groups()]


# Text


def squeeze(text):
    return "".join(c for i, c in enumerate(text) if i == 0 or c != text[i - 1])


def rotate(text, k):
    k %= len(text)
    return text[len(text) - k :] + text[: len(text) - k]


def without_vowels(text):
    return "".join(c for c in text if c not in VOWELS)


def drop_last(text, c):
    i = text.rfind(c)
    return text if i < 0 else text[:i] + text[i + 1 :]


def char_query(r):
    text = word(r)
    return text, r.choice(text) if r.random() < 0.8 else r.choice("qzxj")


def slice_query(r, base):
    text = word(r)
    start = r.randint(0, len(text) - 2)
    end = r.randint(start + 1, len(text))
    return (text, start, end) if base == 0 else (text, start + 1, end - start)


def digits_in(text):
    return [int(c) for c in text if c in "0123456789"]


def doubled(r):
    return "".join(c * r.choice((1, 1, 2, 3)) for c in word(r))


spec("F-ACRONYM", lambda t: "".join(w[0] for w in t.split()).upper(), lambda r: [phrase(r, 1, 5)])
spec("F-APPEND", lambda a, b: a + b, lambda r: [word(r), word(r)])
spec("F-PLURALIZE", lambda a, b: a + b,
     lambda r: [word(r), r.choice(("s", "es", "ed", "ing", "er", "ness", "ful", "less"))])
for fields in (2, 3, 4):
    spec(f"CSV-LAST-{fields}-0", lambda t: t.split(",")[-1],
         lambda r, k=fields: [",".join(r.sample(WORDS, k))])
spec("F-FIRST-DIGIT-VAL-1", lambda t: (digits_in(t) or [-1])[0], lambda r: [mixed(r)],
     [["0abc"], ["x9y1"], ["abcdefghijklmnopqrstuvwxyz1234"]])
spec("F-LAST-DIGIT-VAL-1", lambda t: (digits_in(t) or [-1])[-1], lambda r: [mixed(r)],
     [["7xyz"], ["a1b0"], ["ab9"], ["abcdefghijklmnopqrstuvwxyz1234"]])
spec("F-FIRST-VOWEL-POS", lambda t: next((i for i, c in enumerate(t, 1) if c in VOWELS), 0),
     lambda r: ["".join(r.choice("bcdfghlmnprst") for _ in range(r.randint(0, 7))) + word(r)],
     [["sky"], ["umbrella"]])
spec("F-ID-IDX-CH-ALT1", lambda t, c: t.find(c) + 1, char_query, [["window", "w"]])
spec("F-LOCATE-CHAR", lambda t, n, c: t[:n].find(c) + 1,
     lambda r: (lambda t, c: [t, r.randint(1, len(t)), c])(*char_query(r)),
     [["window", 6, "w"], ["planet", 6, "t"]])
spec("F-ID-KP-VOW-ALT1", lambda t: "".join(c for c in t if c in VOWELS),
     lambda r: [word(r) + word(r)], [["education"]])
spec("F-REM-VOWEL", without_vowels, lambda r: [word(r) + r.choice(("", word(r)))], [["education"]])
spec("F-WORD-NO-VOW-0", without_vowels, lambda r: [phrase(r, 1, 5)])
spec("F-ID-RM-DUPL-ALT1", squeeze, lambda r: [doubled(r)], [["aaaa"], ["mississippi"]])
spec("F-ID-ROT-R-ALT1", rotate, lambda r: [word(r), r.randint(1, 12)], [["planet", 5], ["river", 7]])
spec("F-ID-RTRIM-ALT1", lambda t: t.rstrip(" "), lambda r: [phrase(r, 1, 3) + " " * r.randint(0, 5)])
spec("F-ID-SUB-STR-ALT1", lambda t, s, n: t[s - 1 : s - 1 + n], lambda r: slice_query(r, 1))
spec("F-SLICE", lambda t, s, e: t[s:e], lambda r: slice_query(r, 0))
spec("F-INT-LEAF", lambda a, b: "".join(x + y for x, y in zip(a, b, strict=True)),
     lambda r: (lambda a: [a, "".join(r.choice("0123456789xyz") for _ in a)])(word(r)), [["q", "7"]])
spec("F-INVERT-CASE", str.swapcase,
     lambda r: ["".join(r.choice((c, c.upper(), c, c.upper(), "4")) for c in word(r))],
     [["zAaZ"], ["HELLO"], ["world"]])
spec("F-IS-ALPHA", lambda t: "true" if t.isalpha() else "false",
     lambda r: [word(r)] if r.random() < 0.5 else [word(r)[: r.randint(1, 4)] + r.choice("0579-_") + word(r)],
     [["9lives"], ["Zebra"], ["level5"], ["x"]])
spec("F-MIR-DIGIT-COUNT", lambda t: len(digits_in(t)), lambda r: [mixed(r, digits=9)],
     [["2026"], ["no digits here"], ["a1 b22 c333"]])
spec("F-REMOVE-SUFFIX-CH", drop_last, char_query, [["banana", "n"], ["level", "l"], ["stone", "s"]])
spec("F-TRIM-LENGTH", lambda t: len(t.rstrip(" ")), lambda r: [phrase(r, 1, 6)], [["x"]])

# Arrays


def window_sums(data, k):
    return [sum(data[i : i + k]) for i in range(len(data) - k + 1)]


def longest(data, n, limit):
    data = data[:n]
    spans = [(i, j) for i in range(n) for j in range(i + 1, n + 1)]
    return max((j - i for i, j in spans if sum(data[i:j]) <= limit), default=0)


def shortest(data, n, least):
    data = data[:n]
    spans = [(i, j) for i in range(n) for j in range(i + 1, n + 1)]
    return min(j - i for i, j in spans if sum(data[i:j]) >= least)


def lower_median(data, n):
    return sorted(data[:n])[(n - 1) // 2]


def merged(keys1, values1, n1, keys2, values2, n2):
    second = dict(zip(keys2[:n2], values2[:n2], strict=True))
    return [max(v, second.get(k, v)) for k, v in zip(keys1[:n1], values1[:n1], strict=True)]


def array_and(r, extra, **options):
    data, n = array(r, **options)
    return [data, n, *extra(data, n)]


def sorted_array(r, size, most):
    n = r.randrange(1, most + 1, 2)
    return sorted(r.sample(range(1, size), n)), n


def two_sorted(r):
    a, n = sorted_array(r, 90, 7)
    b = sorted(r.sample(range(1, 90), r.choice((2, 4, 6))))
    return [a, n, b, len(b)] if r.random() < 0.5 else [b, len(b), a, n]


def flags(r):
    """Arrays with many zeros."""
    data, n = array(r, 0, 9, 2, 8)
    return [[v if r.random() < 0.6 else 0 for v in data], n]


def grid(r):
    rows, columns = r.choice(((2, 3), (3, 2), (2, 5), (4, 3), (5, 2), (3, 4), (1, 4), (4, 1), (5, 6)))
    return [[r.randint(-60, 60) for _ in range(rows * columns)], rows * columns, rows, columns]


def two_tables(r, row):
    """Tables with the sizes in the description and at least two shared keys.

    Table 2 holds the larger value for one shared key and the smaller one for
    another, so copying the values of table 1 fails.
    """
    n1, n2 = described(row, r"Table1: (\d+) records, Table2:\s+\*?\s*(\d+)\s")
    keys1 = r.sample(range(1000, 1060), n1)
    shared = r.sample(keys1, r.randint(2, min(n1, n2)))
    others = r.sample(range(1100, 1160), n2 - len(shared))
    keys2 = shared + others
    r.shuffle(keys2)
    values1 = [r.randint(5, 95) for _ in keys1]
    first = dict(zip(keys1, values1, strict=True))
    values2 = {k: r.randint(1, 120) for k in keys2}
    values2[shared[0]] = first[shared[0]] + r.randint(1, 60)
    values2[shared[1]] = first[shared[1]] - r.randint(1, 4)
    return [keys1, values1, n1, keys2, [values2[k] for k in keys2], n2]


def median_input(r, row):
    n = described(row, r"Median of (\d+) values")[0]
    return [[r.randint(-30, 30) for _ in range(n)], n]


spec("F-ARRAY-CONTAINS", lambda d, n, t: int(t in d[:n]),
     lambda r: array_and(r, lambda d, n: [r.choice(d) if r.random() < 0.6 else r.randint(-50, 50)]),
     [[[6, -2, 8], 3, 6], [[5, 1, 7, 3], 3, 3], [[-4], 1, -4], [[2, 9, 4], 3, -9]])
spec("F-ARRAY-MIN", lambda d, n: min(d[:n]), array, [[[-3, -8, -1], 3], [[12], 1], [[5, 5, 9, 2], 3]])
spec("F-ARRAY-PRODUCT", lambda d, n: prod(d[:n]), lambda r: array(r, -9, 9, 1, 6),
     [[[7], 1], [[3, 0, 5], 3], [[-2, 3, -4], 3]])
spec("F-ARRAY-RANGE", lambda d, n: max(d[:n]) - min(d[:n]), array, [[[-3, -8, -1], 3], [[12], 1]])
spec("LST-RANGE", lambda d, n: [max(d[:n]) - min(d[:n])], array, [[[-3, -8, -1], 3], [[12], 1]])
spec("F-ARRAY-SUM", lambda d, n: sum(d[:n]), array, [[[-7], 1], [[5, -5, 3], 3]])
spec("ARRAY-SUM-FLOAT", lambda d, n: float(sum(map(exact, d[:n]))),
     lambda r: (lambda d, n: [[step(r, -20, 20, 0.25) for _ in d], n])(*array(r)), [[[-7.5], 1]])
spec("F-CLAMP", lambda d, n, lo, hi: [min(max(v, lo), hi) for v in d[:n]],
     lambda r: array_and(r, lambda d, n: sorted(r.sample(range(-30, 31), 2))))
spec("CLAMP", lambda v, lo, hi: min(max(v, lo), hi),
     lambda r: [r.randint(-60, 60), *sorted(r.sample(range(-40, 41), 2))],
     [[-5, -5, 5], [7, -3, 7], [0, -4, 9], [-20, -9, -2]])
spec("F-COUNT-EQUAL", lambda d, n: d[:n].count(d[0]), lambda r: array(r, 1, 3, 1, 10),
     [[[5], 1], [[-6, -6, -6, -6], 4]])
spec("F-COUNT-ZERO", lambda d, n: d[:n].count(0), flags, [[[0, 0, 0, 0], 4], [[3, -1, 8], 3]])
spec("F-FILTER-NONZERO", lambda d, n: [v for v in d[:n] if v], flags, [[[-3, 0, 7, -1], 4]])
spec("F-HA-MERGE-MED-1", lambda a, n, b, m: lower_median(a[:n] + b[:m], n + m), two_sorted,
     [[[10, 20, 30, 40, 50], 5, [1, 2], 2], [[1, 2], 2, [10, 20, 30, 40, 50], 5]])
spec("F-HA-SLIDE-01", longest,
     lambda r: array_and(r, lambda d, n: [r.randint(4, 25)], low=0, high=9, least=3, most=12),
     [[[9, 8, 7], 3, 5], [[2, 2, 2, 2], 4, 8]])
for limit in (1, 2, 3, 4):
    spec(f"HA-SLIDE-VAR-{limit}", longest,
         lambda r, k=limit: array_and(r, lambda d, n: [k], low=0, high=2, least=3, most=12))
spec("F-HA-SLIDE-03", lambda d, n, k: 100 * max(window_sums(d[:n], k)) // k,
     lambda r: array_and(r, lambda d, n: [r.randint(1, n)], low=0, high=99, least=2, most=12),
     [[[5, 9, 4], 3, 1], [[10, 20, 31], 3, 3]])
spec("F-HA-SLIDE-MIN-1", shortest,
     lambda r: array_and(r, lambda d, n: [r.randint(1, sum(d[:n]))], low=1, high=9, least=4, most=12),
     [[[1, 1, 1, 1, 1], 5, 5], [[4, 2, 9], 3, 12]])
spec("F-ID-RUNNING-MIN-ALT1", lambda d, n: [min(d[: i + 1]) for i in range(n)],
     lambda r: array(r, least=2), [[[4], 1], [[-1, -5, -5, 2], 4]])
spec("F-LESS-OR-EQUAL-K", lambda d, n, k: [v for v in d[:n] if v <= k],
     lambda r: array_and(r, lambda d, n: [r.choice(d[:n])], least=2), [[[-3, 4, -8], 3, -3]])
spec("F-LST-ANYGTK", lambda d, n, k: [int(any(v > k for v in d[:n]))],
     lambda r: array_and(r, lambda d, n: [r.choice((max(d[:n]), max(d[:n]) - 1, max(d[:n]) - 9))]),
     [[[5, 2, 5], 3, 5], [[-9, -4], 2, -5], [[1, 8, 3], 3, 9], [[7], 1, 6]])
spec("F-LST-WIND4-V1", lambda d, n: window_sums(d[:n], 4), lambda r: array(r, least=4, most=12),
     [[[3, -1, 4, 1], 4]])
spec("F-MEDIAN-SIMPLE", lambda d, n: [d[(n - 1) // 2]],
     lambda r: (lambda d, n: [d, n])(*sorted_array(r, 99, 9)), [[[42], 1], [[-9, -4, 6], 3]])
spec("F-MIR-EXACTLY-ONE-ZERO", lambda d, n: int(d[:n].count(0) == 1), flags,
     [[[0], 1], [[4, 7, 2], 3], [[5, 0, 0], 2], [[3, 8, 0], 2]])
spec("F-MIR-MAX-SUM-WINDOW", lambda d, n, k: max(window_sums(d[:n], k)),
     lambda r: array_and(r, lambda d, n: [r.randint(1, n)], least=2, most=12),
     [[[-5, -2, -9], 3, 1], [[-5, -2, -9], 3, 2], [[6, 1, 3], 3, 3]])
spec("F-MIR-MOD-EACH", lambda d, n, k: [v % k for v in d[:n]],
     lambda r: array_and(r, lambda d, n: [r.randint(2, 12)], low=0, high=99, least=2))
spec("F-MIR-SUM-RANGE", lambda d, n, a, b: sum(d[a - 1 : b]),
     lambda r: array_and(r, lambda d, n: sorted((r.randint(1, n), r.randint(1, n))), least=2),
     [[[8, 3, 5], 3, 1, 3], [[8, 3, 5], 3, 2, 2]])
spec("SUM-RANGE-2 V-SUM-RANGE-2", lambda a, b: sum(range(a, b + 1)),
     lambda r: (lambda a: [a, a + r.randint(1, 60)])(r.randint(-20, 80)), [[9, 9], [1, 100], [-3, 5]])
spec("F-MTX-COLMAX", lambda d, n, h, w: [max(d[c::w]) for c in range(w)], grid)
spec("F-MTX-ROWMAX", lambda d, n, h, w: [max(d[i * w : (i + 1) * w]) for i in range(h)], grid)
for name, height, width in (("F-MTX-TRAN4X2", 4, 2), ("MTX-TRANS-2X3", 2, 3), ("MTX-TRANS-3X2", 3, 2)):
    spec(name, lambda d, n, h, w: [v for c in range(w) for v in d[c::w]],
         lambda r, h=height, w=width: [[r.randint(-99, 99) for _ in range(h * w)], h * w, h, w])
spec("F-OFFSET-RANGE", lambda s, n: list(range(s, s + n)),
     lambda r: [r.randint(-40, 900), r.randint(1, 12)], [[-2, 5], [7, 1]])
spec("F-REC2-MERGE-000", merged, two_tables)
spec("F-SKIP-FIRST-N", lambda d, n, k: d[k:n],
     lambda r: array_and(r, lambda d, n: [r.randint(1, n - 1)], least=2), [[[5, 8, 2], 3, 0]])
spec("F-STAT-MED000", lower_median, median_input)
spec("F-THRESHOLD-BINARY", lambda d, n, k: [int(v >= k) for v in d[:n]],
     lambda r: array_and(r, lambda d, n: [r.choice(d[:n])], least=3), [[[-3, 4, -8], 3, -3]])
spec("F-VARIANCE", lambda d, n: float(pvariance([exact(v) for v in d[:n]])),
     lambda r: (lambda d, n: [[step(r, 0, 20, 0.5) for _ in d], n])(*array(r, least=2)), [[[4, 4, 4], 3]])

# Numbers


def next_prime(n):
    n += 1
    while not is_prime(n):
        n += 1
    return n


def is_prime(n):
    return int(n > 1 and all(n % d for d in range(2, isqrt(n) + 1)))


def roman(n):
    out = ""
    for digit, (one, five, ten) in zip(
        f"{n:04d}", (("M", "", ""), ("C", "D", "M"), ("X", "L", "C"), ("I", "V", "X")), strict=True
    ):
        out += ("", one, one * 2, one * 3, one + five, five, five + one, five + one * 2,
                five + one * 3, one + ten)[int(digit)]
    return out


def pair_with_factor(r, high):
    factor = r.randint(1, 12)
    top = high // factor
    return [factor * r.randint(1, top), factor * r.randint(1, top)]


def percentage(part, total):
    return rounded(exact(part) * 100 / exact(total))


def percentage_input(r):
    """A total and a part whose percentage needs no rounding."""
    while True:
        total = r.choice((20, 40, 50, 80, 125, 160, 200, 250, 400, 500, 640, 800, 1000, 2500))
        part = exact(total) * exact(step(r, 1, 150, 0.5)) / 100
        if part == part.quantize(Decimal("0.01")):
            return [float(part), float(total)]


def average(a, b, v, w):
    return (exact(a) * exact(v) + exact(b) * exact(w)) / (exact(v) + exact(w))


def average_input(r):
    """Two values and their weights whose average needs no rounding."""
    while True:
        weights = r.choice(((1, 1), (1, 3), (3, 1), (2, 3), (3, 2), (1, 4), (4, 1), (7, 3), (0.5, 1.5)))
        args = [step(r, -50, 200, 0.5), step(r, -50, 200, 0.5), *map(float, weights)]
        if average(*args) == average(*args).quantize(Decimal("0.01")):
            return args


def day_of_year(y, m, d):
    return date(y, m, d).timetuple().tm_yday


def money(r, low=10, high=5000, unit=0.5):
    return step(r, low, high, unit)


def whole(low, high, count=1):
    return lambda r: [r.randint(low, high) for _ in range(count)]


spec("F-AVERAGE-FOUR", lambda *v: sum(v) / 4, whole(-50, 100, 4), [[-3, 3, -3, 3], [1, 2, 3, 4]])
spec("F-AVERAGE-TWO", lambda *v: sum(v) / 2, whole(-50, 100, 2), [[-7, 7], [-5, -8]])
spec("F-COUNT-RANGE", lambda a, b: b - a + 1,
     lambda r: (lambda a: [a, a + r.randint(1, 500)])(r.randint(0, 900)), [[0, 9], [100, 200]])
spec("F-DAY-OF-YEAR", day_of_year,
     lambda r: [r.randint(1801, 2099), r.randint(1, 12), r.randint(1, 28)],
     [[2023, 12, 31], [2024, 12, 31], [2000, 3, 1], [2024, 2, 29], [2023, 7, 4], [2022, 5, 9], [2100, 10, 15]])
spec("F-FACTORIAL-1", factorial, whole(0, 15), [[0], [1], [15]])
spec("F-GCD-TWO", gcd, lambda r: pair_with_factor(r, 5000), [[17, 5], [1000000, 750000], [9, 9]])
spec("F-HA-BASE-GCD-1", gcd, lambda r: pair_with_factor(r, 999), [[17, 5], [999, 111]])
spec("F-HA-BASE-LCM-1", lcm, lambda r: pair_with_factor(r, 99), [[99, 98], [6, 6], [7, 49]])
spec("F-LCM-2", lcm, lambda r: pair_with_factor(r, 400), [[9, 9], [7, 49], [1000, 750]])
spec("F-INT-TO-ROMAN", roman, whole(1, 3999), [[3999], [3888], [4], [2026]])
spec("F-LAST-DIGIT", lambda n: n % 10, whole(10, 999999), [[7], [987654321]])
spec("F-MAX-TWO", max, whole(-99, 99, 2), [[-3, -8], [-15, 2]])
spec("F-MOD-EXP-3", pow, lambda r: [r.randint(2, 50), r.randint(1, 40), r.randint(3, 5000)], [[9, 0, 5]])
spec("F-NEXT-PRIME", next_prime, whole(20, 5000), [[0], [2], [89], [113]])
spec("F-NTH-EVEN", lambda n: 2 * n, whole(10, 90000), [[1]])
spec("F-PARITY-BIT", lambda n: n.bit_count() % 2, lambda r: [r.randint(1, 511)], [[8], [0], [510]])
spec("F-POWER-INT", lambda b, e: b**e,
     lambda r: [r.randint(-9, 12), r.randint(1, 6)], [[-2, 3], [-3, 4], [10, 9], [5, 1]])
spec("F-PRIME-FLAG", is_prime,
     lambda r: [r.randint(100, 9999) if r.random() < 0.5 else next_prime(r.randint(100, 9999))],
     [[2], [1], [97], [91], [0], [28]])
spec("F-QUARTER-OF-MONTH", lambda m: (m - 1) // 3 + 1, whole(1, 12), [[1], [3], [6], [7], [9], [10]])
spec("F-REVERSE-DIGITS", lambda n: int(str(n)[::-1]), whole(100, 999999), [[7], [1001], [98700]])
spec("F-TOTAL-MINUTES", lambda h, m: h * 60 + m, lambda r: [r.randint(0, 200), r.randint(0, 59)], [[0, 45], [3, 0]])

# Decimals

spec("F-DEC-ADD-001", lambda a, b: float(exact(a) + exact(b)),
     lambda r: [step(r, -999, 9999, 0.01), step(r, -999, 9999, 0.01)], [[-3.5, 3.25], [0.0, -0.05]])
spec("F-DEC-PCTOF-001", percentage, percentage_input, [[90.0, 60.0], [0.5, 200.0]])
spec("F-DEC-WAVG-001", lambda *v: rounded(average(*v)), average_input)
spec("F-ANNUAL-SALARY", lambda m: m * 12, lambda r: [money(r)], [[0.5]])
spec("F-ANNULUS-AREA", lambda a, b: pi * (a * a - b * b),
     lambda r: (lambda b: [b + step(r, 0.5, 6, 0.5), b])(step(r, 0.5, 8, 0.5)))
spec("F-BMI", lambda w, h: w / (h * h), lambda r: [step(r, 45, 120, 0.5), step(r, 1.4, 2.1, 0.05)])
spec("F-CONE-VOLUME", lambda a, h: pi * a * a * h / 3, lambda r: [step(r, 0.5, 9, 0.5), step(r, 0.5, 12, 0.5)])
spec("F-DOLLARS-TO-CENTS", lambda v: round(v * 100), lambda r: [step(r, 0, 900, 0.25)], [[0.25], [100.0]])
spec("F-FT-TO-M", lambda v: v * 0.3048, lambda r: [step(r, 0.5, 300, 0.5)], [[1.0]])
spec("F-INCH-TO-CM", lambda v: v * 2.54, lambda r: [step(r, 0.5, 300, 0.5)], [[0.5]])
spec("F-KG-TO-TONNES", lambda v: v / 1000, lambda r: [step(r, 100, 90000, 10)], [[500.0]])
spec("F-LB-TO-OZ", lambda v: v * 16, lambda r: [step(r, 0.25, 400, 0.25)], [[0.25]])
spec("F-PRESENT-VALUE", lambda f, i, y: f / (1 + i) ** y,
     lambda r: [money(r), step(r, 0.01, 0.15, 0.01), r.randint(1, 10)], [[500.0, 0.05, 0]])
spec("F-PRESSURE", lambda f, a: f / a, lambda r: [step(r, 1, 900, 0.5), step(r, 0.5, 25, 0.5)])
spec("F-PROFIT-MARGIN", lambda s, c: (s - c) / s * 100,
     lambda r: (lambda s: [s, step(r, 1, s * 1.2, 0.5)])(money(r)), [[50.0, 60.0]])
spec("F-RAD-TO-DEG", lambda v: v * 180 / pi, lambda r: [step(r, 0.1, 6.2, 0.1)], [[1.0]])
spec("F-SECTOR-AREA", lambda a, t: a * a * t / 2, lambda r: [step(r, 0.5, 12, 0.5), step(r, 0.1, 6, 0.1)])
spec("F-SIMPLE-TOTAL", lambda p, i, y: p * (1 + i * y),
     lambda r: [money(r), step(r, 0.01, 0.15, 0.01), step(r, 0.5, 10, 0.5)])
spec("F-SQUARE-PERIM", lambda s: 4 * s, lambda r: [step(r, 0.5, 300, 0.5)], [[0.25]])
spec("F-STRAIGHT-LINE-DEP", lambda c, s, y: (c - s) / y,
     lambda r: (lambda c: [c, step(r, 0, c / 2, 0.5), float(r.randint(2, 15))])(money(r, 200)))
spec("F-TWO-DISCOUNTS", lambda p, a, b: p * (1 - a / 100) * (1 - b / 100),
     lambda r: [money(r), step(r, 5, 60, 5), step(r, 5, 60, 5)], [[80.0, 0.0, 25.0]])

# These functions read the sizes of the inputs from the description.
FROM_DESCRIPTION = (two_tables, median_input)
