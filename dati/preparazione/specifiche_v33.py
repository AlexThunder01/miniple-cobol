"""V3.3 text transformations and order statistics with Python test oracles."""

from itertools import groupby
from random import Random

from specifiche_v3 import Exercise
from specifiche_v3_estese import fields, loop, storage, when

SAMPLES = (
    "Ab3# yB9",
    "",
    "    Z",
    "   0",
    "AZ",
    "aabbccc",
    "909",
    "#%&-",
    " 1Z x  e ",
    "zZ00..a",
    "C0FFEE",
    "9X9X9",
    "x",
    "A",
    "B.7- x_1",
    "fFz0!",
    "ab#Cd#Ef",
    "#4#5##",
    "a     b",
    "0123456789" * 5,
    "AZa0 " * 9 + "B#-.9",
)
INDEX = "PIC 9(3)"


def example(rule, cases):
    data, result = next((x, y) for x, y in cases if str(y).strip() and y != 0)
    args = ", ".join(repr(v) for v in data.values())
    return f"{rule} For input fields ({args}), return {result!r}."


def write_char(expr):
    return ["ADD 1 TO WS-P", f"MOVE {expr} TO RESULT(WS-P:1)"]


def filters():
    predicates = [
        ("digit", "digits", "WS-C IS NUMERIC", str.isdigit),
        ("upper", "uppercase letters", "WS-C >= 'A' AND WS-C <= 'Z'", str.isupper),
        ("lower", "lowercase letters", "WS-C >= 'a' AND WS-C <= 'z'", str.islower),
        ("separator", "spaces and hyphens", "WS-C = SPACE OR '-'", lambda c: c in " -"),
        (
            "mark",
            "the marks #, . and -",
            "WS-C = '#' OR '.' OR '-'",
            lambda c: c in "#.-",
        ),
        (
            "even",
            "even digits",
            "WS-C = '0' OR '2' OR '4' OR '6' OR '8'",
            lambda c: c in "02468",
        ),
    ]
    for kind, desc, condition, accepts in predicates:
        options = [
            (
                "keep",
                "Copy only matches",
                write_char("WS-C"),
                [],
                lambda c, ok: c if ok else "",
            ),
            (
                "omit",
                "Remove the matches",
                ["CONTINUE"],
                write_char("WS-C"),
                lambda c, ok: "" if ok else c,
            ),
            (
                "mask",
                "Replace matches by * and copy the rest",
                write_char("'*'"),
                write_char("WS-C"),
                lambda c, ok: "*" if ok else c,
            ),
            (
                "map",
                "Write Y for a match and N for each other character",
                write_char("'Y'"),
                write_char("'N'"),
                lambda c, ok: "Y" if ok else "N",
            ),
        ]
        for _, action, yes, no, transform in options:
            rule = f"Ignore trailing spaces of L-TEXT. Match {desc}. {action} in input order. Pad RESULT on the right with spaces."
            cases = [
                (
                    {"L-TEXT": s},
                    "".join(transform(c, accepts(c)) for c in s.rstrip(" ")),
                )
                for s in SAMPLES
            ]
            body = [
                "MOVE SPACES TO RESULT",
                "MOVE 0 TO WS-P",
                "COMPUTE WS-N = FUNCTION LENGTH(FUNCTION TRIM(L-TEXT TRAILING))",
                *loop(
                    "WS-I",
                    "WS-N",
                    ["MOVE L-TEXT(WS-I:1) TO WS-C", *when(condition, yes, no)],
                ),
            ]
            yield Exercise(
                f"filter-{kind}",
                "character filters",
                example(rule, cases),
                fields(("TEXT", "PIC X(50)")),
                "PIC X(50)",
                storage("WS-I", "WS-P", "WS-N", decl=INDEX) + ["01 WS-C PIC X."],
                body,
                cases,
            )


def paired_text():
    pairs = [
        ("A17q", "A23q"),
        ("aAB8", "b0C7"),
        ("", ""),
        ("z", "A"),
        ("1", "1"),
        ("Aa", "aA"),
        ("100", "110"),
        ("aa 12", "z09 b"),
        ("24AB", "AB09"),
        ("a Z", "z A"),
        ("XYZ", ""),
        ("", "987"),
        ("9" * 25, "1" * 25),
        ("a1b2c" * 5, "8xyab" * 5),
        ("A" * 24 + "b", "A" * 24 + "c"),
        ("9a0", "9b9"),
        ("AB", "BC"),
        ("xx0x", "0x03"),
    ]
    options = [
        (
            "different",
            "the two characters differ",
            "WS-A NOT = WS-B",
            lambda a, b: a != b,
        ),
        (
            "less",
            "the left character precedes the right in ASCII",
            "WS-A < WS-B",
            lambda a, b: a < b,
        ),
        (
            "digits",
            "both characters are digits",
            "WS-A IS NUMERIC AND WS-B IS NUMERIC",
            lambda a, b: a.isdigit() and b.isdigit(),
        ),
        (
            "mixed",
            "exactly one character is a digit",
            "(WS-A IS NUMERIC AND WS-B IS NOT NUMERIC) OR (WS-A IS NOT NUMERIC AND WS-B IS NUMERIC)",
            lambda a, b: a.isdigit() != b.isdigit(),
        ),
    ]
    for kind, description, condition, test in options:
        for action, cobol, output in [
            ("copy the left character", "WS-A", lambda a, b: a),
            ("copy the right character", "WS-B", lambda a, b: b),
            ("append both, left first", None, lambda a, b: a + b),
            ("append both, right first", "reverse", lambda a, b: b + a),
        ]:
            rule = f"Compare L-LEFT and L-RIGHT by position through the shorter length after trimming trailing spaces. Where {description}, {action}. Skip other pairs. Right-pad with spaces."
            cases = [
                (
                    {"L-LEFT": s, "L-RIGHT": t},
                    "".join(
                        output(a, b)
                        for a, b in zip(s.rstrip(), t.rstrip(), strict=False)
                        if test(a, b)
                    ),
                )
                for s, t in pairs
            ]
            chars = (
                ["WS-A", "WS-B"]
                if cobol is None
                else ["WS-B", "WS-A"]
                if cobol == "reverse"
                else [cobol]
            )
            body = [
                "MOVE SPACES TO RESULT",
                "MOVE 0 TO WS-P",
                "COMPUTE WS-N = FUNCTION MIN(",
                "    FUNCTION LENGTH(FUNCTION TRIM(L-LEFT TRAILING))",
                "    FUNCTION LENGTH(FUNCTION TRIM(L-RIGHT TRAILING)))",
                *loop(
                    "WS-I",
                    "WS-N",
                    [
                        "MOVE L-LEFT(WS-I:1) TO WS-A",
                        "MOVE L-RIGHT(WS-I:1) TO WS-B",
                        *when(
                            condition, [line for c in chars for line in write_char(c)]
                        ),
                    ],
                ),
            ]
            yield Exercise(
                f"paired-{kind}",
                "paired text",
                example(rule, cases),
                fields(("LEFT", "PIC X(25)"), ("RIGHT", "PIC X(25)")),
                "PIC X(50)",
                storage("WS-I", "WS-P", "WS-N", decl=INDEX)
                + ["01 WS-A PIC X.", "01 WS-B PIC X."],
                body,
                cases,
            )


def sections():
    samples = [
        "a#B.cd-E",
        "ab##Cd",
        "1.23.4",
        "x-y-z",
        "..#-..",
        "...",
        "##--",
        "9#..#0",
        "b-..-C",
        ".#-A#-.",
        "A#",
        "-0-",
        "",
        "  # ab",
        "ABc",
        "#" * 50,
        ".z" * 25,
        "a" * 49 + "-",
    ]
    for kind, opener, closer in [
        ("hash", "#", "#"),
        ("dot", ".", "."),
        ("dash", "-", "-"),
        ("span", "#", "-"),
    ]:

        def transform(s, mode, opener=opener, closer=closer):
            inside = False
            result = []
            for ch in s:
                if ch == (closer if inside else opener):
                    inside = not inside
                elif (mode == 0 and inside) or (mode == 1 and not inside):
                    result.append(ch)
                elif mode >= 2:
                    result.append(("*" if mode == 2 else ch.upper()) if inside else ch)
            return "".join(result)

        for mode, (action, yes, no) in enumerate(
            [
                ("Keep only inside characters", write_char("WS-C"), []),
                ("Keep only outside characters", ["CONTINUE"], write_char("WS-C")),
                (
                    "Mask inside characters with * and keep the rest",
                    write_char("'*'"),
                    write_char("WS-C"),
                ),
                (
                    "Uppercase inside characters and keep the rest",
                    write_char("FUNCTION UPPER-CASE(WS-C)"),
                    write_char("WS-C"),
                ),
            ]
        ):
            rule = f"Scan L-LINE without trailing spaces. Start outside. A {opener} outside enters a section and a {closer} inside exits it. Discard these transitions. Treat other characters literally. {action}. Right-pad with spaces."
            cases = [({"L-LINE": s}, transform(s, mode)) for s in samples]
            body = [
                "MOVE SPACES TO RESULT",
                "MOVE 0 TO WS-P WS-ON",
                "COMPUTE WS-N = FUNCTION LENGTH(FUNCTION TRIM(L-LINE TRAILING))",
                *loop(
                    "WS-I",
                    "WS-N",
                    [
                        "MOVE L-LINE(WS-I:1) TO WS-C",
                        "EVALUATE TRUE",
                        f"WHEN WS-ON = 0 AND WS-C = '{opener}'",
                        "    MOVE 1 TO WS-ON",
                        f"WHEN WS-ON = 1 AND WS-C = '{closer}'",
                        "    MOVE 0 TO WS-ON",
                        "WHEN OTHER",
                        *when("WS-ON = 1", yes, no),
                        "END-EVALUATE",
                    ],
                ),
            ]
            yield Exercise(
                f"section-{kind}",
                "section processing",
                example(rule, cases),
                fields(("LINE", "PIC X(50)")),
                "PIC X(50)",
                storage("WS-I", "WS-P", "WS-N", "WS-ON", decl=INDEX)
                + ["01 WS-C PIC X."],
                body,
                cases,
            )


def grouped_text():
    samples = [
        "aaaBBCaaa",
        "aabbbccccD",
        "AaaA",
        "111ab",
        "  AA  AA",
        "",
        "    Z",
        "#",
        "abcd",
        "xxYZZZ",
        "....#",
        "a" * 50,
        "ZZ" * 9 + "ab" * 16,
        "Xy" * 25,
        "??Zz99",
        "00011AAA2222",
        "1" * 49 + "2",
    ]
    for name, description, condition, keep in [
        ("long", "three or more", "WS-LEN >= 3", lambda n: n >= 3),
        (
            "even",
            "an even number of",
            "FUNCTION MOD(WS-LEN, 2) = 0",
            lambda n: n % 2 == 0,
        ),
        (
            "odd",
            "an odd number of",
            "FUNCTION MOD(WS-LEN, 2) = 1",
            lambda n: n % 2 == 1,
        ),
        ("short", "one or two", "WS-LEN <= 2", lambda n: n <= 2),
    ]:
        for action, emit, render in [
            ("emit the character once", write_char("WS-C"), lambda c, n: c),
            ("emit the character twice", write_char("WS-C") * 2, lambda c, n: c * 2),
            (
                "emit its length as two decimal digits",
                [
                    "MOVE WS-LEN TO WS-COUNT",
                    "ADD 1 TO WS-P",
                    "MOVE WS-COUNT TO RESULT(WS-P:2)",
                    "ADD 1 TO WS-P",
                ],
                lambda c, n: f"{n:02}",
            ),
            (
                "emit the character followed by a colon",
                write_char("WS-C") + write_char("':'"),
                lambda c, n: c + ":",
            ),
        ]:
            rule = f"Split L-RAW into maximal runs of equal characters after removing trailing spaces. For each run with {description} characters, {action}. Keep input order. Skip all other runs and right-pad with spaces."
            cases = [
                (
                    {"L-RAW": s},
                    "".join(
                        render(c, n)
                        for c, g in groupby(s.rstrip())
                        for n in [len(list(g))]
                        if keep(n)
                    ),
                )
                for s in samples
            ]
            body = [
                "MOVE SPACES TO RESULT",
                "MOVE 0 TO WS-P",
                "MOVE 1 TO WS-I",
                "COMPUTE WS-N = FUNCTION LENGTH(FUNCTION TRIM(L-RAW TRAILING))",
                "PERFORM UNTIL WS-I > WS-N",
                "    MOVE L-RAW(WS-I:1) TO WS-C",
                "    MOVE 0 TO WS-LEN",
                "    PERFORM UNTIL WS-I > WS-N",
                "        IF L-RAW(WS-I:1) NOT = WS-C",
                "            EXIT PERFORM",
                "        END-IF",
                "        ADD 1 TO WS-LEN WS-I",
                "    END-PERFORM",
                *when(condition, emit),
                "END-PERFORM",
            ]
            yield Exercise(
                f"groups-{name}",
                "run encoding",
                example(rule, cases),
                fields(("RAW", "PIC X(50)")),
                "PIC X(100)",
                storage("WS-I", "WS-P", "WS-N", "WS-LEN", decl=INDEX)
                + ["01 WS-C PIC X."]
                + (
                    ["01 WS-COUNT PIC 99."]
                    if any("WS-COUNT" in stmt for stmt in emit)
                    else []
                ),
                body,
                cases,
            )


def medians():
    rng = Random(3301)
    arrays = [
        [5, 1, 7, 2],
        [],
        [0],
        [1],
        [2, 8],
        [3, 3, 3],
        [-9, -7, -4, -1],
        [-5, 0, 0, 6, 6, 11],
        [-9999, 9999] * 6,
        [0] * 12,
        list(range(12)),
        [9, 7, 5, 3, 1, -1, -3, -5],
        [2, 8, 2, 4, 0, 2, 6],
    ]
    arrays.extend(
        [[rng.randint(-30, 30) for _ in range(n)] for n in (3, 4, 7, 8, 11, 12, 12, 12)]
    )
    for name, description, condition, keep in [
        ("all", "all entries", "", lambda i, x: True),
        ("positive", "positive entries", "WS-V > 0", lambda i, x: x > 0),
        ("negative", "negative entries", "WS-V < 0", lambda i, x: x < 0),
        ("even", "even values", "FUNCTION MOD(WS-V, 2) = 0", lambda i, x: x % 2 == 0),
        ("odd", "odd values", "FUNCTION MOD(WS-V, 2) = 1", lambda i, x: x % 2 == 1),
        (
            "left",
            "entries at odd positions",
            "FUNCTION MOD(WS-I, 2) = 1",
            lambda i, x: i % 2 == 1,
        ),
        (
            "right",
            "entries at even positions",
            "FUNCTION MOD(WS-I, 2) = 0",
            lambda i, x: i % 2 == 0,
        ),
        (
            "outside",
            "entries of magnitude above 5",
            "FUNCTION ABS(WS-V) > 5",
            lambda i, x: abs(x) > 5,
        ),
        (
            "inside",
            "entries of magnitude at most 5",
            "FUNCTION ABS(WS-V) <= 5",
            lambda i, x: abs(x) <= 5,
        ),
    ]:
        for action, expr, calc in [
            ("the lower median", "WS-LO", lambda a, b: a),
            ("the upper median", "WS-HI", lambda a, b: b),
            (
                "twice the median, the sum of those two values",
                "WS-LO + WS-HI",
                lambda a, b: a + b,
            ),
            (
                "the upper median minus the lower median",
                "WS-HI - WS-LO",
                lambda a, b: b - a,
            ),
        ]:
            rule = f"From the first L-N (0..12) entries of L-DATA, retain {description}. Positions start at 1. Sort ascending with duplicates. The two central values are the lower and upper medians. For odd lengths use the middle value for both. Return {action}, or zero for an empty selection."
            cases = []
            for seq in arrays:
                vals = sorted(x for i, x in enumerate(seq, 1) if keep(i, x))
                y = (
                    calc(vals[(len(vals) - 1) // 2], vals[len(vals) // 2])
                    if vals
                    else 0
                )
                cases.append(({"L-DATA": seq, "L-N": len(seq)}, y))
            insert = [
                "ADD 1 TO WS-K",
                "MOVE WS-K TO WS-J",
                "PERFORM UNTIL WS-J <= 1",
                "    IF WS-X(WS-J - 1) <= WS-V",
                "        EXIT PERFORM",
                "    END-IF",
                "    MOVE WS-X(WS-J - 1) TO WS-X(WS-J)",
                "    SUBTRACT 1 FROM WS-J",
                "END-PERFORM",
                "MOVE WS-V TO WS-X(WS-J)",
            ]
            body = [
                "MOVE 0 TO RESULT WS-K",
                *loop(
                    "WS-I",
                    "L-N",
                    [
                        "MOVE L-DATA(WS-I) TO WS-V",
                        *(insert if name == "all" else when(condition, insert)),
                    ],
                ),
                *when(
                    "WS-K > 0",
                    [
                        "COMPUTE WS-I = FUNCTION INTEGER((WS-K + 1) / 2)",
                        "COMPUTE WS-J = FUNCTION INTEGER(WS-K / 2) + 1",
                        "MOVE WS-X(WS-I) TO WS-LO",
                        "MOVE WS-X(WS-J) TO WS-HI",
                        f"COMPUTE RESULT = {expr}",
                    ],
                ),
            ]
            yield Exercise(
                f"median-{name}",
                "order statistics",
                example(rule, cases),
                fields(("DATA", "OCCURS 12 TIMES PIC S9(4)"), ("N", "PIC 99")),
                "PIC S9(5)",
                storage("WS-I", "WS-J", "WS-K", decl=INDEX)
                + storage("WS-V", "WS-LO", "WS-HI", decl="PIC S9(4)")
                + ["01 WS-TABLE.", "   05 WS-X OCCURS 12 TIMES PIC S9(4)."],
                body,
                cases,
            )


def catalog():
    yield from filters()
    yield from paired_text()
    yield from sections()
    yield from grouped_text()
    yield from medians()
