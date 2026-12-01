"""Specifiche originali e oracoli Python del test finale COBOL."""
import re
from collections import Counter
from textwrap import dedent

from coboleval_format import build_skeleton

N = "PIC 9(3)"
INT = "PIC S9(6)"
ARRAY = "OCCURS 12 TIMES PIC S9(6)"
TEXT = "PIC X(24)"
RESULT = "PIC S9(9)"
EXERCISES = []


def add(name, domain, description, params, body, examples, oracle, *, add_return=True):
    params = [{"name": "L-" + key, "decl": decl} for key, decl in params]
    task = "FNL-" + name
    spec = {
        "program_id": task, "entry_point": name.lower().replace("-", "_"),
        "params": params, "docstring": [description],
        "result": {"name": "RESULT", "decl": RESULT},
    }
    # Il riferimento parte dopo WORKING-STORAGE SECTION e usa colonne fixed-format.
    completion = "\n".join("       " + line if line else "" for line in
                             dedent(body).strip("\n").splitlines())
    if add_return:
        completion += "\n           GOBACK."
    completion += f"\n       END PROGRAM {task}.\n"
    if any(len(line) > 72 for line in completion.splitlines()):
        raise ValueError(f"Colonna 72 superata: {task}")
    skeleton = build_skeleton(spec)
    prompt = (
        "Complete the GnuCOBOL subprogram in fixed format. Output only the "
        "COBOL suffix after the final WORKING-STORAGE SECTION line. Keep "
        "PROCEDURE DIVISION USING LINKED-ITEMS, store the answer in RESULT "
        "and finish with GOBACK and END PROGRAM.\n\n"
        f"```cobol\n{skeleton}\n```"
    )
    cases = []
    for idx, example in enumerate(examples, 1):
        inputs = {}
        for param, value in zip(params, example, strict=True):
            inputs[param["name"]] = value
        cases.append({"case_id": f"{task}-{idx:02d}", "inputs": inputs,
                      "expected": oracle(*example)})
    if len(cases) < 6 or len({case["expected"] for case in cases}) < 2:
        raise ValueError(f"Copertura minima non soddisfatta: {task}")
    EXERCISES.append({
        "task_id": task, "domain": domain, "entry_point": spec["entry_point"],
        "description": description, "prompt": prompt, "skeleton": skeleton,
        "params": params, "result": spec["result"], "completion": completion,
        "cases": cases,
    })


add("ISBN13-CHECK", "identifiers",
    "Return 1 if the thirteen characters are decimal digits and form a valid ISBN-13 checksum. "
    "Multiply positions 1, 3, 5, 7, 9, 11 and 13 by 1, and the even positions by 3. "
    "The weighted sum must be divisible by 10. Return 0 for an invalid string. "
    "Do not require a particular prefix.",
    [("TEXT", "PIC X(13)")], """
    01 WS-I PIC 99.
    01 WS-D PIC 9.
    01 WS-TOTAL PIC 999.
    PROCEDURE DIVISION USING LINKED-ITEMS.
        MOVE 0 TO RESULT WS-TOTAL
        PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 13
            IF L-TEXT(WS-I:1) < "0" OR L-TEXT(WS-I:1) > "9"
                GOBACK
            END-IF
            COMPUTE WS-D = FUNCTION NUMVAL(L-TEXT(WS-I:1))
            IF FUNCTION MOD(WS-I, 2) = 0
                COMPUTE WS-TOTAL = WS-TOTAL + 3 * WS-D
            ELSE
                ADD WS-D TO WS-TOTAL
            END-IF
        END-PERFORM
        IF FUNCTION MOD(WS-TOTAL, 10) = 0 MOVE 1 TO RESULT END-IF
    """,
    [("9780306406157",), ("9780306406158",), ("9780131103627",), ("0000000000000",),
     ("0000000000001",), ("97803X6406157",), ("978030640615 ",), ("1020000000007",)],
    lambda s: int(bool(re.fullmatch(r"[0-9]{13}", s)) and
                  (sum(map(int, s[::2])) + 3 * sum(map(int, s[1::2]))) % 10 == 0))



def half_even(n):
    from fractions import Fraction
    return round(Fraction(n, 10))


add("EVEN-ROUND", "numeric rules",
    "L-COUNT is a nonnegative amount in tenths of a unit. Return the nearest whole unit. "
    "At an exact midpoint, choose the even whole unit. The input ranges from 0 to 999999.",
    [("COUNT", "PIC 9(6)")], """
    01 WS-Q PIC 9(6).
    01 WS-R PIC 9.
    PROCEDURE DIVISION USING LINKED-ITEMS.
        DIVIDE L-COUNT BY 10 GIVING WS-Q REMAINDER WS-R
        MOVE WS-Q TO RESULT
        IF WS-R > 5 OR (WS-R = 5 AND FUNCTION MOD(WS-Q, 2) = 1)
            ADD 1 TO RESULT
        END-IF
    """,
    [(x,) for x in (0, 4, 5, 6, 14, 15, 25, 35, 101, 105, 995, 999999)], half_even)


add("LIMITED-CHANGE", "planning",
    "Return 1 if the requested amount can be paid exactly using coins worth 7, 4 and 1. "
    "Each count is a maximum inventory, at most 12. Return 0 if no choice works. "
    "A request of zero is payable.",
    [("AMOUNT", N), ("SEVENS", N), ("FOURS", N), ("ONES", N)], """
    01 WS-I PIC 99.
    01 WS-J PIC 99.
    01 WS-REST PIC S9(4).
    PROCEDURE DIVISION USING LINKED-ITEMS.
        MOVE 0 TO RESULT
        PERFORM VARYING WS-I FROM 0 BY 1 UNTIL WS-I > L-SEVENS
            PERFORM VARYING WS-J FROM 0 BY 1 UNTIL WS-J > L-FOURS
                COMPUTE WS-REST = L-AMOUNT - (7 * WS-I + 4 * WS-J)
                IF WS-REST >= 0 AND WS-REST <= L-ONES
                    MOVE 1 TO RESULT
                    GOBACK
                END-IF
            END-PERFORM
        END-PERFORM
    """,
    [(0,0,0,0), (1,0,0,0), (8,1,2,0), (8,1,1,0), (12,2,1,1),
     (11,1,1,0), (144,12,12,12), (145,12,12,12), (6,3,1,2), (6,3,1,1)],
    lambda amount,a,b,c: int(amount in {7*i + 4*j + k for i in range(a+1)
                                        for j in range(b+1) for k in range(c+1)}))


def weekdays(start, days, blackout):
    return sum((start+offset) % 7 < 5
               for offset in range(days) if offset != blackout)


add("BUSINESS-SPAN", "calendar",
    "Count weekdays among L-DAYS consecutive calendar days. Include the first day "
    "at offset zero. L-START uses Monday=0 through Sunday=6. Exclude the day at "
    "zero-based offset L-BLACKOUT if it falls in the interval. Use -1 for no blackout. "
    "A blackout on a weekend removes no weekday.",
    [("START", N), ("DAYS", N), ("BLACKOUT", INT)], """
    01 WS-I PIC 9(4).
    01 WS-DAY PIC 9.
    PROCEDURE DIVISION USING LINKED-ITEMS.
        MOVE 0 TO RESULT
        MOVE L-START TO WS-DAY
        PERFORM VARYING WS-I FROM 0 BY 1 UNTIL WS-I >= L-DAYS
            IF WS-DAY < 5 AND WS-I NOT = L-BLACKOUT
                ADD 1 TO RESULT
            END-IF
            COMPUTE WS-DAY = FUNCTION MOD(WS-DAY + 1, 7)
        END-PERFORM
    """,
    [(0,0,-1), (0,1,0), (5,2,-1), (4,4,0), (4,4,1), (6,7,8),
     (0,14,7), (0,14,6), (2,1,1), (0,999,998)], weekdays)


add("INTERVAL-COVER", "intervals",
    "Return the number of distinct integer points covered by two half-open intervals "
    "[L-A,L-B) and [L-C,L-D). Include each start and exclude each end. Starts are at most "
    "their respective ends. An interval whose endpoints are equal is empty.",
    [("A", INT),("B", INT),("C", INT),("D", INT)], """
    01 WS-LEFT PIC S9(6).
    01 WS-RIGHT PIC S9(6).
    01 WS-OVERLAP PIC 9(7).
    PROCEDURE DIVISION USING LINKED-ITEMS.
        COMPUTE WS-LEFT = FUNCTION MAX(L-A, L-C)
        COMPUTE WS-RIGHT = FUNCTION MIN(L-B, L-D)
        COMPUTE WS-OVERLAP = FUNCTION MAX(0, WS-RIGHT - WS-LEFT)
        COMPUTE RESULT = L-B - L-A + L-D - L-C - WS-OVERLAP
    """,
    [(0,0,0,0),(0,5,5,7),(0,5,3,7),(-8,-3,-5,0),(1,8,2,7),
     (4,9,-1,4),(1,8,3,3),(7,8,7,8),(3,7,0,1),(-99,-98,98,99)],
    lambda a,b,c,d: len(set(range(a,b)) | set(range(c,d))))


def incremental_charge(previous, extra):
    rates = {range(0, 100): 2, range(100, 200): 3}
    return sum(next((cost for band,cost in rates.items() if unit in band), 5)
               for unit in range(previous, previous+extra))


add("PROGRESSIVE-DELTA", "billing",
    "Return the incremental charge for L-EXTRA additional units after L-PREV units "
    "have already been billed. Units numbered 1 through 100 cost 2 each, 101 through "
    "200 cost 3 each, and 201 onwards cost 5 each. Charge only the additional units.",
    [("PREV", N), ("EXTRA", N)], """
    01 WS-END PIC 9(4).
    01 WS-FIRST PIC 9(4).
    01 WS-SECOND PIC 9(4).
    PROCEDURE DIVISION USING LINKED-ITEMS.
        COMPUTE WS-END = L-PREV + L-EXTRA
        COMPUTE WS-FIRST = FUNCTION MAX(0,
            FUNCTION MIN(100, WS-END) - L-PREV)
        COMPUTE WS-SECOND = FUNCTION MAX(0,
            FUNCTION MIN(200, WS-END) - FUNCTION MAX(100, L-PREV))
        COMPUTE RESULT = 2 * WS-FIRST + 3 * WS-SECOND
            + 5 * (L-EXTRA - WS-FIRST - WS-SECOND)
    """,
    [(0,0),(0,100),(99,2),(100,1),(199,2),(200,1),(350,4),(90,130),(100,100)],
    incremental_charge)


def rotations(values, length):
    values = values[:length]
    ordered = sorted(values)
    return next((cut for cut in range(max(1, length))
                 if values[cut:]+values[:cut] == ordered), -1)


add("CYCLE-SORT", "circular sequences",
    "Given the first L-COUNT values, return the fewest left rotations needed to "
    "make them nondecreasing. A left rotation moves the first value to the end. "
    "Return -1 if impossible. An empty or already sorted sequence returns 0. "
    "L-COUNT is between 0 and 12.",
    [("DATA", ARRAY), ("COUNT", N)], """
    01 WS-I PIC 99.
    01 WS-NEXT PIC 99.
    01 WS-DROPS PIC 99.
    PROCEDURE DIVISION USING LINKED-ITEMS.
        MOVE 0 TO RESULT WS-DROPS
        PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I >= L-COUNT
            COMPUTE WS-NEXT = WS-I + 1
            IF L-DATA(WS-I) > L-DATA(WS-NEXT)
                ADD 1 TO WS-DROPS
                MOVE WS-I TO RESULT
            END-IF
        END-PERFORM
        IF WS-DROPS > 1
            MOVE -1 TO RESULT
        ELSE
            IF WS-DROPS = 1
                IF L-DATA(L-COUNT) > L-DATA(1)
                    MOVE -1 TO RESULT
                END-IF
            END-IF
        END-IF
    """,
    [([],0),([4],1),([3,4,1,2],4),([1,4,2,3],4),([4,3,2,1],4),
     ([2,2,1,2],4),([-3,-3,-2],3),([2,1],2),([5,1,5,5],4)], rotations)


def alternating_run(values, count):
    values = values[:count]
    return max((right-left for left in range(count) for right in range(left+1,count+1)
                if all((a-b) % 2 for a,b in zip(values[left:right], values[left+1:right]))),
               default=0)


add("SWING-RUN", "sequence runs",
    "Return the length of the longest contiguous run in which each adjacent pair "
    "has opposite parity. Negative values follow ordinary even/odd parity. "
    "Use only the first L-COUNT values, where 0 <= L-COUNT <= 12.",
    [("DATA", ARRAY), ("COUNT", N)], """
    01 WS-I PIC 99.
    01 WS-LENGTH PIC 99.
    01 WS-PREV PIC 9.
    01 WS-CUR PIC 9.
    PROCEDURE DIVISION USING LINKED-ITEMS.
        MOVE 0 TO RESULT WS-LENGTH
        PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
            COMPUTE WS-CUR = FUNCTION MOD(L-DATA(WS-I), 2)
            IF WS-I = 1 OR WS-CUR = WS-PREV
                MOVE 1 TO WS-LENGTH
            ELSE
                ADD 1 TO WS-LENGTH
            END-IF
            COMPUTE RESULT = FUNCTION MAX(RESULT, WS-LENGTH)
            MOVE WS-CUR TO WS-PREV
        END-PERFORM
    """,
    [([],0),([2],1),([2,4,6],3),([-3,-2,-1,0,1],5),([0,2,3,4,5,7,8],7),
     ([0,1,2,2,1],5),([7,6,5,4,3,2,1,0,-1,-2,-3,-4],12),([0,1,2],2)],
    alternating_run)


def initial_reserve(values, count):
    # Simula ogni possibile riserva iniziale da zero, usando il primo esito valido.
    from itertools import accumulate
    partial = tuple(accumulate(values[:count]))
    return next(start for start in range(1+sum(abs(x) for x in values[:count]))
                if all(start+change >= 0 for change in partial))


add("RESERVE-MIN", "inventory balance",
    "Return the smallest nonnegative initial inventory that keeps a running inventory "
    "nonnegative after every signed change, processed in order. Only the first L-COUNT "
    "changes are used, with at most 12. An empty sequence requires zero inventory.",
    [("DATA", ARRAY), ("COUNT", N)], """
    01 WS-I PIC 99.
    01 WS-BAL PIC S9(9).
    PROCEDURE DIVISION USING LINKED-ITEMS.
        MOVE 0 TO RESULT WS-BAL
        PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
            ADD L-DATA(WS-I) TO WS-BAL
            COMPUTE RESULT = FUNCTION MAX(RESULT, 0 - WS-BAL)
        END-PERFORM
    """,
    [([],0),([4,5],2),([-4,5],2),([4,-8,2,-3],4),([-2,2,-2],3),
     ([0,-5,6,-11],4),([2,-2],2),([-7,-7,7,-7],4),([2,-8,-100],2)],
    initial_reserve)


def hysteresis(values,count,low,high):
    alarms = [reading >= high for reading in values[:count] if reading <= low or reading >= high]
    return sum(on and not prev for prev,on in zip([False]+alarms, alarms))


add("HYSTERESIS", "stateful thresholds",
    "An alarm starts off. A reading at or above L-HIGH turns it on, and a reading at "
    "or below L-LOW turns it off. Intermediate readings preserve the state. "
    "Count off-to-on transitions among the first L-COUNT readings (0 to 12). "
    "L-LOW is strictly lower than L-HIGH.",
    [("DATA",ARRAY),("COUNT",N),("LOW",INT),("HIGH",INT)], """
    01 WS-I PIC 99.
    01 WS-ON PIC 9.
    PROCEDURE DIVISION USING LINKED-ITEMS.
        MOVE 0 TO RESULT WS-ON
        PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
            IF L-DATA(WS-I) <= L-LOW MOVE 0 TO WS-ON END-IF
            IF L-DATA(WS-I) >= L-HIGH AND WS-ON = 0
                ADD 1 TO RESULT
                MOVE 1 TO WS-ON
            END-IF
        END-PERFORM
    """,
    [([],0,0,10),([10],1,0,10),([9,9,10,9,10],5,0,10),
     ([10,0,10,0,10],5,0,10),([5,5,6,7,6],5,5,7),([-3,-1,-3,-1],4,-3,-1),
     ([8,3,8,4,8],5,3,8),([1,2,3],2,0,3)], hysteresis)


def count_peaks(values,count):
    ring = values[:count]
    if count < 3:
        return 0
    return sum(left < center > right
               for left,center,right in zip(ring[-1:]+ring[:-1],ring,ring[1:]+ring[:1]))


add("RING-PEAKS", "circular neighbours",
    "Count the indices whose value is strictly greater than both immediate neighbours "
    "in a circle. The first and last of the first L-COUNT values are neighbours. "
    "Return zero when L-COUNT is less than 3. Equal neighbours prevent a strict peak.",
    [("DATA",ARRAY),("COUNT",N)], """
    01 WS-I PIC 99.
    01 WS-L PIC 99.
    01 WS-R PIC 99.
    PROCEDURE DIVISION USING LINKED-ITEMS.
        MOVE 0 TO RESULT
        IF L-COUNT >= 3
            PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
                COMPUTE WS-L = WS-I - 1
                IF WS-I = 1 MOVE L-COUNT TO WS-L END-IF
                COMPUTE WS-R = WS-I + 1
                IF WS-I = L-COUNT MOVE 1 TO WS-R END-IF
                IF L-DATA(WS-I) > L-DATA(WS-L)
                    AND L-DATA(WS-I) > L-DATA(WS-R)
                    ADD 1 TO RESULT
                END-IF
            END-PERFORM
        END-IF
    """,
    [([],0),([7],1),([9,0],2),([3,1,2],3),([2,1,3],3),([3,1,3],3),
     ([5,0,4,0,5,0],6),([-4,-2,-3,-1],4),([1,1,1,1],4)], count_peaks)


def brackets(text, count):
    # La riduzione di coppie adiacenti equivale a una pila di delimitatori.
    rest = "".join(c for c in text[:count] if c in "()[]")
    while "()" in rest or "[]" in rest:
        rest = rest.replace("()", "").replace("[]", "")
    return int(not rest)


add("VERIFY-STACK", "nested delimiters",
    "Return 1 if brackets are properly nested and closed, else 0. Match '(' with ')' "
    "and '[' with ']'. Ignore all other characters. Read only the first L-COUNT "
    "characters (0 to 24). An empty bracket sequence is valid.",
    [("TEXT",TEXT),("COUNT",N)], """
    01 WS-I PIC 99.
    01 WS-TOP PIC 99.
    01 WS-STACK PIC X(24).
    01 WS-C PIC X.
    PROCEDURE DIVISION USING LINKED-ITEMS.
        MOVE 0 TO RESULT WS-TOP
        PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
            MOVE L-TEXT(WS-I:1) TO WS-C
            EVALUATE WS-C
                WHEN "(" WHEN "["
                    ADD 1 TO WS-TOP
                    MOVE WS-C TO WS-STACK(WS-TOP:1)
                WHEN ")" WHEN "]"
                    IF WS-TOP = 0 GOBACK END-IF
                    IF (WS-C = ")" AND WS-STACK(WS-TOP:1) NOT = "(")
                    OR (WS-C = "]" AND WS-STACK(WS-TOP:1) NOT = "[")
                        GOBACK
                    END-IF
                    SUBTRACT 1 FROM WS-TOP
            END-EVALUATE
        END-PERFORM
        IF WS-TOP = 0 MOVE 1 TO RESULT END-IF
    """,
    [(s,len(s)) for s in ("","()[]","([x])","([)]",")(","[x", "abc",
                          "[]"*12, "["*12+"]"*12, "(" * 24)] + [("()]",2)], brackets)


def pipes(text, count):
    return re.sub(r"~.", "", text[:count]).count("|")


add("PIPE-ESC", "escaped delimiters",
    "Count unescaped pipe characters ('|') in the first L-COUNT characters "
    "(0 to 24). A tilde '~' escapes the single next character, including a tilde "
    "or pipe. An escaped tilde cannot escape anything. A trailing tilde contributes zero.",
    [("TEXT",TEXT),("COUNT",N)], """
    01 WS-I PIC 99.
    PROCEDURE DIVISION USING LINKED-ITEMS.
        MOVE 0 TO RESULT
        MOVE 1 TO WS-I
        PERFORM UNTIL WS-I > L-COUNT
            EVALUATE L-TEXT(WS-I:1)
                WHEN "~" ADD 1 TO WS-I
                WHEN "|" ADD 1 TO RESULT
            END-EVALUATE
            ADD 1 TO WS-I
        END-PERFORM
    """,
    [(s,len(s)) for s in ("","|","~|","~~|","~~~|","a|b~|c|~",
                          "||||","~x|~x","~","~ |")] + [("|~~|",3)], pipes)


def path_depth(text,count):
    from itertools import accumulate
    delta = {"": 0, ".": 0, "..": -1}
    depths = tuple(accumulate(delta.get(segment, 1) for segment in text[:count].split("/")))
    return -1 if min(depths) < 0 else depths[-1]


add("PATH-DEPTH", "path segments",
    "Starting at root depth zero, split the first L-COUNT characters at slashes. "
    "Ignore empty segments and '.'. A segment equal to '..' goes up one level; "
    "return -1 immediately if that would go above root. Any other segment goes "
    "down one level. Return the final depth. L-COUNT is at most 24.",
    [("TEXT",TEXT),("COUNT",N)], """
    01 WS-START PIC 99.
    01 WS-I PIC 99.
    01 WS-LEN PIC 99.
    PROCEDURE DIVISION USING LINKED-ITEMS.
        MOVE 0 TO RESULT
        MOVE 1 TO WS-START
        PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
            IF L-TEXT(WS-I:1) = "/"
                PERFORM HANDLE-SEGMENT
                COMPUTE WS-START = WS-I + 1
            END-IF
        END-PERFORM
        PERFORM HANDLE-SEGMENT
        GOBACK.

    HANDLE-SEGMENT.
        COMPUTE WS-LEN = WS-I - WS-START
        IF WS-LEN > 0
            EVALUATE L-TEXT(WS-START:WS-LEN)
                WHEN "." CONTINUE
                WHEN ".."
                    SUBTRACT 1 FROM RESULT
                    IF RESULT < 0 GOBACK END-IF
                WHEN OTHER ADD 1 TO RESULT
            END-EVALUATE
        END-IF.
    """,
    [(s,len(s)) for s in ("","/","/a//b/../c","../x","a/../../b",
                          "a/..", "./a/./b", ".../a", "/a/b/c/","a/b/../../../")] +
    [("a/../../b",4)], path_depth, add_return=False)


def first_unique(text,count):
    active = text[:count]
    frequencies = Counter(active)
    return next((index for index,char in enumerate(active,1) if frequencies[char] == 1), 0)


add("FIRST-UNIQUE", "frequency positions",
    "Return the 1-based position of the first character that occurs exactly "
    "once among the first L-COUNT characters (0 to 24). Comparisons are "
    "case-sensitive. A space within that range is a character. Return 0 if no such character exists.",
    [("TEXT",TEXT),("COUNT",N)], """
    01 WS-I PIC 99.
    01 WS-J PIC 99.
    01 WS-SEEN PIC 99.
    PROCEDURE DIVISION USING LINKED-ITEMS.
        MOVE 0 TO RESULT
        PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
            MOVE 0 TO WS-SEEN
            PERFORM VARYING WS-J FROM 1 BY 1 UNTIL WS-J > L-COUNT
                IF L-TEXT(WS-I:1) = L-TEXT(WS-J:1)
                    ADD 1 TO WS-SEEN
                END-IF
            END-PERFORM
            IF WS-SEEN = 1 MOVE WS-I TO RESULT GOBACK END-IF
        END-PERFORM
    """,
    [(s,len(s)) for s in ("","A","AAbbC","aAaa","a a","abacb",
                          "aabb","aa "," aa ","XYYXZZf")] + [("abbac",3)], first_unique)


def proper_period(text,count):
    active = text[:count]
    return next((length for length in range(1,count) if count % length == 0
                 and active[:length] * (count//length) == active), 0)


add("PROPER-PERIOD", "repeated word",
    "Find the smallest prefix length k such that the first L-COUNT characters "
    "are made of two or more exact consecutive copies of that prefix. "
    "Return k, or 0 if no complete repetition exists. L-COUNT is between 0 and 24. "
    "Spaces in the specified range count as characters.",
    [("TEXT",TEXT),("COUNT",N)], """
    01 WS-K PIC 99.
    01 WS-I PIC 99.
    01 WS-POS PIC 99.
    01 WS-OK PIC 9.
    PROCEDURE DIVISION USING LINKED-ITEMS.
        MOVE 0 TO RESULT
        PERFORM VARYING WS-K FROM 1 BY 1 UNTIL WS-K >= L-COUNT
            IF FUNCTION MOD(L-COUNT, WS-K) = 0
                MOVE 1 TO WS-OK
                COMPUTE WS-I = WS-K + 1
                PERFORM UNTIL WS-I > L-COUNT OR WS-OK = 0
                    COMPUTE WS-POS = FUNCTION MOD(WS-I - 1, WS-K)
                        + 1
                    IF L-TEXT(WS-I:1) NOT = L-TEXT(WS-POS:1)
                        MOVE 0 TO WS-OK
                    END-IF
                    ADD 1 TO WS-I
                END-PERFORM
                IF WS-OK = 1 MOVE WS-K TO RESULT GOBACK END-IF
            END-IF
        END-PERFORM
    """,
    [(s,len(s)) for s in ("","a","aa","abab","abcabcabc","ababa",
                          "aaaaaaa", "a a ","abcdabcdabcdabcdabcdabcd","ABCabc")] +
    [("ababx",4)], proper_period)


def grid_robot(text,count,width,height):
    from itertools import accumulate
    moves = {"N":(0,1),"S":(0,-1),"E":(1,0),"W":(-1,0)}
    deltas = [moves[c] for c in text[:count]]
    x = accumulate(dx for dx,dy in deltas)
    y = accumulate(dy for dx,dy in deltas)
    return next((index for index,(xi,yi) in enumerate(zip(x,y),1)
                 if not (0 <= xi < width and 0 <= yi < height)), 0)


add("GRID-ROBOT", "grid moves",
    "A robot starts at (0,0) in a rectangle with 0 <= x < L-WIDTH and "
    "0 <= y < L-HEIGHT. Both dimensions are positive. Scan the first L-COUNT "
    "characters (0 to 24), each one N, E, S or W. N increases y, E increases x, "
    "S decreases y, W decreases x. Return the 1-based step that first leaves "
    "the rectangle or 0 if all steps stay inside.",
    [("TEXT",TEXT),("COUNT",N),("WIDTH",N),("HEIGHT",N)], """
    01 WS-X PIC S9(3).
    01 WS-Y PIC S9(3).
    01 WS-I PIC 99.
    PROCEDURE DIVISION USING LINKED-ITEMS.
        MOVE 0 TO RESULT WS-X WS-Y
        PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
            EVALUATE L-TEXT(WS-I:1)
                WHEN "N" ADD 1 TO WS-Y
                WHEN "S" SUBTRACT 1 FROM WS-Y
                WHEN "E" ADD 1 TO WS-X
                WHEN "W" SUBTRACT 1 FROM WS-X
            END-EVALUATE
            IF WS-X < 0 OR WS-Y < 0
                OR WS-X >= L-WIDTH OR WS-Y >= L-HEIGHT
                MOVE WS-I TO RESULT
                GOBACK
            END-IF
        END-PERFORM
    """,
    [("",0,1,1),("W",1,2,2),("S",1,5,5),("NESW",4,2,2),("NEE",3,2,2),
     ("NN",2,3,2),("EWS",3,2,2),("EE",1,2,2),("N"*24,24,1,24),
     ("EWNSEW",6,2,2)], grid_robot)


def missing_ap(values,count,step):
    active = values[:count]
    if len(active) < 2:
        return 0
    return next((v for v in range(active[0],active[-1],step) if v not in active), 0)


add("MISSING-AP", "arithmetic sequences",
    "The first L-COUNT values (0 to 12) are increasing with positive step L-STEP, "
    "except that at most one interior term can be missing. The first and last "
    "terms, if present, are never missing. Return the missing value, or 0 "
    "if there is no gap. A missing term itself may be zero.",
    [("DATA",ARRAY),("COUNT",N),("STEP",N)], """
    01 WS-I PIC 99.
    01 WS-PREV PIC S9(6).
    PROCEDURE DIVISION USING LINKED-ITEMS.
        MOVE 0 TO RESULT
        MOVE L-DATA(1) TO WS-PREV
        PERFORM VARYING WS-I FROM 2 BY 1 UNTIL WS-I > L-COUNT
            IF L-DATA(WS-I) - WS-PREV > L-STEP
                COMPUTE RESULT = WS-PREV + L-STEP
                GOBACK
            END-IF
            MOVE L-DATA(WS-I) TO WS-PREV
        END-PERFORM
    """,
    [([],0,1),([4],1,2),([1,3,5],3,2),([1,5,7],3,2),([1,3,7],3,2),
     ([-7,-1,2],3,3),([-2,2],2,2),([3,5,9,99],3,2),([5,15],2,5),
     ([2,3,4,5,6,7,8,9,10,11,13,14],12,1)], missing_ap)


def lock_tries(text,count):
    triple = "FFF"
    pos = text[:count].find(triple)
    return 0 if pos < 0 else pos + len(triple)


add("LOCK-TRIES", "reset sequences",
    "Read the first L-COUNT characters (0 to 24). Each 'F' is a failed sign-in "
    "and each 'S' is a successful sign-in that resets the failure streak. "
    "Return the 1-based index of the first failure that completes a streak "
    "of three consecutive failures. Return 0 if no lockout occurs.",
    [("TEXT",TEXT),("COUNT",N)], """
    01 WS-I PIC 99.
    01 WS-FAILS PIC 99.
    PROCEDURE DIVISION USING LINKED-ITEMS.
        MOVE 0 TO RESULT WS-FAILS
        PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
            IF L-TEXT(WS-I:1) = "S"
                MOVE 0 TO WS-FAILS
            ELSE
                ADD 1 TO WS-FAILS
                IF WS-FAILS = 3 MOVE WS-I TO RESULT GOBACK END-IF
            END-IF
        END-PERFORM
    """,
    [(s,len(s)) for s in ("","SSSS","FF","FFF","FFFF","FFSFFSFFF",
                          "FSFSFF","SFFFSSFFF","S"*21+"FFF")] +
    [("FFFS",2)], lock_tries)
