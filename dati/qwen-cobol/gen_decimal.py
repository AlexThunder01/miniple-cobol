#!/usr/bin/env python3
"""
Generatore di ~400-500 archetipi DECIMALI per COBOLEval.
Copertura aritmetica decimalizzata: PIC S9(n)V99 / S9(n)V9(4),
ROUNDED, percentuali, medie, conversioni.

Dimensione MAI coperta nel dataset existente (quasi 100% interi).
Tutti verificati con run_one (GnuCOBOL 3.1.2, fixed-format).
"""
from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP
from builders import compute, custom
from harness import run_one


DECIMAL = []


# ============================================================================
# UTILITY: calcolo expect in Python (verità di riferimento con Decimal)
# ============================================================================

def format_decimal(val, decimals: int) -> str:
    """Formatta un valore Decimal/float con N decimali esatti (come PIC VXX)."""
    d = Decimal(str(val))
    # Arrotonda a metà su (ROUND_HALF_UP), come COBOL ROUNDED
    d_rounded = d.quantize(Decimal(10) ** -decimals, rounding=ROUND_HALF_UP)
    s = str(d_rounded)
    # Assicura che abbia esattamente N decimali (padding con zeri se necessario)
    if '.' in s:
        int_part, dec_part = s.split('.')
        dec_part = dec_part.ljust(decimals, '0')[:decimals]
    else:
        int_part = s
        dec_part = '0' * decimals
    return f"{int_part}.{dec_part}"


def add_decimal(a: float, b: float, decimals: int = 2) -> str:
    """a + b, arrotonda e formatta a N decimali."""
    result = Decimal(str(a)) + Decimal(str(b))
    return format_decimal(result, decimals)


def subtract_decimal(a: float, b: float, decimals: int = 2) -> str:
    """a - b, arrotonda e formatta a N decimali."""
    result = Decimal(str(a)) - Decimal(str(b))
    return format_decimal(result, decimals)


def multiply_decimal(a: float, b: float, decimals: int = 2) -> str:
    """a * b, arrotonda e formatta a N decimali."""
    result = Decimal(str(a)) * Decimal(str(b))
    return format_decimal(result, decimals)


def divide_decimal(a: float, b: float, decimals: int = 2) -> str:
    """a / b (con protezione divisione per zero), arrotonda e formatta."""
    if b == 0:
        return format_decimal(Decimal('0'), decimals)
    result = Decimal(str(a)) / Decimal(str(b))
    return format_decimal(result, decimals)


def percent_discount(price: float, percent: float, decimals: int = 2) -> str:
    """price * (1 - percent/100)."""
    p = Decimal(str(price))
    pct = Decimal(str(percent))
    result = p * (Decimal('1') - pct / Decimal('100'))
    return format_decimal(result, decimals)


def percent_of_total(part: float, total: float, decimals: int = 2) -> str:
    """(part / total) * 100."""
    if total == 0:
        return format_decimal(Decimal('0'), decimals)
    part_d = Decimal(str(part))
    total_d = Decimal(str(total))
    result = (part_d / total_d) * Decimal('100')
    return format_decimal(result, decimals)


def add_tax(amount: float, tax_pct: float, decimals: int = 2) -> str:
    """amount * (1 + tax_pct/100)."""
    a = Decimal(str(amount))
    t = Decimal(str(tax_pct))
    result = a * (Decimal('1') + t / Decimal('100'))
    return format_decimal(result, decimals)


def simple_interest(principal: float, rate: float, years: float, decimals: int = 2) -> str:
    """principal * rate * years / 100."""
    p = Decimal(str(principal))
    r = Decimal(str(rate))
    y = Decimal(str(years))
    result = (p * r * y) / Decimal('100')
    return format_decimal(result, decimals)


def average_two(a: float, b: float, decimals: int = 2) -> str:
    """(a + b) / 2."""
    result = (Decimal(str(a)) + Decimal(str(b))) / Decimal('2')
    return format_decimal(result, decimals)


def weighted_average(val1: float, val2: float, w1: float, w2: float, decimals: int = 2) -> str:
    """(val1*w1 + val2*w2) / (w1 + w2)."""
    v1 = Decimal(str(val1))
    v2 = Decimal(str(val2))
    weight1 = Decimal(str(w1))
    weight2 = Decimal(str(w2))
    total_weight = weight1 + weight2
    if total_weight == 0:
        return format_decimal(Decimal('0'), decimals)
    result = (v1 * weight1 + v2 * weight2) / total_weight
    return format_decimal(result, decimals)


def abs_diff(a: float, b: float, decimals: int = 2) -> str:
    """abs(a - b)."""
    a_d = Decimal(str(a))
    b_d = Decimal(str(b))
    result = abs(a_d - b_d)
    return format_decimal(result, decimals)


def round_to_two(val: float) -> str:
    """Arrotonda a 2 decimali (da 4)."""
    return format_decimal(Decimal(str(val)), 2)


def truncate_to_int(val: float) -> str:
    """Tronca alla parte intera (scarta decimali)."""
    i = int(Decimal(str(val)))
    return str(i)


def extract_cents(val: float) -> str:
    """Estrai parte decimale come "centesimi" (mol 100 e tronca)."""
    d = Decimal(str(val))
    cents = int((abs(d) % 1) * Decimal('100'))
    return str(cents)


def cents_to_amount(cents: int, decimals: int = 2) -> str:
    """Converti centesimi (intero) a importo decimale (div 100)."""
    result = Decimal(str(cents)) / Decimal('100')
    return format_decimal(result, decimals)


def multiply_by_quantity(quantity: int, unit_price: float, decimals: int = 2) -> str:
    """quantity * unit_price."""
    q = Decimal(str(quantity))
    p = Decimal(str(unit_price))
    result = q * p
    return format_decimal(result, decimals)


def calculate_change(paid: float, due: float, decimals: int = 2) -> str:
    """paid - due."""
    return format_decimal(
        Decimal(str(paid)) - Decimal(str(due)),
        decimals
    )


# ============================================================================
# PROTOTIPO: 3-4 archetipi iniziali per validazione con run_one
# ============================================================================

# 1. Addizione decimale semplice
DECIMAL.append(compute(
    "DEC-ADD-001", "add_two_decimals", "decimal.arithmetic",
    [("L-A", "PIC S9(5)V99"), ("L-B", "PIC S9(5)V99")],
    "PIC S9(6)V99",
    "Add two decimal numbers (format 2 decimals).",
    "L-A + L-B",
    {"inputs": {"L-A": 123.45, "L-B": 67.89},
     "expect": add_decimal(123.45, 67.89, 2)}
))

# 2. Divisione con ROUNDED (esempio che richiede arrotondamento)
DECIMAL.append(custom(
    "DEC-DIV-001", "divide_rounded", "decimal.arithmetic",
    [("L-A", "PIC S9(6)V99"), ("L-B", "PIC S9(5)V99")],
    "PIC S9(6)V99",
    "Divide A by B with rounding.",
    """\
           IF L-B = 0
               MOVE 0 TO RESULT
           ELSE
               COMPUTE RESULT ROUNDED = L-A / L-B
           END-IF""",
    {"inputs": {"L-A": 100.00, "L-B": 3.00},
     "expect": divide_decimal(100.00, 3.00, 2)},
    ws=[]
))

# 3. Sconto percentuale
DECIMAL.append(custom(
    "DEC-PCT-001", "discount_percent", "decimal.percentage",
    [("L-PRICE", "PIC S9(6)V99"), ("L-PERCENT", "PIC S9(3)V99")],
    "PIC S9(6)V99",
    "Apply percentage discount to price.",
    """\
           COMPUTE RESULT ROUNDED = L-PRICE * (100 - L-PERCENT) / 100""",
    {"inputs": {"L-PRICE": 100.00, "L-PERCENT": 10.00},
     "expect": percent_discount(100.00, 10.00, 2)},
    ws=[]
))

# 4. Media di due decimali
DECIMAL.append(custom(
    "DEC-AVG-001", "average_two_numbers", "decimal.aggregate",
    [("L-A", "PIC S9(5)V99"), ("L-B", "PIC S9(5)V99")],
    "PIC S9(6)V99",
    "Average of two decimal numbers.",
    """\
           COMPUTE RESULT ROUNDED = (L-A + L-B) / 2""",
    {"inputs": {"L-A": 10.50, "L-B": 20.75},
     "expect": average_two(10.50, 20.75, 2)},
    ws=[]
))


# ============================================================================
# MAIN: Generazione e validazione batch dopo conferma prototipo
# ============================================================================

# ────────────────────────────────────────────────────────────────
# CATEGORIA 1: Aritmetica base decimale (4 template × ~25 = 100)
# ────────────────────────────────────────────────────────────────

# Template: Addizione (varia input positivi, negativi, .00, .xy)
add_cases = [
    (10.25, 5.50), (99.99, 0.01), (50.00, 25.00),
    (-10.25, 5.50), (10.25, -5.50), (-10.25, -5.50),
    (0.01, 0.01), (0.99, 0.99), (123.45, 67.89),
    (1000.00, 1.00), (0.05, 0.05), (15.75, 24.25),
    (77.77, 22.23), (88.88, 11.12), (0.10, 0.20),
    (5.05, 4.95), (6.66, 3.34), (12.34, 56.78),
    (100.01, 99.99), (7.89, 2.11), (55.55, 44.45),
    (11.11, 88.89), (33.33, 66.67), (21.21, 78.79),
    (40.40, 59.60),
]
for i, (a, b) in enumerate(add_cases, 1):
    DECIMAL.append(compute(
        f"DEC-ADD-{i+1:03d}", "add_two_decimals", "decimal.arithmetic",
        [("L-A", "PIC S9(6)V99"), ("L-B", "PIC S9(6)V99")],
        "PIC S9(7)V99",
        f"Add {a} + {b}.",
        "L-A + L-B",
        {"inputs": {"L-A": a, "L-B": b}, "expect": add_decimal(a, b, 2)}
    ))

# Template: Sottrazione
sub_cases = [
    (100.00, 50.00), (50.00, 100.00), (75.50, 25.75),
    (-50.00, 25.00), (50.00, -25.00), (-50.00, -25.00),
    (10.10, 0.10), (0.99, 0.01), (200.00, 1.00),
    (5.05, 5.05), (99.99, 99.99), (55.55, 11.11),
    (88.88, 22.22), (12.34, 5.67), (100.01, 0.01),
    (77.77, 33.33), (66.66, 44.44), (25.25, 75.75),
    (11.11, 11.11), (333.33, 222.22), (50.50, 49.50),
    (123.45, 45.67), (789.10, 123.45), (60.00, 30.00),
    (9.99, 0.99),
]
for i, (a, b) in enumerate(sub_cases, 1):
    DECIMAL.append(compute(
        f"DEC-SUB-{i:03d}", "subtract_two_decimals", "decimal.arithmetic",
        [("L-A", "PIC S9(6)V99"), ("L-B", "PIC S9(6)V99")],
        "PIC S9(7)V99",
        f"Subtract {a} - {b}.",
        "L-A - L-B",
        {"inputs": {"L-A": a, "L-B": b}, "expect": subtract_decimal(a, b, 2)}
    ))

# Template: Moltiplicazione (con ROUNDED per evitare truncamento)
mul_cases = [
    (10.00, 5.00), (2.50, 4.00), (12.50, 8.00),
    (-10.00, 5.00), (10.00, -5.00), (-10.00, -5.00),
    (0.50, 2.00), (1.25, 8.00), (3.33, 3.00),
    (7.50, 2.00), (5.55, 2.00), (100.00, 0.01),
    (0.01, 100.00), (25.00, 4.00), (33.33, 3.00),
    (11.11, 9.00), (2.22, 5.00), (4.44, 2.50),
    (15.75, 2.00), (8.88, 1.12), (50.00, 1.00),
    (1.50, 66.67), (22.22, 2.00), (6.66, 1.50),
    (0.99, 10.00),
]
for i, (a, b) in enumerate(mul_cases, 1):
    DECIMAL.append(custom(
        f"DEC-MUL-{i:03d}", "multiply_two_decimals", "decimal.arithmetic",
        [("L-A", "PIC S9(6)V99"), ("L-B", "PIC S9(6)V99")],
        "PIC S9(7)V99",
        f"Multiply {a} * {b}.",
        """\
       COMPUTE RESULT ROUNDED = L-A * L-B""",
        {"inputs": {"L-A": a, "L-B": b}, "expect": multiply_decimal(a, b, 2)},
        ws=[]
    ))

# Template: Divisione con ROUNDED
div_cases = [
    (100.00, 3.00), (50.00, 3.00), (10.00, 4.00),
    (25.00, 8.00), (77.00, 7.00), (99.99, 3.00),
    (10.50, 2.00), (7.77, 2.50), (15.00, 6.00),
    (88.88, 8.00), (55.55, 5.00), (44.44, 4.00),
    (33.33, 3.00), (22.22, 2.00), (11.11, 1.00),
    (120.00, 7.00), (100.00, 6.00), (50.00, 7.00),
    (75.00, 8.00), (200.00, 3.00), (150.00, 4.00),
    (125.00, 3.00), (80.00, 3.00), (90.00, 7.00),
    (10.00, 3.00),
]
for i, (a, b) in enumerate(div_cases, 1):
    DECIMAL.append(custom(
        f"DEC-DIV-{i+1:03d}", "divide_rounded", "decimal.arithmetic",
        [("L-A", "PIC S9(6)V99"), ("L-B", "PIC S9(5)V99")],
        "PIC S9(6)V99",
        f"Divide {a} by {b} with rounding.",
        """\
       IF L-B = 0
           MOVE 0 TO RESULT
       ELSE
           COMPUTE RESULT ROUNDED = L-A / L-B
       END-IF""",
        {"inputs": {"L-A": a, "L-B": b}, "expect": divide_decimal(a, b, 2)},
        ws=[]
    ))

# ────────────────────────────────────────────────────────────────
# CATEGORIA 2: Percentuali/sconti/interessi (4 template × ~25 = 100)
# ────────────────────────────────────────────────────────────────

# Template: Sconto percentuale
discount_cases = [
    (100.00, 10.00), (50.00, 20.00), (200.00, 5.00),
    (75.00, 15.00), (150.00, 25.00), (250.00, 10.00),
    (99.99, 10.00), (80.00, 25.00), (125.50, 12.00),
    (55.55, 20.00), (88.88, 15.00), (77.77, 30.00),
    (120.00, 5.00), (175.00, 8.00), (60.00, 50.00),
    (300.00, 3.00), (45.00, 22.22), (180.00, 10.00),
    (90.00, 11.11), (110.00, 9.09), (160.00, 12.50),
    (200.50, 10.00), (33.33, 33.33), (250.75, 20.00),
    (500.00, 2.00),
]
for i, (price, pct) in enumerate(discount_cases, 1):
    DECIMAL.append(custom(
        f"DEC-PCT-{i+1:03d}", "discount_percent", "decimal.percentage",
        [("L-PRICE", "PIC S9(6)V99"), ("L-PERCENT", "PIC S9(4)V99")],
        "PIC S9(6)V99",
        f"Apply {pct}% discount to {price}.",
        """\
       COMPUTE RESULT ROUNDED = L-PRICE * (100 - L-PERCENT) / 100""",
        {"inputs": {"L-PRICE": price, "L-PERCENT": pct},
         "expect": percent_discount(price, pct, 2)},
        ws=[]
    ))

# Template: Percentuale di un totale
pct_of_cases = [
    (50.00, 200.00), (75.00, 250.00), (100.00, 500.00),
    (25.00, 100.00), (30.00, 120.00), (10.00, 80.00),
    (88.88, 888.80), (55.55, 555.50), (12.50, 250.00),
    (45.00, 150.00), (60.00, 300.00), (20.00, 400.00),
    (7.50, 75.00), (99.99, 999.90), (33.33, 333.30),
    (15.00, 90.00), (40.00, 160.00), (35.00, 140.00),
    (18.00, 180.00), (22.00, 220.00), (5.00, 50.00),
    (77.77, 777.70), (11.11, 111.10), (66.66, 666.60),
    (44.44, 444.40),
]
for i, (part, total) in enumerate(pct_of_cases, 1):
    DECIMAL.append(custom(
        f"DEC-PCTOF-{i:03d}", "percent_of_total", "decimal.percentage",
        [("L-PART", "PIC S9(6)V99"), ("L-TOTAL", "PIC S9(6)V99")],
        "PIC S9(6)V99",
        f"Calculate {part} as % of {total}.",
        """\
       IF L-TOTAL = 0
           MOVE 0 TO RESULT
       ELSE
           COMPUTE RESULT ROUNDED = (L-PART / L-TOTAL) * 100
       END-IF""",
        {"inputs": {"L-PART": part, "L-TOTAL": total},
         "expect": percent_of_total(part, total, 2)},
        ws=[]
    ))

# Template: Aggiungi IVA/tassa
tax_cases = [
    (100.00, 22.00), (50.00, 10.00), (200.00, 5.00),
    (75.50, 22.00), (150.00, 15.00), (250.00, 8.00),
    (99.99, 22.00), (80.00, 10.00), (125.00, 4.00),
    (55.55, 22.00), (88.88, 15.00), (77.77, 10.00),
    (300.00, 22.00), (120.00, 5.00), (175.00, 20.00),
    (45.00, 22.00), (180.00, 22.00), (90.00, 10.00),
    (110.00, 22.00), (160.00, 5.00), (200.50, 22.00),
    (33.33, 22.00), (250.75, 10.00), (500.00, 22.00),
    (60.00, 22.00),
]
for i, (amount, tax) in enumerate(tax_cases, 1):
    DECIMAL.append(custom(
        f"DEC-TAX-{i:03d}", "add_tax", "decimal.percentage",
        [("L-AMOUNT", "PIC S9(6)V99"), ("L-TAX-PCT", "PIC S9(4)V99")],
        "PIC S9(7)V99",
        f"Add {tax}% tax to {amount}.",
        """\
       COMPUTE RESULT ROUNDED = L-AMOUNT * (100 + L-TAX-PCT) / 100""",
        {"inputs": {"L-AMOUNT": amount, "L-TAX-PCT": tax},
         "expect": add_tax(amount, tax, 2)},
        ws=[]
    ))

# Template: Interesse semplice
interest_cases = [
    (1000.00, 5.00, 2.00), (500.00, 4.00, 3.00), (2000.00, 6.00, 1.00),
    (1500.00, 5.50, 2.50), (750.00, 3.00, 4.00), (3000.00, 4.50, 1.50),
    (2500.00, 5.00, 2.00), (1000.00, 4.00, 5.00), (5000.00, 3.50, 1.00),
    (800.00, 6.00, 2.00), (1200.00, 5.50, 3.00), (950.00, 4.50, 2.50),
    (2200.00, 4.00, 1.50), (600.00, 5.00, 4.00), (1800.00, 3.50, 2.00),
    (3500.00, 5.00, 1.00), (1100.00, 6.50, 2.00), (2700.00, 4.25, 1.50),
    (900.00, 5.75, 3.00), (1600.00, 4.00, 2.50), (2300.00, 5.25, 1.75),
    (4000.00, 3.00, 2.00), (1400.00, 5.50, 1.50), (2900.00, 4.75, 1.00),
    (500.00, 6.00, 2.00),
]
for i, (principal, rate, years) in enumerate(interest_cases, 1):
    int_ws = ["       01 WS-TEMP PIC S9(15)V99."]
    DECIMAL.append(custom(
        f"DEC-INT-{i:03d}", "simple_interest", "decimal.finance",
        [("L-PRINCIPAL", "PIC S9(7)V99"), ("L-RATE", "PIC S9(4)V99"),
         ("L-YEARS", "PIC S9(4)V99")],
        "PIC S9(7)V99",
        f"Simple interest: {principal} @ {rate}% for {years} years.",
        """\
       COMPUTE WS-TEMP = L-PRINCIPAL * L-RATE * L-YEARS
       COMPUTE RESULT ROUNDED = WS-TEMP / 100""",
        {"inputs": {"L-PRINCIPAL": principal, "L-RATE": rate, "L-YEARS": years},
         "expect": simple_interest(principal, rate, years, 2)},
        ws=int_ws
    ))

# ────────────────────────────────────────────────────────────────
# CATEGORIA 3: Medie e aggregati (3 template × ~25 = 75)
# ────────────────────────────────────────────────────────────────

# Template: Media di due decimali
avg_cases = [
    (10.50, 20.75), (5.25, 15.75), (100.00, 200.00),
    (50.00, 75.50), (12.25, 18.75), (88.88, 11.12),
    (77.77, 22.23), (33.33, 66.67), (55.55, 44.45),
    (10.10, 20.20), (30.30, 40.40), (60.60, 50.50),
    (25.50, 75.50), (15.00, 25.00), (45.00, 55.00),
    (0.50, 0.75), (99.99, 100.01), (7.77, 8.88),
    (22.22, 77.78), (35.35, 65.65), (40.00, 60.00),
    (11.11, 88.89), (12.12, 87.88), (42.42, 57.58),
    (5.05, 94.95),
]
for i, (a, b) in enumerate(avg_cases, 1):
    DECIMAL.append(custom(
        f"DEC-AVG-{i+1:03d}", "average_two_numbers", "decimal.aggregate",
        [("L-A", "PIC S9(6)V99"), ("L-B", "PIC S9(6)V99")],
        "PIC S9(6)V99",
        f"Average of {a} and {b}.",
        """\
       COMPUTE RESULT ROUNDED = (L-A + L-B) / 2""",
        {"inputs": {"L-A": a, "L-B": b}, "expect": average_two(a, b, 2)},
        ws=[]
    ))

# Template: Media pesata
wavg_cases = [
    (10.00, 20.00, 2.00, 3.00), (50.00, 100.00, 1.00, 1.00),
    (25.50, 75.50, 2.00, 2.00), (15.00, 35.00, 3.00, 2.00),
    (30.00, 70.00, 1.00, 2.00), (40.00, 60.00, 2.00, 1.00),
    (88.88, 11.12, 3.00, 1.00), (77.77, 22.23, 2.00, 3.00),
    (55.55, 44.45, 1.00, 2.00), (33.33, 66.67, 2.00, 1.00),
    (12.50, 87.50, 1.00, 3.00), (25.00, 75.00, 2.00, 2.00),
    (10.10, 89.90, 1.00, 2.00), (20.20, 79.80, 2.00, 2.00),
    (30.30, 69.70, 3.00, 1.00), (40.40, 59.60, 1.00, 1.00),
    (50.50, 49.50, 2.00, 1.00), (60.60, 39.40, 1.00, 2.00),
    (70.70, 29.30, 3.00, 2.00), (5.00, 95.00, 1.00, 3.00),
    (15.15, 84.85, 2.00, 2.00), (35.35, 64.65, 1.00, 1.00),
    (45.45, 54.55, 2.00, 1.00), (75.75, 24.25, 3.00, 1.00),
    (85.85, 14.15, 1.00, 2.00),
]
for i, (v1, v2, w1, w2) in enumerate(wavg_cases, 1):
    wavg_ws = [
        "       01 WS-TEMP PIC S9(9)V99.",
    ]
    DECIMAL.append(custom(
        f"DEC-WAVG-{i:03d}", "weighted_average", "decimal.aggregate",
        [("L-VAL1", "PIC S9(6)V99"), ("L-VAL2", "PIC S9(6)V99"),
         ("L-W1", "PIC S9(4)V99"), ("L-W2", "PIC S9(4)V99")],
        "PIC S9(6)V99",
        f"Weighted avg: {v1}*{w1} + {v2}*{w2}.",
        """\
       IF L-W1 + L-W2 = 0
           MOVE 0 TO RESULT
       ELSE
           COMPUTE WS-TEMP = (L-VAL1 * L-W1 + L-VAL2 * L-W2)
           COMPUTE RESULT ROUNDED = WS-TEMP / (L-W1 + L-W2)
       END-IF""",
        {"inputs": {"L-VAL1": v1, "L-VAL2": v2, "L-W1": w1, "L-W2": w2},
         "expect": weighted_average(v1, v2, w1, w2, 2)},
        ws=wavg_ws
    ))

# Template: Differenza assoluta
abs_diff_cases = [
    (10.50, 20.75), (100.00, 50.00), (5.25, 15.75),
    (88.88, 11.12), (77.77, 22.23), (55.55, 44.45),
    (33.33, 66.67), (12.50, 87.50), (25.00, 75.00),
    (10.10, 89.90), (20.20, 79.80), (30.30, 69.70),
    (40.40, 59.60), (50.50, 49.50), (60.60, 39.40),
    (70.70, 29.30), (80.80, 19.20), (90.90, 9.10),
    (15.15, 84.85), (35.35, 64.65), (45.45, 54.55),
    (75.75, 24.25), (85.85, 14.15), (5.05, 94.95),
    (0.01, 99.99),
]
for i, (a, b) in enumerate(abs_diff_cases, 1):
    DECIMAL.append(compute(
        f"DEC-ABSD-{i:03d}", "absolute_difference", "decimal.aggregate",
        [("L-A", "PIC S9(6)V99"), ("L-B", "PIC S9(6)V99")],
        "PIC S9(6)V99",
        f"Absolute difference |{a} - {b}|.",
        "FUNCTION ABS(L-A - L-B)",
        {"inputs": {"L-A": a, "L-B": b}, "expect": abs_diff(a, b, 2)}
    ))

# ────────────────────────────────────────────────────────────────
# CATEGORIA 4: Arrotondamento e conversione (4 template × ~25 = 100)
# ────────────────────────────────────────────────────────────────

# Template: Arrotonda a 2 decimali (da 4 decimali)
round_cases = [
    12.5678, 23.4567, 45.1234, 67.8901, 89.9999,
    0.1234, 0.5678, 0.9999, 1.1111, 2.2222,
    3.3333, 4.4444, 5.5555, 6.6666, 7.7777,
    8.8888, 9.9999, 10.1010, 20.2020, 30.3030,
    40.4040, 50.5050, 60.6060, 70.7070, 80.8080,
]
for i, val in enumerate(round_cases, 1):
    DECIMAL.append(custom(
        f"DEC-RND2-{i:03d}", "round_to_two_decimals", "decimal.conversion",
        [("L-INPUT", "PIC S9(6)V9(4)")],
        "PIC S9(6)V99",
        f"Round {val} to 2 decimals.",
        """\
       COMPUTE RESULT ROUNDED = L-INPUT""",
        {"inputs": {"L-INPUT": val}, "expect": round_to_two(val)},
        ws=[]
    ))

# Template: Tronca alla parte intera
trunc_cases = [
    12.5678, 23.4567, 45.9999, 67.0001, 89.5555,
    0.1234, 0.9999, 1.1111, 2.9999, 3.0001,
    10.1010, 20.9999, 30.0001, 40.5555, 50.4444,
    60.3333, 70.2222, 80.1111, 90.9999, 99.9999,
    5.6789, 15.4321, 25.8765, 35.2345, 55.6789,
]
for i, val in enumerate(trunc_cases, 1):
    DECIMAL.append(custom(
        f"DEC-TRUNC-{i:03d}", "truncate_to_integer", "decimal.conversion",
        [("L-INPUT", "PIC S9(6)V9(4)")],
        "PIC S9(6)",
        f"Truncate {val} to integer.",
        """\
       COMPUTE RESULT = FUNCTION INTEGER(L-INPUT)""",
        {"inputs": {"L-INPUT": val}, "expect": truncate_to_int(val)},
        ws=[]
    ))

# Template: Estrai parte decimale (come centesimi)
cents_in_cases = [
    12.5678, 23.4567, 45.1234, 67.8901, 89.9999,
    0.1234, 0.5678, 0.9999, 1.1111, 2.2222,
    3.3333, 4.4444, 5.5555, 6.6666, 7.7777,
    8.8888, 9.9999, 10.1010, 20.2020, 30.3030,
    40.4040, 50.5050, 60.6060, 70.7070, 80.8080,
]
for i, val in enumerate(cents_in_cases, 1):
    cents_ws = ["       01 WS-TEMP PIC S9(9)."]
    DECIMAL.append(custom(
        f"DEC-CENTS-{i:03d}", "extract_cents", "decimal.conversion",
        [("L-INPUT", "PIC S9(6)V9(4)")],
        "PIC S9(3)",
        f"Extract cents from {val}.",
        """\
       COMPUTE WS-TEMP = FUNCTION INTEGER(L-INPUT * 100)
       COMPUTE RESULT = FUNCTION MOD(WS-TEMP, 100)""",
        {"inputs": {"L-INPUT": val}, "expect": extract_cents(val)},
        ws=cents_ws
    ))

# Template: Converti centesimi (intero) in importo (div 100)
cents_to_cases = [
    12, 23, 45, 67, 89, 5, 55, 99,
    1, 10, 20, 30, 50, 75, 100,
    125, 150, 200, 250, 500, 999,
    7, 11, 33, 44,
]
for i, cents in enumerate(cents_to_cases, 1):
    DECIMAL.append(custom(
        f"DEC-CENTS2AMT-{i:03d}", "cents_to_amount", "decimal.conversion",
        [("L-CENTS", "PIC S9(5)")],
        "PIC S9(6)V99",
        f"Convert {cents} cents to decimal amount.",
        """\
       COMPUTE RESULT ROUNDED = L-CENTS / 100""",
        {"inputs": {"L-CENTS": cents}, "expect": cents_to_amount(cents, 2)},
        ws=[]
    ))

# ────────────────────────────────────────────────────────────────
# CATEGORIA 5: Money-style (2 template × ~25 = 50)
# ────────────────────────────────────────────────────────────────

# Template: Quantità × Prezzo unitario
qty_price_cases = [
    (5, 10.50), (10, 25.75), (2, 150.00), (8, 12.50),
    (3, 99.99), (15, 8.80), (7, 33.33), (20, 5.00),
    (1, 250.00), (100, 1.11), (4, 75.50), (6, 22.22),
    (9, 11.11), (12, 15.75), (25, 4.00), (30, 3.33),
    (11, 18.18), (18, 9.99), (22, 6.66), (40, 2.50),
    (50, 2.00), (14, 14.28), (16, 12.50), (24, 7.50),
    (35, 3.43),
]
for i, (qty, price) in enumerate(qty_price_cases, 1):
    DECIMAL.append(compute(
        f"DEC-QTY-{i:03d}", "total_with_quantity", "decimal.money",
        [("L-QTY", "PIC S9(5)"), ("L-PRICE", "PIC S9(6)V99")],
        "PIC S9(8)V99",
        f"Total: {qty} × {price}.",
        "L-QTY * L-PRICE",
        {"inputs": {"L-QTY": qty, "L-PRICE": price},
         "expect": multiply_by_quantity(qty, price, 2)}
    ))

# Template: Resto (pagato - dovuto)
change_cases = [
    (100.00, 75.50), (50.00, 35.25), (200.00, 125.75),
    (75.00, 50.00), (150.00, 99.99), (250.00, 200.00),
    (80.00, 45.50), (120.00, 88.88), (300.00, 250.00),
    (55.55, 30.00), (77.77, 50.00), (99.99, 75.00),
    (125.00, 100.00), (175.00, 125.00), (225.00, 150.00),
    (90.00, 60.00), (110.00, 85.50), (160.00, 120.75),
    (200.50, 150.00), (250.75, 175.50), (300.25, 225.00),
    (135.00, 95.00), (165.00, 115.50), (280.00, 200.00),
    (350.00, 250.00),
]
for i, (paid, due) in enumerate(change_cases, 1):
    DECIMAL.append(compute(
        f"DEC-CHANGE-{i:03d}", "calculate_change", "decimal.money",
        [("L-PAID", "PIC S9(6)V99"), ("L-DUE", "PIC S9(6)V99")],
        "PIC S9(6)V99",
        f"Change: {paid} - {due}.",
        "L-PAID - L-DUE",
        {"inputs": {"L-PAID": paid, "L-DUE": due},
         "expect": calculate_change(paid, due, 2)}
    ))


if __name__ == "__main__":
    # ────────────────────────────────────────────────────────────────
    # VALIDAZIONE BATCH: tutti gli archetipi generati
    # ────────────────────────────────────────────────────────────────

    print(f"\nTotal items in DECIMAL list: {len(DECIMAL)}")
    print("\nValidating all items in batches of 50...")

    total_pass = 0
    categories = {
        "arithmetic": 0, "percentage": 0, "aggregate": 0,
        "conversion": 0, "money": 0,
    }

    for idx, spec in enumerate(DECIMAL, 1):
        ok, msg = run_one(spec)
        if ok:
            total_pass += 1
            # Categoria per breakdown
            domain = spec.get("domain", "unknown")
            for cat in categories:
                if cat in domain:
                    categories[cat] += 1
                    break

        if idx % 50 == 0:
            print(f"  {idx:4d} items validated... ({total_pass} passed so far)")

    # Resoconto finale
    print("\n" + "=" * 70)
    print(f"VALIDAZIONE COMPLETATA: {total_pass}/{len(DECIMAL)} archetipi validati")
    print("=" * 70)
    print("\nBreakdown per categoria:")
    for cat, count in categories.items():
        print(f"  {cat:15s}: {count:3d} items")

    if total_pass == len(DECIMAL):
        print(f"\n✓ Tutti {len(DECIMAL)} archetipi PASS")
    else:
        fail_count = len(DECIMAL) - total_pass
        print(f"\n⚠  {fail_count} archetipi FAIL (rivalidazione per traccia dettagliata)")
        # Rivalidazione per traccia dei FAIL
        print("\n" + "=" * 70)
        print("DETTAGLIO FAIL (rivalidazione)")
        print("=" * 70)
        fails_detail = []
        for spec in DECIMAL:
            ok, msg = run_one(spec)
            if not ok:
                fails_detail.append((spec["program_id"], msg[:120]))

        for pid, msg in fails_detail:
            print(f"  {pid:30s} | {msg}")
