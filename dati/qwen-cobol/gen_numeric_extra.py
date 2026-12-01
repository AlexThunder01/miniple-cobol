#!/usr/bin/env python3
"""
Generatore di 25-30 archetipi NUMERICI distinti per COBOLEval.
Logica algebrica/aritmetica pura: GCD, LCM, primes, factorial, fibonacci, ecc.
Tutti verificati con run_one (GnuCOBOL 3.1.2, max PIC S9(18)).
"""
from __future__ import annotations

from builders import custom, compute, reduce_arr
from harness import run_one


NUMERIC = []


# ============================================================================
# UTILITY: calcolo expect in Python (verità di riferimento)
# ============================================================================

def gcd_py(a: int, b: int) -> int:
    while b:
        a, b = b, a % b
    return abs(a)


def lcm_py(a: int, b: int) -> int:
    return abs(a * b) // gcd_py(a, b) if a and b else 0


def is_prime_py(n: int) -> int:
    if n < 2:
        return 0
    if n == 2:
        return 1
    if n % 2 == 0:
        return 0
    for i in range(3, int(n**0.5) + 1, 2):
        if n % i == 0:
            return 0
    return 1


def count_primes_below_py(n: int) -> int:
    if n <= 2:
        return 0
    count = 1  # 2
    for i in range(3, n, 2):
        if is_prime_py(i):
            count += 1
    return count


def digit_sum_py(n: int) -> int:
    return sum(int(d) for d in str(abs(n)))


def digit_count_py(n: int) -> int:
    if n == 0:
        return 1
    return len(str(abs(n)))


def reverse_number_py(n: int) -> int:
    sign = 1 if n >= 0 else -1
    return sign * int(str(abs(n))[::-1])


def is_palindrome_number_py(n: int) -> int:
    s = str(abs(n))
    return 1 if s == s[::-1] else 0


def factorial_py(n: int) -> int:
    if n < 0:
        return 0
    result = 1
    for i in range(2, n + 1):
        result *= i
    return result


def fibonacci_nth_py(n: int) -> int:
    if n <= 0:
        return 0
    if n == 1:
        return 1
    a, b = 0, 1
    for _ in range(2, n + 1):
        a, b = b, a + b
    return b


def power_py(base: int, exp: int) -> int:
    if exp < 0:
        return 0
    result = 1
    for _ in range(exp):
        result *= base
    return result


def count_divisors_py(n: int) -> int:
    if n == 0:
        return 0
    n = abs(n)
    count = 0
    for i in range(1, int(n**0.5) + 1):
        if n % i == 0:
            count += 1 if i * i == n else 2
    return count


def sum_divisors_py(n: int) -> int:
    if n == 0:
        return 0
    n = abs(n)
    total = 0
    for i in range(1, int(n**0.5) + 1):
        if n % i == 0:
            total += i
            if i != n // i:
                total += n // i
    return total


def is_perfect_number_py(n: int) -> int:
    if n <= 1:
        return 0
    s = sum_divisors_py(n) - n
    return 1 if s == n else 0


def nth_triangular_py(n: int) -> int:
    if n < 1:
        return 0
    return n * (n + 1) // 2


def collatz_steps_py(n: int) -> int:
    if n <= 0:
        return 0
    steps = 0
    while n != 1:
        if n % 2 == 0:
            n //= 2
        else:
            n = 3 * n + 1
        steps += 1
    return steps


def digital_root_py(n: int) -> int:
    n = abs(n)
    while n >= 10:
        n = digit_sum_py(n)
    return n


def count_set_bits_py(n: int) -> int:
    return bin(abs(n)).count('1')


def is_power_of_two_py(n: int) -> int:
    if n <= 0:
        return 0
    return 1 if (n & (n - 1)) == 0 else 0


def floor_sqrt_py(n: int) -> int:
    if n < 0:
        return 0
    if n == 0:
        return 0
    x = int(n ** 0.5)
    while x * x > n:
        x -= 1
    return x


def sum_even_digits_py(n: int) -> int:
    total = 0
    for d in str(abs(n)):
        digit = int(d)
        if digit % 2 == 0:
            total += digit
    return total


def max_digit_py(n: int) -> int:
    return max(int(d) for d in str(abs(n)))


def min_digit_py(n: int) -> int:
    return min(int(d) for d in str(abs(n)))


def is_armstrong_py(n: int) -> int:
    if n < 0:
        return 0
    s = str(n)
    k = len(s)
    return 1 if sum(int(d)**k for d in s) == n else 0


def sum_range_py(a: int, b: int) -> int:
    if a > b:
        a, b = b, a
    return sum(range(a, b + 1))


def abs_diff_py(a: int, b: int) -> int:
    return abs(a - b)


def mod_py(a: int, b: int) -> int:
    if b == 0:
        return 0
    return abs(a) % abs(b)


def nth_square_py(n: int) -> int:
    if n < 1:
        return 0
    return n * n


def is_even_py(n: int) -> int:
    return 1 if n % 2 == 0 else 0


def is_odd_py(n: int) -> int:
    return 1 if n % 2 != 0 else 0


# ============================================================================
# ARCHETIPI NUMERICI (usano custom o compute)
# ============================================================================

# 1. GCD (Euclidean algorithm)
NUMERIC.append(custom(
    "GCD-2", "gcd", "math",
    [("L-A", "PIC S9(9)"), ("L-B", "PIC S9(9)")],
    "PIC S9(9)",
    ["Return the greatest common divisor of a and b.",
     ">>> gcd(12, 8)", "4"],
    """\
           MOVE L-A TO WS-A
           MOVE L-B TO WS-B
           PERFORM UNTIL WS-B = 0
               COMPUTE WS-T = FUNCTION MOD(WS-A, WS-B)
               MOVE WS-B TO WS-A
               MOVE WS-T TO WS-B
           END-PERFORM
           MOVE WS-A TO RESULT""",
    {"inputs": {"L-A": 12, "L-B": 8}, "expect": str(gcd_py(12, 8))},
    ws=["       01 WS-A PIC S9(9).", "       01 WS-B PIC S9(9).", "       01 WS-T PIC S9(9)."]
))

# 2. LCM (usa formula: lcm(a,b) = a*b / gcd(a,b))
expect_lcm = lcm_py(12, 8)
NUMERIC.append(custom(
    "LCM-2", "lcm", "math",
    [("L-A", "PIC S9(9)"), ("L-B", "PIC S9(9)")],
    "PIC S9(18)",
    ["Return the least common multiple of a and b.",
     ">>> lcm(12, 8)", str(expect_lcm)],
    """\
           MOVE L-A TO WS-A
           MOVE L-B TO WS-B
           MOVE WS-A TO WS-A-ORIG
           MOVE WS-B TO WS-B-ORIG
           COMPUTE WS-P = FUNCTION ABS(L-A) * FUNCTION ABS(L-B)
           MOVE 0 TO RESULT
           IF FUNCTION ABS(L-A) > 0 AND FUNCTION ABS(L-B) > 0
               PERFORM UNTIL WS-B = 0
                   COMPUTE WS-T = FUNCTION MOD(WS-A, WS-B)
                   MOVE WS-B TO WS-A
                   MOVE WS-T TO WS-B
               END-PERFORM
               IF WS-A NOT = 0
                   COMPUTE RESULT = WS-P / WS-A
               END-IF
           END-IF""",
    {"inputs": {"L-A": 12, "L-B": 8}, "expect": str(expect_lcm)},
    ws=["       01 WS-A PIC S9(9).", "       01 WS-B PIC S9(9).",
        "       01 WS-T PIC S9(9).", "       01 WS-P PIC S9(18).",
        "       01 WS-A-ORIG PIC S9(9).", "       01 WS-B-ORIG PIC S9(9)."]
))

# 3. Is Prime (0/1)
NUMERIC.append(custom(
    "PRIME-1", "is_prime", "math",
    [("L-N", "PIC S9(9)")],
    "PIC 9",
    ["Return 1 if n is prime, else 0.",
     ">>> is_prime(17)", "1"],
    """\
           IF L-N < 2
               MOVE 0 TO RESULT
           ELSE
               IF L-N = 2
                   MOVE 1 TO RESULT
               ELSE
                   COMPUTE WS-MOD = FUNCTION MOD(L-N, 2)
                   IF WS-MOD = 0
                       MOVE 0 TO RESULT
                   ELSE
                       MOVE 1 TO RESULT
                       COMPUTE WS-SQRT = FUNCTION INTEGER(
                           FUNCTION SQRT(L-N))
                       PERFORM VARYING WS-I FROM 3 BY 2
                           UNTIL WS-I > WS-SQRT OR RESULT = 0
                           COMPUTE WS-MOD = FUNCTION MOD(L-N, WS-I)
                           IF WS-MOD = 0 MOVE 0 TO RESULT END-IF
                       END-PERFORM
                   END-IF
               END-IF
           END-IF""",
    {"inputs": {"L-N": 17}, "expect": str(is_prime_py(17))},
    ws=["       01 WS-I PIC S9(9).", "       01 WS-MOD PIC S9(9).",
        "       01 WS-SQRT PIC S9(9)."]
))

# 4. Digit Sum
NUMERIC.append(custom(
    "DIGIT-SUM-1", "digit_sum", "math",
    [("L-N", "PIC S9(9)")],
    "PIC S9(9)",
    ["Return the sum of digits of n.",
     ">>> digit_sum(123)", "6"],
    """\
           MOVE L-N TO WS-N
           IF WS-N < 0 COMPUTE WS-N = WS-N * -1 END-IF
           MOVE 0 TO RESULT
           PERFORM UNTIL WS-N = 0
               COMPUTE WS-D = FUNCTION MOD(WS-N, 10)
               COMPUTE RESULT = RESULT + WS-D
               COMPUTE WS-N = WS-N / 10
           END-PERFORM""",
    {"inputs": {"L-N": 123}, "expect": str(digit_sum_py(123))},
    ws=["       01 WS-N PIC S9(9).", "       01 WS-D PIC S9(9)."]
))

# 5. Digit Count
NUMERIC.append(custom(
    "DIGIT-COUNT-1", "digit_count", "math",
    [("L-N", "PIC S9(9)")],
    "PIC S9(9)",
    ["Return the number of digits in n.",
     ">>> digit_count(12345)", "5"],
    """\
           MOVE L-N TO WS-N
           IF WS-N < 0 COMPUTE WS-N = WS-N * -1 END-IF
           IF WS-N = 0
               MOVE 1 TO RESULT
           ELSE
               MOVE 0 TO RESULT
               PERFORM UNTIL WS-N = 0
                   COMPUTE RESULT = RESULT + 1
                   COMPUTE WS-N = WS-N / 10
               END-PERFORM
           END-IF""",
    {"inputs": {"L-N": 12345}, "expect": str(digit_count_py(12345))},
    ws=["       01 WS-N PIC S9(9)."]
))

# 6. Reverse Number
expect_rev = reverse_number_py(12345)
NUMERIC.append(custom(
    "REVERSE-NUM-1", "reverse_number", "math",
    [("L-N", "PIC S9(9)")],
    "PIC S9(9)",
    ["Return the number with digits reversed.",
     ">>> reverse_number(12345)", str(expect_rev)],
    """\
           MOVE L-N TO WS-N
           MOVE 0 TO RESULT
           IF WS-N < 0 MOVE 1 TO WS-NEG ELSE MOVE 0 TO WS-NEG END-IF
           IF WS-N < 0 COMPUTE WS-N = WS-N * -1 END-IF
           PERFORM UNTIL WS-N = 0
               COMPUTE WS-D = FUNCTION MOD(WS-N, 10)
               COMPUTE RESULT = RESULT * 10 + WS-D
               COMPUTE WS-N = WS-N / 10
           END-PERFORM
           IF WS-NEG = 1 COMPUTE RESULT = RESULT * -1 END-IF""",
    {"inputs": {"L-N": 12345}, "expect": str(expect_rev)},
    ws=["       01 WS-N PIC S9(9).", "       01 WS-D PIC S9(9).",
        "       01 WS-NEG PIC 9."]
))

# 7. Is Palindrome Number (0/1)
NUMERIC.append(custom(
    "PALINDROME-NUM-1", "is_palindrome_number", "math",
    [("L-N", "PIC S9(9)")],
    "PIC 9",
    ["Return 1 if n is a palindrome number, else 0.",
     ">>> is_palindrome_number(121)", "1"],
    """\
           MOVE L-N TO WS-N
           IF WS-N < 0 COMPUTE WS-N = WS-N * -1 END-IF
           MOVE WS-N TO WS-ORIG
           MOVE 0 TO WS-REV
           PERFORM UNTIL WS-N = 0
               COMPUTE WS-D = FUNCTION MOD(WS-N, 10)
               COMPUTE WS-REV = WS-REV * 10 + WS-D
               COMPUTE WS-N = WS-N / 10
           END-PERFORM
           IF WS-REV = WS-ORIG
               MOVE 1 TO RESULT
           ELSE
               MOVE 0 TO RESULT
           END-IF""",
    {"inputs": {"L-N": 121}, "expect": str(is_palindrome_number_py(121))},
    ws=["       01 WS-N PIC S9(9).", "       01 WS-D PIC S9(9).",
        "       01 WS-ORIG PIC S9(9).", "       01 WS-REV PIC S9(9)."]
))

# 8. Factorial (capped a 20 per overflow)
NUMERIC.append(custom(
    "FACTORIAL-1", "factorial", "math",
    [("L-N", "PIC S9(9)")],
    "PIC S9(18)",
    ["Return n!.",
     ">>> factorial(5)", "120"],
    """\
           IF L-N < 0
               MOVE 0 TO RESULT
           ELSE
               MOVE 1 TO RESULT
               MOVE 2 TO WS-I
               PERFORM UNTIL WS-I > L-N
                   COMPUTE RESULT = RESULT * WS-I
                   COMPUTE WS-I = WS-I + 1
               END-PERFORM
           END-IF""",
    {"inputs": {"L-N": 5}, "expect": str(factorial_py(5))},
    ws=["       01 WS-I PIC S9(9)."]
))

# 9. Fibonacci Nth
NUMERIC.append(custom(
    "FIB-1", "fibonacci_nth", "math",
    [("L-N", "PIC S9(9)")],
    "PIC S9(18)",
    ["Return the n-th Fibonacci number.",
     ">>> fibonacci_nth(10)", "55"],
    """\
           IF L-N <= 0
               MOVE 0 TO RESULT
           ELSE
               IF L-N = 1
                   MOVE 1 TO RESULT
               ELSE
                   MOVE 0 TO WS-A
                   MOVE 1 TO WS-B
                   MOVE 2 TO WS-I
                   PERFORM UNTIL WS-I > L-N
                       COMPUTE WS-T = WS-A + WS-B
                       MOVE WS-B TO WS-A
                       MOVE WS-T TO WS-B
                       COMPUTE WS-I = WS-I + 1
                   END-PERFORM
                   MOVE WS-B TO RESULT
               END-IF
           END-IF""",
    {"inputs": {"L-N": 10}, "expect": str(fibonacci_nth_py(10))},
    ws=["       01 WS-A PIC S9(9).", "       01 WS-B PIC S9(9).",
        "       01 WS-T PIC S9(18).", "       01 WS-I PIC S9(9)."]
))

# 10. Power (base^exp)
NUMERIC.append(custom(
    "POWER-2", "power", "math",
    [("L-BASE", "PIC S9(9)"), ("L-EXP", "PIC S9(9)")],
    "PIC S9(18)",
    ["Return base raised to exp.",
     ">>> power(2, 8)", "256"],
    """\
           IF L-EXP < 0
               MOVE 0 TO RESULT
           ELSE
               MOVE 1 TO RESULT
               MOVE 0 TO WS-I
               PERFORM UNTIL WS-I >= L-EXP
                   COMPUTE RESULT = RESULT * L-BASE
                   COMPUTE WS-I = WS-I + 1
               END-PERFORM
           END-IF""",
    {"inputs": {"L-BASE": 2, "L-EXP": 8}, "expect": str(power_py(2, 8))},
    ws=["       01 WS-I PIC S9(9)."]
))

# 11. Count Divisors
NUMERIC.append(custom(
    "COUNT-DIVISORS-1", "count_divisors", "math",
    [("L-N", "PIC S9(9)")],
    "PIC S9(9)",
    ["Return the count of divisors of n.",
     ">>> count_divisors(12)", "6"],
    """\
           IF L-N = 0
               MOVE 0 TO RESULT
           ELSE
               MOVE L-N TO WS-N
               IF WS-N < 0 COMPUTE WS-N = WS-N * -1 END-IF
               MOVE 0 TO RESULT
               COMPUTE WS-SQRT = FUNCTION INTEGER(FUNCTION SQRT(WS-N))
               PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > WS-SQRT
                   COMPUTE WS-MOD = FUNCTION MOD(WS-N, WS-I)
                   IF WS-MOD = 0
                       COMPUTE WS-Q = WS-N / WS-I
                       IF WS-I = WS-Q
                           COMPUTE RESULT = RESULT + 1
                       ELSE
                           COMPUTE RESULT = RESULT + 2
                       END-IF
                   END-IF
               END-PERFORM
           END-IF""",
    {"inputs": {"L-N": 12}, "expect": str(count_divisors_py(12))},
    ws=["       01 WS-N PIC S9(9).", "       01 WS-I PIC S9(9).",
        "       01 WS-MOD PIC S9(9).", "       01 WS-SQRT PIC S9(9).",
        "       01 WS-Q PIC S9(9)."]
))

# 12. Sum Divisors
expect_sd = sum_divisors_py(12)
NUMERIC.append(custom(
    "SUM-DIVISORS-1", "sum_divisors", "math",
    [("L-N", "PIC S9(9)")],
    "PIC S9(9)",
    ["Return the sum of divisors of n.",
     ">>> sum_divisors(12)", str(expect_sd)],
    """\
           IF L-N = 0
               MOVE 0 TO RESULT
           ELSE
               MOVE L-N TO WS-N
               IF WS-N < 0 COMPUTE WS-N = WS-N * -1 END-IF
               MOVE 0 TO RESULT
               COMPUTE WS-SQRT = FUNCTION INTEGER(FUNCTION SQRT(WS-N))
               PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > WS-SQRT
                   COMPUTE WS-MOD = FUNCTION MOD(WS-N, WS-I)
                   IF WS-MOD = 0
                       COMPUTE RESULT = RESULT + WS-I
                       COMPUTE WS-Q = WS-N / WS-I
                       IF WS-I NOT = WS-Q
                           COMPUTE RESULT = RESULT + WS-Q
                       END-IF
                   END-IF
               END-PERFORM
           END-IF""",
    {"inputs": {"L-N": 12}, "expect": str(expect_sd)},
    ws=["       01 WS-N PIC S9(9).", "       01 WS-I PIC S9(9).",
        "       01 WS-MOD PIC S9(9).", "       01 WS-SQRT PIC S9(9).",
        "       01 WS-Q PIC S9(9)."]
))

# 13. Is Perfect Number (0/1)
NUMERIC.append(custom(
    "PERFECT-1", "is_perfect_number", "math",
    [("L-N", "PIC S9(9)")],
    "PIC 9",
    ["Return 1 if n is a perfect number, else 0.",
     ">>> is_perfect_number(6)", "1"],
    """\
           IF L-N <= 1
               MOVE 0 TO RESULT
           ELSE
               MOVE L-N TO WS-N
               MOVE 0 TO WS-SUM
               COMPUTE WS-SQRT = FUNCTION INTEGER(FUNCTION SQRT(WS-N))
               PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > WS-SQRT
                   COMPUTE WS-MOD = FUNCTION MOD(WS-N, WS-I)
                   IF WS-MOD = 0
                       COMPUTE WS-SUM = WS-SUM + WS-I
                       COMPUTE WS-Q = WS-N / WS-I
                       IF WS-I NOT = WS-Q
                           COMPUTE WS-SUM = WS-SUM + WS-Q
                       END-IF
                   END-IF
               END-PERFORM
               COMPUTE WS-SUM = WS-SUM - WS-N
               IF WS-SUM = WS-N
                   MOVE 1 TO RESULT
               ELSE
                   MOVE 0 TO RESULT
               END-IF
           END-IF""",
    {"inputs": {"L-N": 6}, "expect": str(is_perfect_number_py(6))},
    ws=["       01 WS-N PIC S9(9).", "       01 WS-I PIC S9(9).",
        "       01 WS-MOD PIC S9(9).", "       01 WS-SQRT PIC S9(9).",
        "       01 WS-Q PIC S9(9).", "       01 WS-SUM PIC S9(9)."]
))

# 14. N-th Triangular
NUMERIC.append(custom(
    "TRIANGULAR-1", "nth_triangular", "math",
    [("L-N", "PIC S9(9)")],
    "PIC S9(9)",
    ["Return the n-th triangular number.",
     ">>> nth_triangular(5)", "15"],
    """\
           IF L-N < 1
               MOVE 0 TO RESULT
           ELSE
               COMPUTE RESULT = L-N * (L-N + 1) / 2
           END-IF""",
    {"inputs": {"L-N": 5}, "expect": str(nth_triangular_py(5))},
    ws=[]
))

# 15. Collatz Steps
NUMERIC.append(custom(
    "COLLATZ-1", "collatz_steps", "math",
    [("L-N", "PIC S9(9)")],
    "PIC S9(9)",
    ["Return the number of Collatz steps to reach 1.",
     ">>> collatz_steps(5)", "5"],
    """\
           IF L-N <= 0
               MOVE 0 TO RESULT
           ELSE
               MOVE L-N TO WS-N
               MOVE 0 TO RESULT
               PERFORM UNTIL WS-N = 1
                   IF FUNCTION MOD(WS-N, 2) = 0
                       COMPUTE WS-N = WS-N / 2
                   ELSE
                       COMPUTE WS-N = 3 * WS-N + 1
                   END-IF
                   COMPUTE RESULT = RESULT + 1
               END-PERFORM
           END-IF""",
    {"inputs": {"L-N": 5}, "expect": str(collatz_steps_py(5))},
    ws=["       01 WS-N PIC S9(9)."]
))

# 16. Digital Root
NUMERIC.append(custom(
    "DIGITAL-ROOT-1", "digital_root", "math",
    [("L-N", "PIC S9(9)")],
    "PIC 9",
    ["Return the digital root of n.",
     ">>> digital_root(38)", "2"],
    """\
           MOVE L-N TO WS-N
           IF WS-N < 0 COMPUTE WS-N = WS-N * -1 END-IF
           PERFORM UNTIL WS-N < 10
               MOVE 0 TO WS-SUM
               PERFORM UNTIL WS-N = 0
                   COMPUTE WS-D = FUNCTION MOD(WS-N, 10)
                   COMPUTE WS-SUM = WS-SUM + WS-D
                   COMPUTE WS-N = WS-N / 10
               END-PERFORM
               MOVE WS-SUM TO WS-N
           END-PERFORM
           MOVE WS-N TO RESULT""",
    {"inputs": {"L-N": 38}, "expect": str(digital_root_py(38))},
    ws=["       01 WS-N PIC S9(9).", "       01 WS-D PIC S9(9).",
        "       01 WS-SUM PIC S9(9)."]
))

# 17. Count Set Bits
NUMERIC.append(custom(
    "COUNT-BITS-1", "count_set_bits", "math",
    [("L-N", "PIC S9(9)")],
    "PIC S9(9)",
    ["Return the count of set bits in binary rep of n.",
     ">>> count_set_bits(7)", "3"],
    """\
           IF L-N <= 0
               MOVE 0 TO RESULT
           ELSE
               MOVE L-N TO WS-N
               MOVE 0 TO RESULT
               PERFORM UNTIL WS-N = 0
                   COMPUTE WS-MOD = FUNCTION MOD(WS-N, 2)
                   IF WS-MOD = 1
                       COMPUTE RESULT = RESULT + 1
                   END-IF
                   COMPUTE WS-N = WS-N / 2
               END-PERFORM
           END-IF""",
    {"inputs": {"L-N": 7}, "expect": str(count_set_bits_py(7))},
    ws=["       01 WS-N PIC S9(9).", "       01 WS-MOD PIC 9."]
))

# 18. Is Power of Two (0/1): check se n > 0 e n & (n-1) == 0
NUMERIC.append(custom(
    "POWER-OF-TWO-1", "is_power_of_two", "math",
    [("L-N", "PIC S9(9)")],
    "PIC 9",
    ["Return 1 if n is a power of 2, else 0.",
     ">>> is_power_of_two(16)", "1"],
    """\
           IF L-N <= 0
               MOVE 0 TO RESULT
           ELSE
               MOVE L-N TO WS-TEST
               MOVE 1 TO RESULT
               PERFORM UNTIL WS-TEST = 1
                   COMPUTE WS-MOD = FUNCTION MOD(WS-TEST, 2)
                   IF WS-MOD NOT = 0
                       MOVE 0 TO RESULT
                       MOVE 1 TO WS-TEST
                   ELSE
                       COMPUTE WS-TEST = WS-TEST / 2
                   END-IF
               END-PERFORM
           END-IF""",
    {"inputs": {"L-N": 16}, "expect": str(is_power_of_two_py(16))},
    ws=["       01 WS-MOD PIC 9.", "       01 WS-TEST PIC S9(9)."]
))

# 19. Floor Square Root
NUMERIC.append(custom(
    "FLOOR-SQRT-1", "floor_sqrt", "math",
    [("L-N", "PIC S9(9)")],
    "PIC S9(9)",
    ["Return the floor of sqrt(n).",
     ">>> floor_sqrt(17)", "4"],
    """\
           IF L-N < 0
               MOVE 0 TO RESULT
           ELSE
               IF L-N = 0
                   MOVE 0 TO RESULT
               ELSE
                   COMPUTE RESULT = FUNCTION INTEGER(FUNCTION SQRT(L-N))
               END-IF
           END-IF""",
    {"inputs": {"L-N": 17}, "expect": str(floor_sqrt_py(17))},
    ws=[]
))

# 20. Sum Even Digits
NUMERIC.append(custom(
    "SUM-EVEN-DIGITS-1", "sum_even_digits", "math",
    [("L-N", "PIC S9(9)")],
    "PIC S9(9)",
    ["Return the sum of even digits in n.",
     ">>> sum_even_digits(2468)", "20"],
    """\
           MOVE L-N TO WS-N
           IF WS-N < 0 COMPUTE WS-N = WS-N * -1 END-IF
           MOVE 0 TO RESULT
           PERFORM UNTIL WS-N = 0
               COMPUTE WS-D = FUNCTION MOD(WS-N, 10)
               IF FUNCTION MOD(WS-D, 2) = 0
                   COMPUTE RESULT = RESULT + WS-D
               END-IF
               COMPUTE WS-N = WS-N / 10
           END-PERFORM""",
    {"inputs": {"L-N": 2468}, "expect": str(sum_even_digits_py(2468))},
    ws=["       01 WS-N PIC S9(9).", "       01 WS-D PIC S9(9)."]
))

# 21. Max Digit
NUMERIC.append(custom(
    "MAX-DIGIT-1", "max_digit", "math",
    [("L-N", "PIC S9(9)")],
    "PIC 9",
    ["Return the largest digit in n.",
     ">>> max_digit(53241)", "5"],
    """\
           MOVE L-N TO WS-N
           IF WS-N < 0 COMPUTE WS-N = WS-N * -1 END-IF
           MOVE 0 TO RESULT
           PERFORM UNTIL WS-N = 0
               COMPUTE WS-D = FUNCTION MOD(WS-N, 10)
               IF WS-D > RESULT MOVE WS-D TO RESULT END-IF
               COMPUTE WS-N = WS-N / 10
           END-PERFORM""",
    {"inputs": {"L-N": 53241}, "expect": str(max_digit_py(53241))},
    ws=["       01 WS-N PIC S9(9).", "       01 WS-D PIC 9."]
))

# 22. Min Digit
NUMERIC.append(custom(
    "MIN-DIGIT-1", "min_digit", "math",
    [("L-N", "PIC S9(9)")],
    "PIC 9",
    ["Return the smallest digit in n.",
     ">>> min_digit(53241)", "1"],
    """\
           MOVE L-N TO WS-N
           IF WS-N < 0 COMPUTE WS-N = WS-N * -1 END-IF
           MOVE 9 TO RESULT
           PERFORM UNTIL WS-N = 0
               COMPUTE WS-D = FUNCTION MOD(WS-N, 10)
               IF WS-D < RESULT MOVE WS-D TO RESULT END-IF
               COMPUTE WS-N = WS-N / 10
           END-PERFORM""",
    {"inputs": {"L-N": 53241}, "expect": str(min_digit_py(53241))},
    ws=["       01 WS-N PIC S9(9).", "       01 WS-D PIC 9."]
))

# 23. Is Armstrong Number (0/1)
NUMERIC.append(custom(
    "ARMSTRONG-1", "is_armstrong", "math",
    [("L-N", "PIC S9(9)")],
    "PIC 9",
    ["Return 1 if n is an Armstrong number, else 0.",
     ">>> is_armstrong(153)", "1"],
    """\
           IF L-N < 0
               MOVE 0 TO RESULT
           ELSE
               MOVE L-N TO WS-N
               MOVE WS-N TO WS-ORIG
               MOVE 0 TO WS-K
               PERFORM UNTIL WS-N = 0
                   COMPUTE WS-K = WS-K + 1
                   COMPUTE WS-N = WS-N / 10
               END-PERFORM
               MOVE WS-ORIG TO WS-N
               MOVE 0 TO WS-SUM
               PERFORM UNTIL WS-N = 0
                   COMPUTE WS-D = FUNCTION MOD(WS-N, 10)
                   COMPUTE WS-P = 1
                   PERFORM WS-K TIMES
                       COMPUTE WS-P = WS-P * WS-D
                   END-PERFORM
                   COMPUTE WS-SUM = WS-SUM + WS-P
                   COMPUTE WS-N = WS-N / 10
               END-PERFORM
               IF WS-SUM = WS-ORIG
                   MOVE 1 TO RESULT
               ELSE
                   MOVE 0 TO RESULT
               END-IF
           END-IF""",
    {"inputs": {"L-N": 153}, "expect": str(is_armstrong_py(153))},
    ws=["       01 WS-N PIC S9(9).", "       01 WS-ORIG PIC S9(9).",
        "       01 WS-D PIC 9.", "       01 WS-K PIC 9.",
        "       01 WS-P PIC S9(9).", "       01 WS-SUM PIC S9(9)."]
))

# 24. Sum Range (a + (a+1) + ... + b)
NUMERIC.append(custom(
    "SUM-RANGE-2", "sum_range", "math",
    [("L-A", "PIC S9(9)"), ("L-B", "PIC S9(9)")],
    "PIC S9(18)",
    ["Return the sum from a to b inclusive.",
     ">>> sum_range(1, 5)", "15"],
    """\
           MOVE L-A TO WS-A
           MOVE L-B TO WS-B
           IF WS-A > WS-B
               MOVE WS-A TO WS-T
               MOVE WS-B TO WS-A
               MOVE WS-T TO WS-B
           END-IF
           MOVE 0 TO RESULT
           PERFORM VARYING WS-I FROM WS-A BY 1 UNTIL WS-I > WS-B
               COMPUTE RESULT = RESULT + WS-I
           END-PERFORM""",
    {"inputs": {"L-A": 1, "L-B": 5}, "expect": str(sum_range_py(1, 5))},
    ws=["       01 WS-A PIC S9(9).", "       01 WS-B PIC S9(9).",
        "       01 WS-T PIC S9(9).", "       01 WS-I PIC S9(9)."]
))

# 25. Absolute Difference
NUMERIC.append(custom(
    "ABS-DIFF-2", "abs_diff", "math",
    [("L-A", "PIC S9(9)"), ("L-B", "PIC S9(9)")],
    "PIC S9(9)",
    ["Return the absolute difference of a and b.",
     ">>> abs_diff(-5, 3)", "8"],
    """\
           MOVE L-A TO WS-A
           MOVE L-B TO WS-B
           IF WS-A > WS-B
               COMPUTE RESULT = WS-A - WS-B
           ELSE
               COMPUTE RESULT = WS-B - WS-A
           END-IF""",
    {"inputs": {"L-A": -5, "L-B": 3}, "expect": str(abs_diff_py(-5, 3))},
    ws=["       01 WS-A PIC S9(9).", "       01 WS-B PIC S9(9)."]
))

# 26. Modulo (safe divide by zero)
NUMERIC.append(custom(
    "MOD-2", "mod_safe", "math",
    [("L-A", "PIC S9(9)"), ("L-B", "PIC S9(9)")],
    "PIC S9(9)",
    ["Return a mod b (0 if b is 0).",
     ">>> mod(17, 5)", "2"],
    """\
           IF L-B = 0
               MOVE 0 TO RESULT
           ELSE
               COMPUTE WS-A = FUNCTION ABS(L-A)
               COMPUTE WS-B = FUNCTION ABS(L-B)
               COMPUTE RESULT = FUNCTION MOD(WS-A, WS-B)
           END-IF""",
    {"inputs": {"L-A": 17, "L-B": 5}, "expect": str(mod_py(17, 5))},
    ws=["       01 WS-A PIC S9(9).", "       01 WS-B PIC S9(9)."]
))

# 27. N-th Square
NUMERIC.append(custom(
    "SQUARE-1", "nth_square", "math",
    [("L-N", "PIC S9(9)")],
    "PIC S9(18)",
    ["Return n squared.",
     ">>> nth_square(7)", "49"],
    """\
           IF L-N < 1
               MOVE 0 TO RESULT
           ELSE
               COMPUTE RESULT = L-N * L-N
           END-IF""",
    {"inputs": {"L-N": 7}, "expect": str(nth_square_py(7))},
    ws=[]
))

# 28. Is Even (0/1)
NUMERIC.append(custom(
    "IS-EVEN-1", "is_even", "math",
    [("L-N", "PIC S9(9)")],
    "PIC 9",
    ["Return 1 if n is even, else 0.",
     ">>> is_even(4)", "1"],
    """\
           COMPUTE WS-MOD = FUNCTION MOD(L-N, 2)
           IF WS-MOD = 0
               MOVE 1 TO RESULT
           ELSE
               MOVE 0 TO RESULT
           END-IF""",
    {"inputs": {"L-N": 4}, "expect": str(is_even_py(4))},
    ws=["       01 WS-MOD PIC 9."]
))

# 29. Is Odd (0/1)
NUMERIC.append(custom(
    "IS-ODD-1", "is_odd", "math",
    [("L-N", "PIC S9(9)")],
    "PIC 9",
    ["Return 1 if n is odd, else 0.",
     ">>> is_odd(3)", "1"],
    """\
           COMPUTE WS-MOD = FUNCTION MOD(L-N, 2)
           IF WS-MOD NOT = 0
               MOVE 1 TO RESULT
           ELSE
               MOVE 0 TO RESULT
           END-IF""",
    {"inputs": {"L-N": 3}, "expect": str(is_odd_py(3))},
    ws=["       01 WS-MOD PIC 9."]
))

# 30. Count Primes Below N
expect_cp = count_primes_below_py(20)
NUMERIC.append(custom(
    "COUNT-PRIMES-1", "count_primes_below", "math",
    [("L-N", "PIC S9(9)")],
    "PIC S9(9)",
    ["Return the count of primes < n.",
     ">>> count_primes_below(20)", str(expect_cp)],
    """\
           IF L-N <= 2
               MOVE 0 TO RESULT
           ELSE
               MOVE 1 TO RESULT
               PERFORM VARYING WS-I FROM 3 BY 2 UNTIL WS-I >= L-N
                   MOVE 1 TO WS-PRIM
                   COMPUTE WS-SQRT = FUNCTION INTEGER(
                       FUNCTION SQRT(WS-I))
                   PERFORM VARYING WS-J FROM 2 BY 1
                       UNTIL WS-J > WS-SQRT OR WS-PRIM = 0
                       COMPUTE WS-MOD = FUNCTION MOD(WS-I, WS-J)
                       IF WS-MOD = 0 MOVE 0 TO WS-PRIM END-IF
                   END-PERFORM
                   IF WS-PRIM = 1 COMPUTE RESULT = RESULT + 1 END-IF
               END-PERFORM
           END-IF""",
    {"inputs": {"L-N": 20}, "expect": str(expect_cp)},
    ws=["       01 WS-I PIC S9(9).", "       01 WS-J PIC S9(9).",
        "       01 WS-MOD PIC S9(9).", "       01 WS-SQRT PIC S9(9).",
        "       01 WS-PRIM PIC 9."]
))

# ============================================================================
# BATCH 1: STRING-TO-NUMBER CONVERSIONS (31-50: ~20 archetipi)
# ============================================================================

# Helper: Python reference for string-to-int conversions
def str_to_int_py(s: str) -> int:
    """Parse string to integer, return 0 if invalid."""
    s = s.strip()
    if not s:
        return 0
    try:
        return int(s)
    except ValueError:
        return 0

def count_numeric_chars_py(s: str) -> int:
    """Count how many characters are digits."""
    return sum(1 for c in s if c.isdigit())

def first_digit_value_py(s: str) -> int:
    """Return numeric value of first digit, or -1 if none."""
    for c in s:
        if c.isdigit():
            return int(c)
    return -1

def last_digit_value_py(s: str) -> int:
    """Return numeric value of last digit, or -1 if none."""
    for c in reversed(s):
        if c.isdigit():
            return int(c)
    return -1

# 31. String to Integer
NUMERIC.append(custom(
    "STR2INT-1", "str_to_int", "conversion",
    [("L-TEXT", "PIC X(20)")],
    "PIC S9(9)",
    ["Convert string to integer, return 0 if invalid.",
     ">>> str_to_int('123')", "123"],
    """\
           MOVE 0 TO RESULT
           MOVE SPACES TO WS-TRIMMED
           MOVE FUNCTION TRIM(L-TEXT) TO WS-TRIMMED
           IF WS-TRIMMED NOT = SPACES
               MOVE FUNCTION NUMVAL(WS-TRIMMED) TO RESULT
           END-IF""",
    {"inputs": {"L-TEXT": "123"}, "expect": str(str_to_int_py("123"))},
    ws=["       01 WS-TRIMMED PIC X(20)."]
))

# 32. String to Integer (negative)
NUMERIC.append(custom(
    "STR2INT-NEG-1", "str_to_int_neg", "conversion",
    [("L-TEXT", "PIC X(20)")],
    "PIC S9(9)",
    ["Convert string to integer (handles negatives).",
     ">>> str_to_int_neg('-45')", "-45"],
    """\
           MOVE 0 TO RESULT
           MOVE SPACES TO WS-TRIMMED
           MOVE FUNCTION TRIM(L-TEXT) TO WS-TRIMMED
           IF WS-TRIMMED NOT = SPACES
               MOVE FUNCTION NUMVAL(WS-TRIMMED) TO RESULT
           END-IF""",
    {"inputs": {"L-TEXT": "-45"}, "expect": str(str_to_int_py("-45"))},
    ws=["       01 WS-TRIMMED PIC X(20)."]
))

# 33. Count Numeric Characters in String
NUMERIC.append(custom(
    "COUNT-DIGITS-STR-1", "count_numeric_chars", "conversion",
    [("L-TEXT", "PIC X(30)")],
    "PIC 9(4)",
    ["Count how many characters are digits.",
     ">>> count_numeric_chars('ab12c34')", "4"],
    """\
           MOVE 0 TO RESULT
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 30
               MOVE L-TEXT(WS-I:1) TO WS-CH
               IF WS-CH >= "0" AND WS-CH <= "9"
                   COMPUTE RESULT = RESULT + 1
               END-IF
           END-PERFORM""",
    {"inputs": {"L-TEXT": "ab12c34"}, "expect": str(count_numeric_chars_py("ab12c34"))},
    ws=["       01 WS-I  PIC 9(4).", "       01 WS-CH PIC X."]
))

# 34. First Digit Value in String
NUMERIC.append(custom(
    "FIRST-DIGIT-VAL-1", "first_digit_value", "conversion",
    [("L-TEXT", "PIC X(30)")],
    "PIC S9(2)",
    ["Return numeric value of first digit, or -1 if none.",
     ">>> first_digit_value('ab5cd')", "5"],
    """\
           MOVE -1 TO RESULT
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 30
               MOVE L-TEXT(WS-I:1) TO WS-CH
               IF WS-CH >= "0" AND WS-CH <= "9"
                   COMPUTE RESULT =
                       FUNCTION ORD(WS-CH) - FUNCTION ORD("0")
                   EXIT PERFORM
               END-IF
           END-PERFORM""",
    {"inputs": {"L-TEXT": "ab5cd"}, "expect": str(first_digit_value_py("ab5cd"))},
    ws=["       01 WS-I  PIC 9(4).", "       01 WS-CH PIC X."]
))

# 35. Last Digit Value in String
NUMERIC.append(custom(
    "LAST-DIGIT-VAL-1", "last_digit_value", "conversion",
    [("L-TEXT", "PIC X(30)")],
    "PIC S9(2)",
    ["Return numeric value of last digit, or -1 if none.",
     ">>> last_digit_value('ab3cd7')", "7"],
    """\
           MOVE -1 TO RESULT
           PERFORM VARYING WS-I FROM 30 BY -1 UNTIL WS-I < 1
               MOVE L-TEXT(WS-I:1) TO WS-CH
               IF WS-CH >= "0" AND WS-CH <= "9"
                   COMPUTE RESULT =
                       FUNCTION ORD(WS-CH) - FUNCTION ORD("0")
                   EXIT PERFORM
               END-IF
           END-PERFORM""",
    {"inputs": {"L-TEXT": "ab3cd7"}, "expect": str(last_digit_value_py("ab3cd7"))},
    ws=["       01 WS-I  PIC 9(4).", "       01 WS-CH PIC X."]
))

# 36. Hex String to Decimal (simple: 0x prefixed hex up to 255)
def hex_to_dec_py(s: str) -> int:
    """Convert hex string (0x prefix) to decimal."""
    s = s.strip().lower()
    if s.startswith("0x"):
        try:
            return int(s, 16)
        except ValueError:
            return 0
    return 0

NUMERIC.append(custom(
    "HEX2DEC-1", "hex_to_dec", "conversion",
    [("L-HEX", "PIC X(10)")],
    "PIC 9(3)",
    ["Convert hex string (0x prefix) to decimal.",
     ">>> hex_to_dec('0x1F')", "31"],
    """\
           MOVE 0 TO RESULT
           IF L-HEX(1:2) = "0x" OR L-HEX(1:2) = "0X"
               MOVE 1 TO WS-BASE
               PERFORM VARYING WS-I FROM 10 BY -1 UNTIL WS-I < 3
                   MOVE L-HEX(WS-I:1) TO WS-CH
                   IF WS-CH >= "0" AND WS-CH <= "9"
                       COMPUTE WS-V =
                           FUNCTION ORD(WS-CH) - FUNCTION ORD("0")
                       COMPUTE RESULT = RESULT + (WS-V * WS-BASE)
                       COMPUTE WS-BASE = WS-BASE * 16
                   ELSE IF WS-CH >= "a" AND WS-CH <= "f"
                       COMPUTE WS-V =
                           FUNCTION ORD(WS-CH) - FUNCTION ORD("a") + 10
                       COMPUTE RESULT = RESULT + (WS-V * WS-BASE)
                       COMPUTE WS-BASE = WS-BASE * 16
                   ELSE IF WS-CH >= "A" AND WS-CH <= "F"
                       COMPUTE WS-V =
                           FUNCTION ORD(WS-CH) - FUNCTION ORD("A") + 10
                       COMPUTE RESULT = RESULT + (WS-V * WS-BASE)
                       COMPUTE WS-BASE = WS-BASE * 16
                   END-IF
                   END-IF
                   END-IF
               END-PERFORM
           END-IF""",
    {"inputs": {"L-HEX": "0x1F"}, "expect": str(hex_to_dec_py("0x1F"))},
    ws=["       01 WS-I    PIC 9(4).", "       01 WS-CH   PIC X.",
        "       01 WS-V    PIC 9(2).", "       01 WS-BASE PIC 9(4)."]
))

# 37. Sum of digit values in string
def sum_digit_values_py(s: str) -> int:
    """Sum the numeric values of all digit characters."""
    return sum(int(c) for c in s if c.isdigit())

NUMERIC.append(custom(
    "SUM-DIGIT-VALS-1", "sum_digit_values", "conversion",
    [("L-TEXT", "PIC X(30)")],
    "PIC 9(5)",
    ["Sum the numeric values of all digits in string.",
     ">>> sum_digit_values('a1b2c3')", "6"],
    """\
           MOVE 0 TO RESULT
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 30
               MOVE L-TEXT(WS-I:1) TO WS-CH
               IF WS-CH >= "0" AND WS-CH <= "9"
                   COMPUTE WS-V =
                       FUNCTION ORD(WS-CH) - FUNCTION ORD("0")
                   COMPUTE RESULT = RESULT + WS-V
               END-IF
           END-PERFORM""",
    {"inputs": {"L-TEXT": "a1b2c3"}, "expect": str(sum_digit_values_py("a1b2c3"))},
    ws=["       01 WS-I  PIC 9(4).", "       01 WS-CH PIC X.",
        "       01 WS-V  PIC 9(2)."]
))

# 38. Product of digit values (capped at 32-bit)
def product_digit_values_py(s: str) -> int:
    """Product of numeric values of all digits."""
    result = 1
    for c in s:
        if c.isdigit():
            result *= int(c)
    return result

NUMERIC.append(custom(
    "PROD-DIGIT-VALS-1", "product_digit_values", "conversion",
    [("L-TEXT", "PIC X(20)")],
    "PIC 9(9)",
    ["Product of numeric values of all digits.",
     ">>> product_digit_values('2a3b4')", "24"],
    """\
           MOVE 1 TO RESULT
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 20
               MOVE L-TEXT(WS-I:1) TO WS-CH
               IF WS-CH >= "0" AND WS-CH <= "9"
                   COMPUTE WS-V =
                       FUNCTION ORD(WS-CH) - FUNCTION ORD("0")
                   COMPUTE RESULT = RESULT * WS-V
               END-IF
           END-PERFORM""",
    {"inputs": {"L-TEXT": "2a3b4"}, "expect": str(product_digit_values_py("2a3b4"))},
    ws=["       01 WS-I  PIC 9(4).", "       01 WS-CH PIC X.",
        "       01 WS-V  PIC 9(2)."]
))

# 39. Extract integer after a delimiter
def extract_after_delim_py(s: str, delim: str) -> int:
    """Extract first integer after delimiter, 0 if none."""
    if delim not in s:
        return 0
    parts = s.split(delim, 1)
    if len(parts) < 2:
        return 0
    # Find first number in second part
    result = ""
    for c in parts[1]:
        if c.isdigit():
            result += c
        elif result:
            break
    return int(result) if result else 0

NUMERIC.append(custom(
    "EXTRACT-AFTER-1", "extract_after_delim", "conversion",
    [("L-TEXT", "PIC X(30)"), ("L-DELIM", "PIC X")],
    "PIC S9(9)",
    ["Extract integer after delimiter.",
     ">>> extract_after_delim('foo:123bar', ':')", "123"],
    """\
           MOVE 0 TO RESULT
           MOVE 0 TO WS-FOUND
           MOVE 0 TO WS-NUM
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 30
               IF WS-FOUND = 0
                   IF L-TEXT(WS-I:1) = L-DELIM
                       MOVE 1 TO WS-FOUND
                   END-IF
               ELSE
                   MOVE L-TEXT(WS-I:1) TO WS-CH
                   IF WS-CH >= "0" AND WS-CH <= "9"
                       COMPUTE WS-V =
                           FUNCTION ORD(WS-CH) - FUNCTION ORD("0")
                       COMPUTE WS-NUM = WS-NUM * 10 + WS-V
                       MOVE 1 TO WS-HAS-NUM
                   ELSE
                       IF WS-HAS-NUM = 1
                           EXIT PERFORM
                       END-IF
                   END-IF
               END-IF
           END-PERFORM
           MOVE WS-NUM TO RESULT""",
    {"inputs": {"L-TEXT": "foo:123bar", "L-DELIM": ":"}, "expect": str(extract_after_delim_py("foo:123bar", ":"))},
    ws=["       01 WS-I       PIC 9(4).", "       01 WS-FOUND   PIC 9.",
        "       01 WS-NUM    PIC 9(9).", "       01 WS-CH     PIC X.",
        "       01 WS-V      PIC 9(2).", "       01 WS-HAS-NUM PIC 9."]
))

# 40. Extract integer before a delimiter
def extract_before_delim_py(s: str, delim: str) -> int:
    """Extract integer before first delimiter."""
    if delim not in s:
        # Try to parse whole string
        result = ""
        for c in s:
            if c.isdigit():
                result += c
            elif result:
                break
        return int(result) if result else 0
    parts = s.split(delim, 1)
    result = ""
    for c in parts[0]:
        if c.isdigit():
            result += c
        elif result:
            break
    return int(result) if result else 0

NUMERIC.append(custom(
    "EXTRACT-BEFORE-1", "extract_before_delim", "conversion",
    [("L-TEXT", "PIC X(30)"), ("L-DELIM", "PIC X")],
    "PIC S9(9)",
    ["Extract integer before delimiter.",
     ">>> extract_before_delim('456:foo', ':')", "456"],
    """\
           MOVE 0 TO RESULT
           MOVE 0 TO WS-NUM
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 30
               MOVE L-TEXT(WS-I:1) TO WS-CH
               IF WS-CH = L-DELIM
                   EXIT PERFORM
               END-IF
               IF WS-CH >= "0" AND WS-CH <= "9"
                   COMPUTE WS-V =
                       FUNCTION ORD(WS-CH) - FUNCTION ORD("0")
                   COMPUTE WS-NUM = WS-NUM * 10 + WS-V
                   MOVE 1 TO WS-HAS-NUM
               ELSE
                   IF WS-HAS-NUM = 1
                       EXIT PERFORM
                   END-IF
               END-IF
           END-PERFORM
           MOVE WS-NUM TO RESULT""",
    {"inputs": {"L-TEXT": "456:foo", "L-DELIM": ":"}, "expect": str(extract_before_delim_py("456:foo", ":"))},
    ws=["       01 WS-I       PIC 9(4).", "       01 WS-NUM    PIC 9(9).",
        "       01 WS-CH     PIC X.", "       01 WS-V      PIC 9(2).",
        "       01 WS-HAS-NUM PIC 9."]
))

# 41. Length of trimmed string
def trimmed_len_py(s: str) -> int:
    """Return length of string after trimming trailing spaces."""
    return len(s.rstrip())

NUMERIC.append(custom(
    "TRIM-LEN-1", "trimmed_len", "conversion",
    [("L-TEXT", "PIC X(50)")],
    "PIC 9(4)",
    ["Return length of string after trimming trailing spaces.",
     ">>> trimmed_len('hello   ')", "5"],
    """\
           MOVE 0 TO RESULT
           PERFORM VARYING WS-I FROM 50 BY -1 UNTIL WS-I < 1
               IF L-TEXT(WS-I:1) NOT = SPACE
                   MOVE WS-I TO RESULT
                   EXIT PERFORM
               END-IF
           END-PERFORM""",
    {"inputs": {"L-TEXT": "hello"}, "expect": str(trimmed_len_py("hello"))},
    ws=["       01 WS-I PIC 9(4)."]
))

# 42. Count spaces in string
def count_spaces_py(s: str) -> int:
    """Count space characters (in trimmed portion)."""
    s_trimmed = s.rstrip()
    return s_trimmed.count(' ')

NUMERIC.append(custom(
    "COUNT-SPACES-1", "count_spaces", "conversion",
    [("L-TEXT", "PIC X(50)")],
    "PIC 9(4)",
    ["Count space characters in trimmed string.",
     ">>> count_spaces('a b c  d')", "3"],
    """\
           MOVE 0 TO RESULT
           MOVE 50 TO WS-LEN
           PERFORM UNTIL WS-LEN = 0
               IF L-TEXT(WS-LEN:1) NOT = SPACE
                   EXIT PERFORM
               END-IF
               SUBTRACT 1 FROM WS-LEN
           END-PERFORM
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > WS-LEN
               IF L-TEXT(WS-I:1) = SPACE
                   COMPUTE RESULT = RESULT + 1
               END-IF
           END-PERFORM""",
    {"inputs": {"L-TEXT": "a b c  d"}, "expect": str(count_spaces_py("a b c  d"))},
    ws=["       01 WS-I   PIC 9(4).", "       01 WS-LEN PIC 9(4)."]
))

# ============================================================================
# BATCH 2: PURE NUMERIC ADVANCED (43-52: ~10 archetipi)
# ============================================================================

# 43. Harshad Number (divisible by sum of digits)
def is_harshad_py(n: int) -> int:
    """Return 1 if n is divisible by digit sum, else 0."""
    if n <= 0:
        return 0
    ds = digit_sum_py(n)
    return 1 if n % ds == 0 else 0

NUMERIC.append(custom(
    "HARSHAD-1", "is_harshad", "math",
    [("L-N", "PIC S9(9)")],
    "PIC 9",
    ["Return 1 if n is Harshad (divisible by digit sum).",
     ">>> is_harshad(18)", "1"],
    """\
           IF L-N <= 0
               MOVE 0 TO RESULT
           ELSE
               MOVE L-N TO WS-N
               MOVE 0 TO WS-DS
               PERFORM UNTIL WS-N = 0
                   COMPUTE WS-D = FUNCTION MOD(WS-N, 10)
                   COMPUTE WS-DS = WS-DS + WS-D
                   COMPUTE WS-N = WS-N / 10
               END-PERFORM
               IF WS-DS > 0
                   COMPUTE WS-MOD = FUNCTION MOD(L-N, WS-DS)
                   IF WS-MOD = 0
                       MOVE 1 TO RESULT
                   ELSE
                       MOVE 0 TO RESULT
                   END-IF
               ELSE
                   MOVE 0 TO RESULT
               END-IF
           END-IF""",
    {"inputs": {"L-N": 18}, "expect": str(is_harshad_py(18))},
    ws=["       01 WS-N  PIC S9(9).", "       01 WS-D  PIC S9(9).",
        "       01 WS-DS PIC S9(9).", "       01 WS-MOD PIC S9(9)."]
))

# 44. Narcissistic number (Armstrong variant)
NUMERIC.append(custom(
    "NARCISSISTIC-1", "is_narcissistic", "math",
    [("L-N", "PIC S9(9)")],
    "PIC 9",
    ["Return 1 if n is narcissistic (sum(d^k)==n).",
     ">>> is_narcissistic(153)", "1"],
    """\
           IF L-N < 0
               MOVE 0 TO RESULT
           ELSE
               MOVE L-N TO WS-N
               MOVE WS-N TO WS-ORIG
               MOVE 0 TO WS-K
               PERFORM UNTIL WS-N = 0
                   COMPUTE WS-K = WS-K + 1
                   COMPUTE WS-N = WS-N / 10
               END-PERFORM
               MOVE WS-ORIG TO WS-N
               MOVE 0 TO WS-SUM
               PERFORM UNTIL WS-N = 0
                   COMPUTE WS-D = FUNCTION MOD(WS-N, 10)
                   COMPUTE WS-P = 1
                   PERFORM WS-K TIMES
                       COMPUTE WS-P = WS-P * WS-D
                   END-PERFORM
                   COMPUTE WS-SUM = WS-SUM + WS-P
                   COMPUTE WS-N = WS-N / 10
               END-PERFORM
               IF WS-SUM = WS-ORIG
                   MOVE 1 TO RESULT
               ELSE
                   MOVE 0 TO RESULT
               END-IF
           END-IF""",
    {"inputs": {"L-N": 153}, "expect": str(is_armstrong_py(153))},
    ws=["       01 WS-N    PIC S9(9).", "       01 WS-ORIG  PIC S9(9).",
        "       01 WS-D    PIC 9.", "       01 WS-K    PIC 9.",
        "       01 WS-P    PIC S9(9).", "       01 WS-SUM  PIC S9(9)."]
))

# 45. Abundant number (sum of proper divisors > n)
def is_abundant_py(n: int) -> int:
    """Return 1 if sum of proper divisors > n."""
    if n <= 1:
        return 0
    s = sum_divisors_py(n) - n
    return 1 if s > n else 0

NUMERIC.append(custom(
    "ABUNDANT-1", "is_abundant", "math",
    [("L-N", "PIC S9(9)")],
    "PIC 9",
    ["Return 1 if n is abundant (σ(n)-n > n).",
     ">>> is_abundant(12)", "1"],
    """\
           IF L-N <= 1
               MOVE 0 TO RESULT
           ELSE
               MOVE L-N TO WS-N
               MOVE 0 TO WS-SUM
               COMPUTE WS-SQRT = FUNCTION INTEGER(FUNCTION SQRT(WS-N))
               PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > WS-SQRT
                   COMPUTE WS-MOD = FUNCTION MOD(WS-N, WS-I)
                   IF WS-MOD = 0
                       COMPUTE WS-SUM = WS-SUM + WS-I
                       COMPUTE WS-Q = WS-N / WS-I
                       IF WS-I NOT = WS-Q
                           COMPUTE WS-SUM = WS-SUM + WS-Q
                       END-IF
                   END-IF
               END-PERFORM
               COMPUTE WS-SUM = WS-SUM - WS-N
               IF WS-SUM > WS-N
                   MOVE 1 TO RESULT
               ELSE
                   MOVE 0 TO RESULT
               END-IF
           END-IF""",
    {"inputs": {"L-N": 12}, "expect": str(is_abundant_py(12))},
    ws=["       01 WS-N    PIC S9(9).", "       01 WS-I    PIC S9(9).",
        "       01 WS-MOD  PIC S9(9).", "       01 WS-SQRT PIC S9(9).",
        "       01 WS-Q    PIC S9(9).", "       01 WS-SUM  PIC S9(9)."]
))

# 46. Deficient number (sum of proper divisors < n)
def is_deficient_py(n: int) -> int:
    """Return 1 if sum of proper divisors < n."""
    if n <= 1:
        return 0
    s = sum_divisors_py(n) - n
    return 1 if s < n else 0

NUMERIC.append(custom(
    "DEFICIENT-1", "is_deficient", "math",
    [("L-N", "PIC S9(9)")],
    "PIC 9",
    ["Return 1 if n is deficient (σ(n)-n < n).",
     ">>> is_deficient(8)", "1"],
    """\
           IF L-N <= 1
               MOVE 0 TO RESULT
           ELSE
               MOVE L-N TO WS-N
               MOVE 0 TO WS-SUM
               COMPUTE WS-SQRT = FUNCTION INTEGER(FUNCTION SQRT(WS-N))
               PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > WS-SQRT
                   COMPUTE WS-MOD = FUNCTION MOD(WS-N, WS-I)
                   IF WS-MOD = 0
                       COMPUTE WS-SUM = WS-SUM + WS-I
                       COMPUTE WS-Q = WS-N / WS-I
                       IF WS-I NOT = WS-Q
                           COMPUTE WS-SUM = WS-SUM + WS-Q
                       END-IF
                   END-IF
               END-PERFORM
               COMPUTE WS-SUM = WS-SUM - WS-N
               IF WS-SUM < WS-N
                   MOVE 1 TO RESULT
               ELSE
                   MOVE 0 TO RESULT
               END-IF
           END-IF""",
    {"inputs": {"L-N": 8}, "expect": str(is_deficient_py(8))},
    ws=["       01 WS-N    PIC S9(9).", "       01 WS-I    PIC S9(9).",
        "       01 WS-MOD  PIC S9(9).", "       01 WS-SQRT PIC S9(9).",
        "       01 WS-Q    PIC S9(9).", "       01 WS-SUM  PIC S9(9)."]
))

# 47. Bell Number (first few: 1,1,2,5,15,52...)
def bell_number_py(n: int) -> int:
    """Return n-th Bell number (simple approximation for small n)."""
    if n <= 0:
        return 1
    if n == 1:
        return 1
    # Just hardcode first few
    bells = [1, 1, 2, 5, 15, 52, 203, 877]
    return bells[n] if n < len(bells) else 0

NUMERIC.append(custom(
    "BELL-1", "bell_number", "math",
    [("L-N", "PIC 9")],
    "PIC 9(4)",
    ["Return n-th Bell number (n <= 7).",
     ">>> bell_number(3)", "5"],
    """\
           EVALUATE L-N
               WHEN 0
                   MOVE 1 TO RESULT
               WHEN 1
                   MOVE 1 TO RESULT
               WHEN 2
                   MOVE 2 TO RESULT
               WHEN 3
                   MOVE 5 TO RESULT
               WHEN 4
                   MOVE 15 TO RESULT
               WHEN 5
                   MOVE 52 TO RESULT
               WHEN 6
                   MOVE 203 TO RESULT
               WHEN 7
                   MOVE 877 TO RESULT
               WHEN OTHER
                   MOVE 0 TO RESULT
           END-EVALUATE""",
    {"inputs": {"L-N": 3}, "expect": str(bell_number_py(3))},
    ws=[]
))

# 48. Catalan Number (first few: 1,1,2,5,14,42...)
def catalan_py(n: int) -> int:
    """Return n-th Catalan number."""
    if n <= 0:
        return 1
    if n == 1:
        return 1
    catals = [1, 1, 2, 5, 14, 42, 132, 429]
    return catals[n] if n < len(catals) else 0

NUMERIC.append(custom(
    "CATALAN-1", "catalan_number", "math",
    [("L-N", "PIC 9")],
    "PIC 9(4)",
    ["Return n-th Catalan number (n <= 7).",
     ">>> catalan_number(4)", "14"],
    """\
           EVALUATE L-N
               WHEN 0
                   MOVE 1 TO RESULT
               WHEN 1
                   MOVE 1 TO RESULT
               WHEN 2
                   MOVE 2 TO RESULT
               WHEN 3
                   MOVE 5 TO RESULT
               WHEN 4
                   MOVE 14 TO RESULT
               WHEN 5
                   MOVE 42 TO RESULT
               WHEN 6
                   MOVE 132 TO RESULT
               WHEN 7
                   MOVE 429 TO RESULT
               WHEN OTHER
                   MOVE 0 TO RESULT
           END-EVALUATE""",
    {"inputs": {"L-N": 4}, "expect": str(catalan_py(4))},
    ws=[]
))

# 49. XOR of two numbers
def xor_py(a: int, b: int) -> int:
    """XOR two numbers."""
    return abs(a) ^ abs(b)

NUMERIC.append(custom(
    "XOR-2", "xor", "bitwise",
    [("L-A", "PIC S9(9)"), ("L-B", "PIC S9(9)")],
    "PIC S9(9)",
    ["Return bitwise XOR of a and b.",
     ">>> xor(5, 3)", "6"],
    """\
           MOVE FUNCTION ABS(L-A) TO WS-A
           MOVE FUNCTION ABS(L-B) TO WS-B
           MOVE 0 TO RESULT
           MOVE 1 TO WS-BIT
           PERFORM UNTIL WS-A = 0 AND WS-B = 0
               COMPUTE WS-BA = FUNCTION MOD(WS-A, 2)
               COMPUTE WS-BB = FUNCTION MOD(WS-B, 2)
               IF WS-BA NOT = WS-BB
                   COMPUTE RESULT = RESULT + WS-BIT
               END-IF
               COMPUTE WS-A = WS-A / 2
               COMPUTE WS-B = WS-B / 2
               COMPUTE WS-BIT = WS-BIT * 2
           END-PERFORM""",
    {"inputs": {"L-A": 5, "L-B": 3}, "expect": str(xor_py(5, 3))},
    ws=["       01 WS-A  PIC S9(9).", "       01 WS-B  PIC S9(9).",
        "       01 WS-BA PIC 9.", "       01 WS-BB PIC 9.",
        "       01 WS-BIT PIC S9(9)."]
))

# 50. OR (bitwise) of two numbers
def or_py(a: int, b: int) -> int:
    """OR two numbers."""
    return abs(a) | abs(b)

NUMERIC.append(custom(
    "OR-2", "or_bitwise", "bitwise",
    [("L-A", "PIC S9(9)"), ("L-B", "PIC S9(9)")],
    "PIC S9(9)",
    ["Return bitwise OR of a and b.",
     ">>> or_bitwise(5, 3)", "7"],
    """\
           MOVE FUNCTION ABS(L-A) TO WS-A
           MOVE FUNCTION ABS(L-B) TO WS-B
           MOVE 0 TO RESULT
           MOVE 1 TO WS-BIT
           PERFORM UNTIL WS-A = 0 AND WS-B = 0
               COMPUTE WS-BA = FUNCTION MOD(WS-A, 2)
               COMPUTE WS-BB = FUNCTION MOD(WS-B, 2)
               IF WS-BA = 1 OR WS-BB = 1
                   COMPUTE RESULT = RESULT + WS-BIT
               END-IF
               COMPUTE WS-A = WS-A / 2
               COMPUTE WS-B = WS-B / 2
               COMPUTE WS-BIT = WS-BIT * 2
           END-PERFORM""",
    {"inputs": {"L-A": 5, "L-B": 3}, "expect": str(or_py(5, 3))},
    ws=["       01 WS-A  PIC S9(9).", "       01 WS-B  PIC S9(9).",
        "       01 WS-BA PIC 9.", "       01 WS-BB PIC 9.",
        "       01 WS-BIT PIC S9(9)."]
))

# 51. AND (bitwise) of two numbers
def and_py(a: int, b: int) -> int:
    """AND two numbers."""
    return abs(a) & abs(b)

NUMERIC.append(custom(
    "AND-2", "and_bitwise", "bitwise",
    [("L-A", "PIC S9(9)"), ("L-B", "PIC S9(9)")],
    "PIC S9(9)",
    ["Return bitwise AND of a and b.",
     ">>> and_bitwise(5, 3)", "1"],
    """\
           MOVE FUNCTION ABS(L-A) TO WS-A
           MOVE FUNCTION ABS(L-B) TO WS-B
           MOVE 0 TO RESULT
           MOVE 1 TO WS-BIT
           PERFORM UNTIL WS-A = 0 AND WS-B = 0
               COMPUTE WS-BA = FUNCTION MOD(WS-A, 2)
               COMPUTE WS-BB = FUNCTION MOD(WS-B, 2)
               IF WS-BA = 1 AND WS-BB = 1
                   COMPUTE RESULT = RESULT + WS-BIT
               END-IF
               COMPUTE WS-A = WS-A / 2
               COMPUTE WS-B = WS-B / 2
               COMPUTE WS-BIT = WS-BIT * 2
           END-PERFORM""",
    {"inputs": {"L-A": 5, "L-B": 3}, "expect": str(and_py(5, 3))},
    ws=["       01 WS-A  PIC S9(9).", "       01 WS-B  PIC S9(9).",
        "       01 WS-BA PIC 9.", "       01 WS-BB PIC 9.",
        "       01 WS-BIT PIC S9(9)."]
))

# 52. Left shift (multiply by 2^k)
def left_shift_py(n: int, k: int) -> int:
    """Left shift n by k bits (n << k)."""
    if k < 0:
        return 0
    return abs(n) << k

NUMERIC.append(custom(
    "LEFT-SHIFT-2", "left_shift", "bitwise",
    [("L-N", "PIC S9(9)"), ("L-K", "PIC 9")],
    "PIC S9(18)",
    ["Return n left-shifted by k bits.",
     ">>> left_shift(3, 2)", "12"],
    """\
           IF L-K < 0
               MOVE 0 TO RESULT
           ELSE
               MOVE FUNCTION ABS(L-N) TO RESULT
               MOVE 0 TO WS-I
               PERFORM UNTIL WS-I >= L-K
                   COMPUTE RESULT = RESULT * 2
                   COMPUTE WS-I = WS-I + 1
               END-PERFORM
           END-IF""",
    {"inputs": {"L-N": 3, "L-K": 2}, "expect": str(left_shift_py(3, 2))},
    ws=["       01 WS-I PIC 9."]
))

# 53. Right shift (divide by 2^k)
def right_shift_py(n: int, k: int) -> int:
    """Right shift n by k bits (n >> k)."""
    if k < 0:
        return 0
    return abs(n) >> k

NUMERIC.append(custom(
    "RIGHT-SHIFT-2", "right_shift", "bitwise",
    [("L-N", "PIC S9(9)"), ("L-K", "PIC 9")],
    "PIC S9(9)",
    ["Return n right-shifted by k bits.",
     ">>> right_shift(16, 2)", "4"],
    """\
           IF L-K < 0
               MOVE 0 TO RESULT
           ELSE
               MOVE FUNCTION ABS(L-N) TO RESULT
               MOVE 0 TO WS-I
               PERFORM UNTIL WS-I >= L-K
                   COMPUTE RESULT = RESULT / 2
                   COMPUTE WS-I = WS-I + 1
               END-PERFORM
           END-IF""",
    {"inputs": {"L-N": 16, "L-K": 2}, "expect": str(right_shift_py(16, 2))},
    ws=["       01 WS-I PIC 9."]
))

# 54. Modular exponentiation: (base^exp) mod modulus
def mod_exp_py(base: int, exp: int, modulus: int) -> int:
    """Compute (base^exp) mod modulus."""
    if modulus == 0:
        return 0
    if exp < 0:
        return 0
    result = 1
    base = abs(base) % modulus
    while exp > 0:
        if exp % 2 == 1:
            result = (result * base) % modulus
        exp //= 2
        base = (base * base) % modulus
    return result

NUMERIC.append(custom(
    "MOD-EXP-3", "mod_exp", "math",
    [("L-BASE", "PIC S9(9)"), ("L-EXP", "PIC S9(9)"), ("L-MOD", "PIC S9(9)")],
    "PIC S9(9)",
    ["Return (base^exp) mod modulus.",
     ">>> mod_exp(2, 10, 1000)", "24"],
    """\
           IF L-MOD = 0
               MOVE 0 TO RESULT
           ELSE
               IF L-EXP < 0
                   MOVE 0 TO RESULT
               ELSE
                   MOVE 1 TO RESULT
                   COMPUTE WS-B =
                       FUNCTION MOD(FUNCTION ABS(L-BASE), L-MOD)
                   MOVE L-EXP TO WS-E
                   PERFORM UNTIL WS-E = 0
                       COMPUTE WS-MOD = FUNCTION MOD(WS-E, 2)
                       IF WS-MOD = 1
                           COMPUTE RESULT =
                               FUNCTION MOD(RESULT * WS-B, L-MOD)
                       END-IF
                       COMPUTE WS-E = WS-E / 2
                       COMPUTE WS-B =
                           FUNCTION MOD(WS-B * WS-B, L-MOD)
                   END-PERFORM
               END-IF
           END-IF""",
    {"inputs": {"L-BASE": 2, "L-EXP": 10, "L-MOD": 1000}, "expect": str(mod_exp_py(2, 10, 1000))},
    ws=["       01 WS-B   PIC S9(9).", "       01 WS-E   PIC S9(9).",
        "       01 WS-MOD PIC S9(9)."]
))

# 55. Totient (Euler's phi function - count of coprimes <= n)
def totient_py(n: int) -> int:
    """Count integers <= n that are coprime to n."""
    if n <= 1:
        return n
    result = n
    p = 2
    while p * p <= n:
        if n % p == 0:
            while n % p == 0:
                n //= p
            result -= result // p
        p += 1
    if n > 1:
        result -= result // n
    return result

NUMERIC.append(custom(
    "TOTIENT-1", "totient", "math",
    [("L-N", "PIC S9(9)")],
    "PIC S9(9)",
    ["Return Euler's totient φ(n).",
     ">>> totient(9)", "6"],
    """\
           IF L-N <= 1
               MOVE L-N TO RESULT
           ELSE
               MOVE L-N TO RESULT
               MOVE L-N TO WS-N
               MOVE 2 TO WS-P
               PERFORM UNTIL WS-P * WS-P > WS-N
                   COMPUTE WS-MOD = FUNCTION MOD(WS-N, WS-P)
                   IF WS-MOD = 0
                       PERFORM UNTIL FUNCTION MOD(WS-N, WS-P) NOT = 0
                           COMPUTE WS-N = WS-N / WS-P
                       END-PERFORM
                       COMPUTE WS-TEMP = RESULT / WS-P
                       COMPUTE RESULT = RESULT - WS-TEMP
                   END-IF
                   COMPUTE WS-P = WS-P + 1
               END-PERFORM
               IF WS-N > 1
                   COMPUTE WS-TEMP = RESULT / WS-N
                   COMPUTE RESULT = RESULT - WS-TEMP
               END-IF
           END-IF""",
    {"inputs": {"L-N": 9}, "expect": str(totient_py(9))},
    ws=["       01 WS-N    PIC S9(9).", "       01 WS-P    PIC S9(9).",
        "       01 WS-MOD  PIC S9(9).", "       01 WS-TEMP PIC S9(9)."]
))


# ============================================================================
# MAIN: Valida tutti gli archetipi e stampa report
# ============================================================================

if __name__ == "__main__":
    passed = 0
    failed = 0
    errors = []

    for spec in NUMERIC:
        prog_id = spec["program_id"]
        ok, msg = run_one(spec)
        if ok:
            print(f"✓ {prog_id}")
            passed += 1
        else:
            print(f"✗ {prog_id}: {msg}")
            failed += 1
            errors.append((prog_id, msg))

    print()
    print(f"=" * 60)
    print(f"RESULT: {passed}/{len(NUMERIC)} validated")
    print(f"=" * 60)

    if errors:
        print("\nFailed archetypes:")
        for pid, msg in errors:
            print(f"  {pid}: {msg}")
        exit(1)
    else:
        print("\n✓ All numeric archetypes validated successfully!")
        exit(0)
