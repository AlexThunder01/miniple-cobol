"""
Pool di task + soluzioni autorate a mano (da Claude) in formato COBOLEval.

Filosofia (dalla spec utente):
  - TASK PRIMA DELLE SOLUZIONI: dominî distinti, 1 sola soluzione per task →
    niente set fisso di poche categorie ricorrenti (mode collapse). I builder
    riducono SOLO il boilerplate; la logica di ogni funzione è distinta.
  - NIENTE HumanEval/MBPP come fonte: task di dominio business/utility. Il
    decontam guard verifica comunque ogni output.
  - REGOLE GnuCOBOL: ogni variabile in WORKING-STORAGE, no IBM/CICS/SQL,
    FUNCTION INTEGER-PART/COMPUTE ROUNDED, PIC <= 18 cifre, no nested, no COPY,
    GOBACK + END PROGRAM.

Ogni voce ha un campo `test` per il gate runtime (vedi harness.py).
"""
from __future__ import annotations

from builders import compute, custom, reduce_arr, scan_str, spec

I  = "PIC S9(9)"      # intero con segno
U  = "PIC 9(9)"       # intero senza segno
F  = "COMP-2"         # virgola mobile

PROGRAMS: list[dict] = []
A = PROGRAMS.append


# ╔══════════════════════════════════════════════════════════════════════════╗
# ║ FINANZA / FISCALE / RETAIL                                                ║
# ╚══════════════════════════════════════════════════════════════════════════╝

A(compute("COMPOUND-INTEREST", "compound_interest", "finance",
    [("L-PRINCIPAL", F), ("L-RATE", F), ("L-YEARS", "PIC 9(4)")], F,
    ["Return principal compounded yearly at rate (a fraction) for years.",
     ">>> compound_interest(1000.0, 0.05, 2)", "1102.5"],
    "L-PRINCIPAL * (1 + L-RATE) ** L-YEARS",
    {"inputs": {"L-PRINCIPAL": 1000, "L-RATE": 0.05, "L-YEARS": 2}, "expect": "1102.5"}))

A(compute("SIMPLE-INTEREST", "simple_interest", "finance",
    [("L-PRINCIPAL", F), ("L-RATE", F), ("L-YEARS", F)], F,
    ["Return simple interest = principal * rate * years (rate a fraction).",
     ">>> simple_interest(1000.0, 0.05, 3)", "150.0"],
    "L-PRINCIPAL * L-RATE * L-YEARS",
    {"inputs": {"L-PRINCIPAL": 1000, "L-RATE": 0.05, "L-YEARS": 3}, "expect": "150"}))

A(compute("VAT-AMOUNT", "vat_amount", "tax",
    [("L-NET", F), ("L-RATE-PCT", F)], F,
    ["Return the VAT amount for a net price given a percentage rate.",
     ">>> vat_amount(200.0, 22.0)", "44.0"],
    "L-NET * L-RATE-PCT / 100",
    {"inputs": {"L-NET": 200, "L-RATE-PCT": 22}, "expect": "44"}))

A(compute("GROSS-FROM-NET", "gross_from_net", "tax",
    [("L-NET", F), ("L-VAT-PCT", F)], F,
    ["Return the gross price from a net price plus a VAT percentage.",
     ">>> gross_from_net(100.0, 22.0)", "122.0"],
    "L-NET * (1 + L-VAT-PCT / 100)",
    {"inputs": {"L-NET": 100, "L-VAT-PCT": 22}, "expect": "122"}))

A(compute("NET-PAY", "net_pay", "payroll",
    [("L-GROSS", F), ("L-TAX-PCT", F)], F,
    ["Return net pay after subtracting a flat tax percentage from gross.",
     ">>> net_pay(2000.0, 25.0)", "1500.0"],
    "L-GROSS - (L-GROSS * L-TAX-PCT / 100)",
    {"inputs": {"L-GROSS": 2000, "L-TAX-PCT": 25}, "expect": "1500"}))

A(compute("APPLY-DISCOUNT", "apply_discount", "retail",
    [("L-PRICE", F), ("L-PCT", F)], F,
    ["Return the price after applying a percentage discount.",
     ">>> apply_discount(80.0, 25.0)", "60.0"],
    "L-PRICE * (1 - L-PCT / 100)",
    {"inputs": {"L-PRICE": 80, "L-PCT": 25}, "expect": "60"}))

A(compute("DISCOUNT-AMOUNT", "discount_amount", "retail",
    [("L-PRICE", F), ("L-PCT", F)], F,
    ["Return the money saved by a percentage discount on a price.",
     ">>> discount_amount(80.0, 25.0)", "20.0"],
    "L-PRICE * L-PCT / 100",
    {"inputs": {"L-PRICE": 80, "L-PCT": 25}, "expect": "20"}))

A(compute("MARKUP-PRICE", "markup_price", "retail",
    [("L-COST", F), ("L-PCT", F)], F,
    ["Return the selling price after adding a markup percentage to cost.",
     ">>> markup_price(80.0, 25.0)", "100.0"],
    "L-COST * (1 + L-PCT / 100)",
    {"inputs": {"L-COST": 80, "L-PCT": 25}, "expect": "100"}))

A(compute("TIP-AMOUNT", "tip_amount", "finance",
    [("L-BILL", F), ("L-PCT", F)], F,
    ["Return the tip for a bill given a tip percentage.",
     ">>> tip_amount(50.0, 20.0)", "10.0"],
    "L-BILL * L-PCT / 100",
    {"inputs": {"L-BILL": 50, "L-PCT": 20}, "expect": "10"}))

A(compute("PERCENT-OF", "percent_of", "finance",
    [("L-WHOLE", F), ("L-PCT", F)], F,
    ["Return pct percent of whole.",
     ">>> percent_of(200.0, 15.0)", "30.0"],
    "L-WHOLE * L-PCT / 100",
    {"inputs": {"L-WHOLE": 200, "L-PCT": 15}, "expect": "30"}))

A(compute("PERCENT-CHANGE", "percent_change", "finance",
    [("L-OLD", F), ("L-NEW", F)], F,
    ["Return the percentage change from old to new value.",
     ">>> percent_change(50.0, 75.0)", "50.0"],
    "(L-NEW - L-OLD) / L-OLD * 100",
    {"inputs": {"L-OLD": 50, "L-NEW": 75}, "expect": "50"}))

A(compute("TOTAL-VALUE", "total_value", "inventory",
    [("L-QTY", U), ("L-PRICE", F)], F,
    ["Return the total value of qty units at a unit price.",
     ">>> total_value(12, 2.5)", "30.0"],
    "L-QTY * L-PRICE",
    {"inputs": {"L-QTY": 12, "L-PRICE": 2.5}, "expect": "30"}))

A(custom("SHIP-COST", "ship_cost", "shipping",
    [("L-WEIGHT", F)], F,
    ["Return shipping cost by weight tier (kg): <=1:5, <=5:10, <=20:25, else 50.",
     ">>> ship_cost(3.0)", "10.0"],
    """\
           EVALUATE TRUE
               WHEN L-WEIGHT <= 1
                   MOVE 5 TO RESULT
               WHEN L-WEIGHT <= 5
                   MOVE 10 TO RESULT
               WHEN L-WEIGHT <= 20
                   MOVE 25 TO RESULT
               WHEN OTHER
                   MOVE 50 TO RESULT
           END-EVALUATE""",
    {"inputs": {"L-WEIGHT": 3}, "expect": "10"}))

A(custom("REORDER-QTY", "reorder_qty", "inventory",
    [("L-ONHAND", "PIC S9(6)"), ("L-MIN", "PIC S9(6)"), ("L-MAX", "PIC S9(6)")],
    "PIC S9(6)",
    ["If on-hand stock is below the reorder point, order enough to reach the",
     "target level; otherwise order nothing.",
     ">>> reorder_qty(3, 5, 20)", "17"],
    """\
           IF L-ONHAND < L-MIN
               COMPUTE RESULT = L-MAX - L-ONHAND
           ELSE
               MOVE 0 TO RESULT
           END-IF""",
    {"inputs": {"L-ONHAND": 3, "L-MIN": 5, "L-MAX": 20}, "expect": "17"}))


# ╔══════════════════════════════════════════════════════════════════════════╗
# ║ CONVERSIONI DI UNITÀ                                                      ║
# ╚══════════════════════════════════════════════════════════════════════════╝

A(compute("C-TO-F", "c_to_f", "temperature", [("L-CELSIUS", F)], F,
    ["Convert Celsius to Fahrenheit.", ">>> c_to_f(100.0)", "212.0"],
    "L-CELSIUS * 9 / 5 + 32", {"inputs": {"L-CELSIUS": 100}, "expect": "212"}))

A(compute("F-TO-C", "f_to_c", "temperature", [("L-FAHR", F)], F,
    ["Convert Fahrenheit to Celsius.", ">>> f_to_c(212.0)", "100.0"],
    "(L-FAHR - 32) * 5 / 9", {"inputs": {"L-FAHR": 212}, "expect": "100"}))

A(compute("C-TO-KELVIN", "c_to_kelvin", "temperature", [("L-CELSIUS", F)], F,
    ["Convert Celsius to Kelvin.", ">>> c_to_kelvin(0.0)", "273.15"],
    "L-CELSIUS + 273.15", {"inputs": {"L-CELSIUS": 0}, "expect": "273.15"}))

A(compute("KM-TO-MILES", "km_to_miles", "units", [("L-KM", F)], F,
    ["Convert kilometres to miles.", ">>> km_to_miles(10.0)", "6.21371"],
    "L-KM * 0.621371", {"inputs": {"L-KM": 10}, "expect": "6.21371"}))

A(compute("MILES-TO-KM", "miles_to_km", "units", [("L-MILES", F)], F,
    ["Convert miles to kilometres.", ">>> miles_to_km(10.0)", "16.0934"],
    "L-MILES * 1.60934", {"inputs": {"L-MILES": 10}, "expect": "16.0934"}))

A(compute("KG-TO-LB", "kg_to_lb", "units", [("L-KG", F)], F,
    ["Convert kilograms to pounds.", ">>> kg_to_lb(10.0)", "22.0462"],
    "L-KG * 2.20462", {"inputs": {"L-KG": 10}, "expect": "22.0462"}))

A(compute("LB-TO-KG", "lb_to_kg", "units", [("L-LB", F)], F,
    ["Convert pounds to kilograms.", ">>> lb_to_kg(22.0462)", "10.0"],
    "L-LB / 2.20462", {"inputs": {"L-LB": 22.0462}, "expect": "10"}))

A(compute("M-TO-FT", "meters_to_feet", "units", [("L-METERS", F)], F,
    ["Convert metres to feet.", ">>> meters_to_feet(10.0)", "32.8084"],
    "L-METERS * 3.28084", {"inputs": {"L-METERS": 10}, "expect": "32.8084"}))

A(compute("BYTES-TO-KB", "bytes_to_kb", "units", [("L-BYTES", U)], F,
    ["Convert a byte count to kilobytes (1 KB = 1024 bytes).",
     ">>> bytes_to_kb(2048)", "2.0"],
    "L-BYTES / 1024", {"inputs": {"L-BYTES": 2048}, "expect": "2"}))

A(compute("MIN-TO-SEC", "minutes_to_seconds", "units", [("L-MIN", U)], U,
    ["Convert minutes to seconds.", ">>> minutes_to_seconds(5)", "300"],
    "L-MIN * 60", {"inputs": {"L-MIN": 5}, "expect": "300"}))

A(compute("HOURS-TO-MIN", "hours_to_minutes", "units", [("L-HOURS", U)], U,
    ["Convert hours to minutes.", ">>> hours_to_minutes(3)", "180"],
    "L-HOURS * 60", {"inputs": {"L-HOURS": 3}, "expect": "180"}))

A(compute("HMS-TO-SEC", "hms_to_seconds", "units",
    [("L-H", "PIC 9(4)"), ("L-M", "PIC 9(2)"), ("L-S", "PIC 9(2)")], U,
    ["Convert hours, minutes, seconds to total seconds.",
     ">>> hms_to_seconds(1, 1, 1)", "3661"],
    "L-H * 3600 + L-M * 60 + L-S",
    {"inputs": {"L-H": 1, "L-M": 1, "L-S": 1}, "expect": "3661"}))


# ╔══════════════════════════════════════════════════════════════════════════╗
# ║ GEOMETRIA                                                                 ║
# ╚══════════════════════════════════════════════════════════════════════════╝

A(compute("RECT-PERIMETER", "rect_perimeter", "geometry",
    [("L-WIDTH", F), ("L-HEIGHT", F)], F,
    ["Return the perimeter of a rectangle.", ">>> rect_perimeter(10.0, 4.0)", "28.0"],
    "2 * (L-WIDTH + L-HEIGHT)", {"inputs": {"L-WIDTH": 10, "L-HEIGHT": 4}, "expect": "28"}))

A(compute("RECT-AREA", "rect_area", "geometry",
    [("L-WIDTH", F), ("L-HEIGHT", F)], F,
    ["Return the area of a rectangle.", ">>> rect_area(10.0, 4.0)", "40.0"],
    "L-WIDTH * L-HEIGHT", {"inputs": {"L-WIDTH": 10, "L-HEIGHT": 4}, "expect": "40"}))

A(compute("SQUARE-AREA", "square_area", "geometry", [("L-SIDE", F)], F,
    ["Return the area of a square.", ">>> square_area(5.0)", "25.0"],
    "L-SIDE * L-SIDE", {"inputs": {"L-SIDE": 5}, "expect": "25"}))

A(compute("SQUARE-PERIM", "square_perimeter", "geometry", [("L-SIDE", F)], F,
    ["Return the perimeter of a square.", ">>> square_perimeter(5.0)", "20.0"],
    "4 * L-SIDE", {"inputs": {"L-SIDE": 5}, "expect": "20"}))

A(compute("CIRCLE-AREA", "circle_area", "geometry", [("L-R", F)], F,
    ["Return the area of a circle.", ">>> circle_area(2.0)", "12.5664"],
    "3.14159265 * L-R * L-R", {"inputs": {"L-R": 2}, "expect": "12.5664"}))

A(compute("CIRCLE-CIRCUM", "circle_circumference", "geometry", [("L-R", F)], F,
    ["Return the circumference of a circle.", ">>> circle_circumference(2.0)", "12.5664"],
    "2 * 3.14159265 * L-R", {"inputs": {"L-R": 2}, "expect": "12.5664"}))

A(compute("CUBE-VOLUME", "cube_volume", "geometry", [("L-SIDE", F)], F,
    ["Return the volume of a cube.", ">>> cube_volume(3.0)", "27.0"],
    "L-SIDE ** 3", {"inputs": {"L-SIDE": 3}, "expect": "27"}))

A(compute("CUBE-SURFACE", "cube_surface", "geometry", [("L-SIDE", F)], F,
    ["Return the surface area of a cube.", ">>> cube_surface(3.0)", "54.0"],
    "6 * L-SIDE * L-SIDE", {"inputs": {"L-SIDE": 3}, "expect": "54"}))

A(compute("SPHERE-VOLUME", "sphere_volume", "geometry", [("L-R", F)], F,
    ["Return the volume of a sphere.", ">>> sphere_volume(3.0)", "113.097"],
    "4.0 / 3.0 * 3.14159265 * L-R ** 3", {"inputs": {"L-R": 3}, "expect": "113.097"}))

A(compute("CYLINDER-VOLUME", "cylinder_volume", "geometry",
    [("L-R", F), ("L-H", F)], F,
    ["Return the volume of a cylinder.", ">>> cylinder_volume(2.0, 5.0)", "62.832"],
    "3.14159265 * L-R * L-R * L-H", {"inputs": {"L-R": 2, "L-H": 5}, "expect": "62.832"}))

A(compute("TRAPEZOID-AREA", "trapezoid_area", "geometry",
    [("L-A", F), ("L-B", F), ("L-H", F)], F,
    ["Return the area of a trapezoid with parallel sides a, b and height h.",
     ">>> trapezoid_area(4.0, 6.0, 2.0)", "10.0"],
    "(L-A + L-B) / 2 * L-H", {"inputs": {"L-A": 4, "L-B": 6, "L-H": 2}, "expect": "10"}))

A(compute("HYPOTENUSE", "hypotenuse", "geometry", [("L-A", F), ("L-B", F)], F,
    ["Return the hypotenuse of a right triangle with legs a and b.",
     ">>> hypotenuse(3.0, 4.0)", "5.0"],
    "FUNCTION SQRT(L-A * L-A + L-B * L-B)",
    {"inputs": {"L-A": 3, "L-B": 4}, "expect": "5"}))

A(compute("TRIANGLE-PERIMETER", "triangle_perimeter", "geometry",
    [("L-A", F), ("L-B", F), ("L-C", F)], F,
    ["Return the perimeter of a triangle from its three sides.",
     ">>> triangle_perimeter(3.0, 4.0, 5.0)", "12.0"],
    "L-A + L-B + L-C", {"inputs": {"L-A": 3, "L-B": 4, "L-C": 5}, "expect": "12"}))


# ╔══════════════════════════════════════════════════════════════════════════╗
# ║ GEOGRAFIA / FISICA                                                        ║
# ╚══════════════════════════════════════════════════════════════════════════╝

A(custom("MANHATTAN-DIST", "manhattan_dist", "geography",
    [("L-X1", I), ("L-Y1", I), ("L-X2", I), ("L-Y2", I)], "PIC 9(10)",
    ["Return the Manhattan distance between two grid points.",
     ">>> manhattan_dist(0, 0, 3, 4)", "7"],
    """\
           COMPUTE RESULT =
               FUNCTION ABS(L-X1 - L-X2) + FUNCTION ABS(L-Y1 - L-Y2)""",
    {"inputs": {"L-X1": 0, "L-Y1": 0, "L-X2": 3, "L-Y2": 4}, "expect": "7"}))

A(custom("CHEBYSHEV-DIST", "chebyshev_dist", "geography",
    [("L-X1", I), ("L-Y1", I), ("L-X2", I), ("L-Y2", I)], "PIC 9(10)",
    ["Return the Chebyshev (chessboard) distance between two grid points.",
     ">>> chebyshev_dist(0, 0, 3, 4)", "4"],
    """\
           COMPUTE RESULT = FUNCTION MAX(
               FUNCTION ABS(L-X1 - L-X2),
               FUNCTION ABS(L-Y1 - L-Y2))""",
    {"inputs": {"L-X1": 0, "L-Y1": 0, "L-X2": 3, "L-Y2": 4}, "expect": "4"}))

A(compute("EUCLID-DIST-SQ", "euclid_dist_sq", "geography",
    [("L-X1", I), ("L-Y1", I), ("L-X2", I), ("L-Y2", I)], "PIC 9(12)",
    ["Return the squared Euclidean distance between two points.",
     ">>> euclid_dist_sq(0, 0, 3, 4)", "25"],
    "(L-X1 - L-X2) ** 2 + (L-Y1 - L-Y2) ** 2",
    {"inputs": {"L-X1": 0, "L-Y1": 0, "L-X2": 3, "L-Y2": 4}, "expect": "25"}))

A(custom("EUCLID-DIST", "euclid_dist", "geography",
    [("L-X1", F), ("L-Y1", F), ("L-X2", F), ("L-Y2", F)], F,
    ["Return the Euclidean distance between two points.",
     ">>> euclid_dist(0.0, 0.0, 3.0, 4.0)", "5.0"],
    """\
           COMPUTE RESULT =
               FUNCTION SQRT((L-X1 - L-X2) ** 2 + (L-Y1 - L-Y2) ** 2)""",
    {"inputs": {"L-X1": 0, "L-Y1": 0, "L-X2": 3, "L-Y2": 4}, "expect": "5"}))

A(compute("SPEED", "speed", "physics", [("L-DIST", F), ("L-TIME", F)], F,
    ["Return speed = distance / time.", ">>> speed(100.0, 4.0)", "25.0"],
    "L-DIST / L-TIME", {"inputs": {"L-DIST": 100, "L-TIME": 4}, "expect": "25"}))

A(compute("KINETIC-ENERGY", "kinetic_energy", "physics",
    [("L-MASS", F), ("L-VEL", F)], F,
    ["Return kinetic energy = 0.5 * mass * velocity^2.",
     ">>> kinetic_energy(2.0, 3.0)", "9.0"],
    "0.5 * L-MASS * L-VEL * L-VEL",
    {"inputs": {"L-MASS": 2, "L-VEL": 3}, "expect": "9"}))

A(compute("BMI", "bmi", "health", [("L-WEIGHT", F), ("L-HEIGHT", F)], F,
    ["Return the body mass index for weight (kg) and height (m).",
     ">>> bmi(72.0, 1.8)", "22.222"],
    "L-WEIGHT / (L-HEIGHT * L-HEIGHT)",
    {"inputs": {"L-WEIGHT": 72, "L-HEIGHT": 1.8}, "expect": "22.222"}))

A(compute("RGB-TO-GRAY", "rgb_to_gray", "color",
    [("L-R", "PIC 9(3)"), ("L-G", "PIC 9(3)"), ("L-B", "PIC 9(3)")], "PIC 9(3)",
    ["Return the average-grey level of an RGB colour.",
     ">>> rgb_to_gray(100, 150, 200)", "150"],
    "(L-R + L-G + L-B) / 3",
    {"inputs": {"L-R": 100, "L-G": 150, "L-B": 200}, "expect": "150"}))


# ╔══════════════════════════════════════════════════════════════════════════╗
# ║ MATEMATICA SCALARE                                                        ║
# ╚══════════════════════════════════════════════════════════════════════════╝

A(compute("ABS-DIFF", "abs_diff", "math", [("L-A", I), ("L-B", I)], "PIC 9(10)",
    ["Return the absolute difference of two integers.", ">>> abs_diff(3, 8)", "5"],
    "FUNCTION ABS(L-A - L-B)", {"inputs": {"L-A": 3, "L-B": 8}, "expect": "5"}))

A(compute("AVERAGE-TWO", "average_two", "math", [("L-A", I), ("L-B", I)], F,
    ["Return the average of two numbers.", ">>> average_two(3, 8)", "5.5"],
    "(L-A + L-B) / 2", {"inputs": {"L-A": 3, "L-B": 8}, "expect": "5.5"}))

A(compute("AVERAGE-THREE", "average_three", "math",
    [("L-A", I), ("L-B", I), ("L-C", I)], F,
    ["Return the average of three numbers.", ">>> average_three(3, 4, 5)", "4.0"],
    "(L-A + L-B + L-C) / 3", {"inputs": {"L-A": 3, "L-B": 4, "L-C": 5}, "expect": "4"}))

A(compute("MAX-TWO", "max_two", "math", [("L-A", I), ("L-B", I)], I,
    ["Return the larger of two integers.", ">>> max_two(3, 8)", "8"],
    "FUNCTION MAX(L-A, L-B)", {"inputs": {"L-A": 3, "L-B": 8}, "expect": "8"}))

A(compute("MIN-TWO", "min_two", "math", [("L-A", I), ("L-B", I)], I,
    ["Return the smaller of two integers.", ">>> min_two(3, 8)", "3"],
    "FUNCTION MIN(L-A, L-B)", {"inputs": {"L-A": 3, "L-B": 8}, "expect": "3"}))

A(compute("MAX-THREE", "max_three", "math",
    [("L-A", I), ("L-B", I), ("L-C", I)], I,
    ["Return the largest of three integers.", ">>> max_three(3, 8, 5)", "8"],
    "FUNCTION MAX(L-A, L-B, L-C)", {"inputs": {"L-A": 3, "L-B": 8, "L-C": 5}, "expect": "8"}))

A(compute("SQUARE", "square", "math", [("L-N", I)], "PIC S9(18)",
    ["Return the square of an integer.", ">>> square(7)", "49"],
    "L-N * L-N", {"inputs": {"L-N": 7}, "expect": "49"}))

A(compute("CUBE", "cube", "math", [("L-N", I)], "PIC S9(18)",
    ["Return the cube of an integer.", ">>> cube(3)", "27"],
    "L-N ** 3", {"inputs": {"L-N": 3}, "expect": "27"}))

A(compute("IS-EVEN", "is_even", "math", [("L-N", U)], "PIC 9",
    ["Return 1 if n is even, else 0.", ">>> is_even(4)", "1"],
    "1 - FUNCTION MOD(L-N, 2)", {"inputs": {"L-N": 4}, "expect": "1"}))

A(compute("IS-ODD", "is_odd", "math", [("L-N", U)], "PIC 9",
    ["Return 1 if n is odd, else 0.", ">>> is_odd(3)", "1"],
    "FUNCTION MOD(L-N, 2)", {"inputs": {"L-N": 3}, "expect": "1"}))

A(compute("TRIANGULAR", "triangular_number", "math", [("L-N", U)], "PIC 9(18)",
    ["Return the n-th triangular number 1+2+...+n.", ">>> triangular_number(5)", "15"],
    "L-N * (L-N + 1) / 2", {"inputs": {"L-N": 5}, "expect": "15"}))

A(compute("POWER-INT", "power_int", "math",
    [("L-BASE", I), ("L-EXP", "PIC 9(4)")], "PIC S9(18)",
    ["Return base raised to a non-negative integer exponent.",
     ">>> power_int(2, 10)", "1024"],
    "L-BASE ** L-EXP", {"inputs": {"L-BASE": 2, "L-EXP": 10}, "expect": "1024"}))

A(custom("CLAMP", "clamp", "math",
    [("L-VALUE", I), ("L-LO", I), ("L-HI", I)], I,
    ["Clamp value into the closed range [lo, hi].", ">>> clamp(15, 1, 10)", "10"],
    """\
           IF L-VALUE < L-LO
               MOVE L-LO TO RESULT
           ELSE
               IF L-VALUE > L-HI
                   MOVE L-HI TO RESULT
               ELSE
                   MOVE L-VALUE TO RESULT
               END-IF
           END-IF""",
    {"inputs": {"L-VALUE": 15, "L-LO": 1, "L-HI": 10}, "expect": "10"}))

A(custom("SIGN", "sign", "math", [("L-N", I)], I,
    ["Return -1, 0 or 1 according to the sign of n.", ">>> sign(-5)", "-1"],
    """\
           EVALUATE TRUE
               WHEN L-N > 0
                   MOVE 1 TO RESULT
               WHEN L-N < 0
                   MOVE -1 TO RESULT
               WHEN OTHER
                   MOVE 0 TO RESULT
           END-EVALUATE""",
    {"inputs": {"L-N": -5}, "expect": "-1"}))

A(custom("IN-RANGE", "in_range", "math",
    [("L-X", I), ("L-LO", I), ("L-HI", I)], "PIC 9",
    ["Return 1 if lo <= x <= hi, else 0.", ">>> in_range(5, 1, 10)", "1"],
    """\
           IF L-X >= L-LO AND L-X <= L-HI
               MOVE 1 TO RESULT
           ELSE
               MOVE 0 TO RESULT
           END-IF""",
    {"inputs": {"L-X": 5, "L-LO": 1, "L-HI": 10}, "expect": "1"}))

A(custom("IS-DIVISIBLE", "is_divisible", "math",
    [("L-N", U), ("L-D", U)], "PIC 9",
    ["Return 1 if n is divisible by d, else 0.", ">>> is_divisible(12, 4)", "1"],
    """\
           IF FUNCTION MOD(L-N, L-D) = 0
               MOVE 1 TO RESULT
           ELSE
               MOVE 0 TO RESULT
           END-IF""",
    {"inputs": {"L-N": 12, "L-D": 4}, "expect": "1"}))


# ╔══════════════════════════════════════════════════════════════════════════╗
# ║ TEORIA DEI NUMERI                                                         ║
# ╚══════════════════════════════════════════════════════════════════════════╝

A(custom("COUNT-DIVISORS", "count_divisors", "number_theory",
    [("L-N", "PIC 9(7)")], "PIC 9(7)",
    ["Return how many positive integers divide n exactly.",
     ">>> count_divisors(12)", "6"],
    """\
           MOVE 0 TO RESULT
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-N
               IF FUNCTION MOD(L-N, WS-I) = 0
                   ADD 1 TO RESULT
               END-IF
           END-PERFORM""",
    {"inputs": {"L-N": 12}, "expect": "6"},
    ws=["       01 WS-I   PIC 9(7)."]))

A(custom("SUM-DIVISORS", "sum_divisors", "number_theory",
    [("L-N", "PIC 9(7)")], "PIC 9(9)",
    ["Return the sum of all positive divisors of n.",
     ">>> sum_divisors(12)", "28"],
    """\
           MOVE 0 TO RESULT
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-N
               IF FUNCTION MOD(L-N, WS-I) = 0
                   ADD WS-I TO RESULT
               END-IF
           END-PERFORM""",
    {"inputs": {"L-N": 12}, "expect": "28"},
    ws=["       01 WS-I   PIC 9(7)."]))

A(custom("IS-PERFECT", "is_perfect", "number_theory",
    [("L-N", "PIC 9(7)")], "PIC 9",
    ["Return 1 if n equals the sum of its proper divisors, else 0.",
     ">>> is_perfect(28)", "1"],
    """\
           MOVE 0 TO WS-S
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I >= L-N
               IF FUNCTION MOD(L-N, WS-I) = 0
                   ADD WS-I TO WS-S
               END-IF
           END-PERFORM
           IF WS-S = L-N
               MOVE 1 TO RESULT
           ELSE
               MOVE 0 TO RESULT
           END-IF""",
    {"inputs": {"L-N": 28}, "expect": "1"},
    ws=["       01 WS-I   PIC 9(7).", "       01 WS-S   PIC 9(9)."]))

A(custom("PRIME-FLAG", "prime_flag", "number_theory",
    [("L-N", "PIC 9(9)")], "PIC 9",
    ["Return 1 if n is a prime number, else 0.", ">>> prime_flag(7)", "1"],
    """\
           IF L-N < 2
               MOVE 0 TO RESULT
               GOBACK
           END-IF
           MOVE 1 TO RESULT
           PERFORM VARYING WS-I FROM 2 BY 1 UNTIL WS-I * WS-I > L-N
               IF FUNCTION MOD(L-N, WS-I) = 0
                   MOVE 0 TO RESULT
               END-IF
           END-PERFORM""",
    {"inputs": {"L-N": 7}, "expect": "1"},
    ws=["       01 WS-I   PIC 9(9)."]))

A(custom("COUNT-PRIMES-UPTO", "count_primes_upto", "number_theory",
    [("L-N", "PIC 9(5)")], "PIC 9(5)",
    ["Return how many prime numbers are <= n.", ">>> count_primes_upto(10)", "4"],
    """\
           MOVE 0 TO RESULT
           PERFORM VARYING WS-N FROM 2 BY 1 UNTIL WS-N > L-N
               MOVE 1 TO WS-PRIME
               PERFORM VARYING WS-I FROM 2 BY 1 UNTIL WS-I * WS-I > WS-N
                   IF FUNCTION MOD(WS-N, WS-I) = 0
                       MOVE 0 TO WS-PRIME
                   END-IF
               END-PERFORM
               ADD WS-PRIME TO RESULT
           END-PERFORM""",
    {"inputs": {"L-N": 10}, "expect": "4"},
    ws=["       01 WS-N     PIC 9(5).",
        "       01 WS-I     PIC 9(5).",
        "       01 WS-PRIME PIC 9."]))

A(custom("FACTORIAL-OF", "factorial_of", "number_theory",
    [("L-N", "PIC 9(2)")], "PIC 9(18)",
    ["Return n! (the factorial of n).", ">>> factorial_of(5)", "120"],
    """\
           MOVE 1 TO RESULT
           PERFORM VARYING WS-I FROM 2 BY 1 UNTIL WS-I > L-N
               COMPUTE RESULT = RESULT * WS-I
           END-PERFORM""",
    {"inputs": {"L-N": 5}, "expect": "120"},
    ws=["       01 WS-I   PIC 9(2)."]))

A(custom("GCD-TWO", "gcd_two", "number_theory",
    [("L-A", "PIC 9(9)"), ("L-B", "PIC 9(9)")], "PIC 9(9)",
    ["Return the greatest common divisor of a and b (Euclid).",
     ">>> gcd_two(12, 18)", "6"],
    """\
           MOVE L-A TO WS-A
           MOVE L-B TO WS-B
           PERFORM UNTIL WS-B = 0
               MOVE WS-B TO WS-T
               COMPUTE WS-B = FUNCTION MOD(WS-A, WS-B)
               MOVE WS-T TO WS-A
           END-PERFORM
           MOVE WS-A TO RESULT""",
    {"inputs": {"L-A": 12, "L-B": 18}, "expect": "6"},
    ws=["       01 WS-A   PIC 9(9).",
        "       01 WS-B   PIC 9(9).",
        "       01 WS-T   PIC 9(9)."]))

A(custom("LCM-TWO", "lcm_two", "number_theory",
    [("L-A", "PIC 9(6)"), ("L-B", "PIC 9(6)")], "PIC 9(12)",
    ["Return the least common multiple of a and b.", ">>> lcm_two(4, 6)", "12"],
    """\
           MOVE L-A TO WS-A
           MOVE L-B TO WS-B
           PERFORM UNTIL WS-B = 0
               MOVE WS-B TO WS-T
               COMPUTE WS-B = FUNCTION MOD(WS-A, WS-B)
               MOVE WS-T TO WS-A
           END-PERFORM
           COMPUTE RESULT = L-A * L-B / WS-A""",
    {"inputs": {"L-A": 4, "L-B": 6}, "expect": "12"},
    ws=["       01 WS-A   PIC 9(6).",
        "       01 WS-B   PIC 9(6).",
        "       01 WS-T   PIC 9(6)."]))

A(custom("COLLATZ-STEPS", "collatz_steps", "number_theory",
    [("L-N", "PIC 9(9)")], "PIC 9(5)",
    ["Return how many Collatz steps reduce n to 1.",
     ">>> collatz_steps(6)", "8"],
    """\
           MOVE 0 TO RESULT
           MOVE L-N TO WS-N
           PERFORM UNTIL WS-N = 1
               IF FUNCTION MOD(WS-N, 2) = 0
                   DIVIDE WS-N BY 2 GIVING WS-N
               ELSE
                   COMPUTE WS-N = 3 * WS-N + 1
               END-IF
               ADD 1 TO RESULT
           END-PERFORM""",
    {"inputs": {"L-N": 6}, "expect": "8"},
    ws=["       01 WS-N   PIC 9(12)."]))

A(custom("SUM-MULTIPLES", "sum_multiples_below", "number_theory",
    [("L-K", "PIC 9(6)"), ("L-N", "PIC 9(6)")], "PIC 9(12)",
    ["Return the sum of the positive multiples of k strictly below n.",
     ">>> sum_multiples_below(3, 10)", "18"],
    """\
           MOVE 0 TO RESULT
           PERFORM VARYING WS-I FROM L-K BY L-K UNTIL WS-I >= L-N
               ADD WS-I TO RESULT
           END-PERFORM""",
    {"inputs": {"L-K": 3, "L-N": 10}, "expect": "18"},
    ws=["       01 WS-I   PIC 9(6)."]))

A(compute("COUNT-MULTIPLES", "count_multiples", "number_theory",
    [("L-K", U), ("L-N", U)], U,
    ["Return how many multiples of k lie in 1..n.",
     ">>> count_multiples(3, 10)", "3"],
    "L-N / L-K", {"inputs": {"L-K": 3, "L-N": 10}, "expect": "3"}))

A(custom("IS-POWER-OF-TWO", "is_power_of_two", "number_theory",
    [("L-VALUE", "PIC 9(10)")], "PIC 9",
    ["Return 1 if value is a power of two, else 0.",
     ">>> is_power_of_two(16)", "1"],
    """\
           MOVE L-VALUE TO WS-N
           IF WS-N < 1
               MOVE 0 TO RESULT
               GOBACK
           END-IF
           PERFORM UNTIL FUNCTION MOD(WS-N, 2) NOT = 0 OR WS-N = 1
               DIVIDE WS-N BY 2 GIVING WS-N
           END-PERFORM
           IF WS-N = 1
               MOVE 1 TO RESULT
           ELSE
               MOVE 0 TO RESULT
           END-IF""",
    {"inputs": {"L-VALUE": 16}, "expect": "1"},
    ws=["       01 WS-N   PIC 9(12)."]))


# ╔══════════════════════════════════════════════════════════════════════════╗
# ║ CIFRE DI UN NUMERO                                                        ║
# ╚══════════════════════════════════════════════════════════════════════════╝

A(custom("DIGIT-SUM", "digit_sum", "digits", [("L-N", "PIC 9(9)")], "PIC 9(3)",
    ["Return the sum of the decimal digits of n.", ">>> digit_sum(1234)", "10"],
    """\
           MOVE 0 TO RESULT
           MOVE L-N TO WS-N
           PERFORM UNTIL WS-N = 0
               DIVIDE WS-N BY 10 GIVING WS-N REMAINDER WS-D
               ADD WS-D TO RESULT
           END-PERFORM""",
    {"inputs": {"L-N": 1234}, "expect": "10"},
    ws=["       01 WS-N   PIC 9(9).", "       01 WS-D   PIC 9."]))

A(custom("DIGIT-COUNT", "digit_count", "digits", [("L-N", "PIC 9(9)")], "PIC 9(2)",
    ["Return how many decimal digits n has.", ">>> digit_count(1234)", "4"],
    """\
           MOVE 0 TO RESULT
           MOVE L-N TO WS-N
           IF WS-N = 0
               MOVE 1 TO RESULT
               GOBACK
           END-IF
           PERFORM UNTIL WS-N = 0
               DIVIDE WS-N BY 10 GIVING WS-N
               ADD 1 TO RESULT
           END-PERFORM""",
    {"inputs": {"L-N": 1234}, "expect": "4"},
    ws=["       01 WS-N   PIC 9(9)."]))

A(custom("REVERSE-DIGITS", "reverse_digits", "digits",
    [("L-N", "PIC 9(9)")], "PIC 9(9)",
    ["Return the integer with the digits of n reversed.",
     ">>> reverse_digits(1234)", "4321"],
    """\
           MOVE L-N TO WS-N
           MOVE 0 TO WS-R
           PERFORM UNTIL WS-N = 0
               DIVIDE WS-N BY 10 GIVING WS-N REMAINDER WS-D
               COMPUTE WS-R = WS-R * 10 + WS-D
           END-PERFORM
           MOVE WS-R TO RESULT""",
    {"inputs": {"L-N": 1234}, "expect": "4321"},
    ws=["       01 WS-N   PIC 9(9).", "       01 WS-D   PIC 9.",
        "       01 WS-R   PIC 9(9)."]))

A(custom("DIGITAL-ROOT", "digital_root", "digits",
    [("L-N", "PIC 9(9)")], "PIC 9",
    ["Return the repeated digit sum of n until a single digit remains.",
     ">>> digital_root(1234)", "1"],
    """\
           MOVE L-N TO WS-N
           PERFORM UNTIL WS-N < 10
               MOVE 0 TO WS-S
               PERFORM UNTIL WS-N = 0
                   DIVIDE WS-N BY 10 GIVING WS-N REMAINDER WS-D
                   ADD WS-D TO WS-S
               END-PERFORM
               MOVE WS-S TO WS-N
           END-PERFORM
           MOVE WS-N TO RESULT""",
    {"inputs": {"L-N": 1234}, "expect": "1"},
    ws=["       01 WS-N   PIC 9(9).", "       01 WS-D   PIC 9.",
        "       01 WS-S   PIC 9(9)."]))

A(custom("IS-PALINDROME-NUM", "is_palindrome_num", "digits",
    [("L-N", "PIC 9(9)")], "PIC 9",
    ["Return 1 if n reads the same forwards and backwards, else 0.",
     ">>> is_palindrome_num(1221)", "1"],
    """\
           MOVE L-N TO WS-N
           MOVE 0 TO WS-R
           PERFORM UNTIL WS-N = 0
               DIVIDE WS-N BY 10 GIVING WS-N REMAINDER WS-D
               COMPUTE WS-R = WS-R * 10 + WS-D
           END-PERFORM
           IF WS-R = L-N
               MOVE 1 TO RESULT
           ELSE
               MOVE 0 TO RESULT
           END-IF""",
    {"inputs": {"L-N": 1221}, "expect": "1"},
    ws=["       01 WS-N   PIC 9(9).", "       01 WS-D   PIC 9.",
        "       01 WS-R   PIC 9(9)."]))

A(custom("COUNT-DIGIT", "count_digit", "digits",
    [("L-N", "PIC 9(9)"), ("L-D", "PIC 9")], "PIC 9(2)",
    ["Return how many times digit d appears in n.",
     ">>> count_digit(1213, 1)", "2"],
    """\
           MOVE 0 TO RESULT
           MOVE L-N TO WS-N
           PERFORM UNTIL WS-N = 0
               DIVIDE WS-N BY 10 GIVING WS-N REMAINDER WS-R
               IF WS-R = L-D
                   ADD 1 TO RESULT
               END-IF
           END-PERFORM""",
    {"inputs": {"L-N": 1213, "L-D": 1}, "expect": "2"},
    ws=["       01 WS-N   PIC 9(9).", "       01 WS-R   PIC 9."]))

A(custom("MAX-DIGIT", "max_digit", "digits", [("L-N", "PIC 9(9)")], "PIC 9",
    ["Return the largest decimal digit of n.", ">>> max_digit(1934)", "9"],
    """\
           MOVE 0 TO RESULT
           MOVE L-N TO WS-N
           PERFORM UNTIL WS-N = 0
               DIVIDE WS-N BY 10 GIVING WS-N REMAINDER WS-D
               IF WS-D > RESULT
                   MOVE WS-D TO RESULT
               END-IF
           END-PERFORM""",
    {"inputs": {"L-N": 1934}, "expect": "9"},
    ws=["       01 WS-N   PIC 9(9).", "       01 WS-D   PIC 9."]))

A(custom("MIN-DIGIT", "min_digit", "digits", [("L-N", "PIC 9(9)")], "PIC 9",
    ["Return the smallest decimal digit of n.", ">>> min_digit(1934)", "1"],
    """\
           MOVE 9 TO RESULT
           MOVE L-N TO WS-N
           PERFORM UNTIL WS-N = 0
               DIVIDE WS-N BY 10 GIVING WS-N REMAINDER WS-D
               IF WS-D < RESULT
                   MOVE WS-D TO RESULT
               END-IF
           END-PERFORM""",
    {"inputs": {"L-N": 1934}, "expect": "1"},
    ws=["       01 WS-N   PIC 9(9).", "       01 WS-D   PIC 9."]))


# ╔══════════════════════════════════════════════════════════════════════════╗
# ║ BIT / ENCODING                                                            ║
# ╚══════════════════════════════════════════════════════════════════════════╝

A(custom("POPCOUNT", "popcount", "bits", [("L-VALUE", "PIC 9(10)")], "PIC 9(3)",
    ["Return the number of 1 bits in the binary form of value.",
     ">>> popcount(13)", "3"],
    """\
           MOVE 0 TO RESULT
           MOVE L-VALUE TO WS-N
           PERFORM UNTIL WS-N = 0
               DIVIDE WS-N BY 2 GIVING WS-N REMAINDER WS-R
               IF WS-R = 1
                   ADD 1 TO RESULT
               END-IF
           END-PERFORM""",
    {"inputs": {"L-VALUE": 13}, "expect": "3"},
    ws=["       01 WS-N   PIC 9(10).", "       01 WS-R   PIC 9."]))

A(custom("COUNT-TRAILING-ZEROS", "count_trailing_zeros_bin", "bits",
    [("L-VALUE", "PIC 9(10)")], "PIC 9(3)",
    ["Return the number of trailing zero bits in value.",
     ">>> count_trailing_zeros_bin(8)", "3"],
    """\
           MOVE 0 TO RESULT
           MOVE L-VALUE TO WS-N
           IF WS-N = 0
               GOBACK
           END-IF
           PERFORM UNTIL FUNCTION MOD(WS-N, 2) NOT = 0
               DIVIDE WS-N BY 2 GIVING WS-N
               ADD 1 TO RESULT
           END-PERFORM""",
    {"inputs": {"L-VALUE": 8}, "expect": "3"},
    ws=["       01 WS-N   PIC 9(10)."]))

A(custom("HIGHEST-SET-BIT", "highest_set_bit", "bits",
    [("L-VALUE", "PIC 9(10)")], "PIC 9(3)",
    ["Return the 1-based position of the most significant set bit.",
     ">>> highest_set_bit(8)", "4"],
    """\
           MOVE 0 TO RESULT
           MOVE L-VALUE TO WS-N
           PERFORM UNTIL WS-N = 0
               DIVIDE WS-N BY 2 GIVING WS-N
               ADD 1 TO RESULT
           END-PERFORM""",
    {"inputs": {"L-VALUE": 8}, "expect": "4"},
    ws=["       01 WS-N   PIC 9(10)."]))

A(custom("DEC-TO-BIN", "dec_to_bin", "encoding",
    [("L-VALUE", "PIC 9(8)")], "PIC X(32)",
    ["Return the binary representation of value as a string (no leading 0).",
     ">>> dec_to_bin(13)", "1101"],
    """\
           MOVE SPACES TO RESULT
           MOVE SPACES TO WS-TMP
           MOVE L-VALUE TO WS-VAL
           MOVE 0 TO WS-I
           IF WS-VAL = 0
               MOVE "0" TO RESULT(1:1)
               GOBACK
           END-IF
           PERFORM UNTIL WS-VAL = 0
               DIVIDE WS-VAL BY 2 GIVING WS-VAL REMAINDER WS-REM
               ADD 1 TO WS-I
               MOVE WS-REM TO WS-TMP(WS-I:1)
           END-PERFORM
           PERFORM VARYING WS-J FROM 1 BY 1 UNTIL WS-J > WS-I
               MOVE WS-TMP((WS-I - WS-J + 1):1) TO RESULT(WS-J:1)
           END-PERFORM""",
    {"inputs": {"L-VALUE": 13}, "expect": "1101"},
    ws=["       01 WS-VAL  PIC 9(10).", "       01 WS-REM  PIC 9.",
        "       01 WS-TMP  PIC X(32).", "       01 WS-I    PIC 9(2).",
        "       01 WS-J    PIC 9(2)."]))

A(custom("BIN-TO-DEC", "bin_to_dec", "encoding",
    [("L-BITS", "PIC X(32)")], "PIC 9(10)",
    ["Return the integer value of a binary string (ignores trailing spaces).",
     ">>> bin_to_dec(\"1101\")", "13"],
    """\
           MOVE 0 TO RESULT
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 32
               IF L-BITS(WS-I:1) = "1"
                   COMPUTE RESULT = RESULT * 2 + 1
               ELSE
                   IF L-BITS(WS-I:1) = "0"
                       COMPUTE RESULT = RESULT * 2
                   END-IF
               END-IF
           END-PERFORM""",
    {"inputs": {"L-BITS": "1101"}, "expect": "13"},
    ws=["       01 WS-I   PIC 9(2)."]))


# ╔══════════════════════════════════════════════════════════════════════════╗
# ║ STRINGHE / TESTO                                                          ║
# ╚══════════════════════════════════════════════════════════════════════════╝

A(custom("REVERSE-TEXT", "reverse_text", "string",
    [("L-TEXT", "PIC X(50)"), ("L-LEN", "PIC 9(4)")], "PIC X(50)",
    ["Reverse the first len characters of text into RESULT.",
     ">>> reverse_text(\"cobol\", 5)", "loboc"],
    """\
           MOVE SPACES TO RESULT
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-LEN
               MOVE L-TEXT((L-LEN - WS-I + 1):1) TO RESULT(WS-I:1)
           END-PERFORM""",
    {"inputs": {"L-TEXT": "cobol", "L-LEN": 5}, "expect": "loboc"},
    ws=["       01 WS-I   PIC 9(4)."]))

A(custom("WORD-COUNT", "word_count", "text", [("L-TEXT", "PIC X(100)")], "PIC 9(4)",
    ["Count the number of whitespace-separated words in text.",
     ">>> word_count(\"the quick brown fox\")", "4"],
    """\
           MOVE 0 TO RESULT
           MOVE 0 TO WS-IN
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 100
               IF L-TEXT(WS-I:1) NOT = SPACE
                   IF WS-IN = 0
                       ADD 1 TO RESULT
                       MOVE 1 TO WS-IN
                   END-IF
               ELSE
                   MOVE 0 TO WS-IN
               END-IF
           END-PERFORM""",
    {"inputs": {"L-TEXT": "the quick brown fox"}, "expect": "4"},
    ws=["       01 WS-I   PIC 9(4).", "       01 WS-IN  PIC 9."]))

A(custom("TRIM-LENGTH", "trim_length", "string", [("L-TEXT", "PIC X(100)")], "PIC 9(4)",
    ["Return the position of the last non-space character (the trimmed length).",
     ">>> trim_length(\"hello\")", "5"],
    """\
           MOVE 0 TO RESULT
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 100
               IF L-TEXT(WS-I:1) NOT = SPACE
                   MOVE WS-I TO RESULT
               END-IF
           END-PERFORM""",
    {"inputs": {"L-TEXT": "hello"}, "expect": "5"},
    ws=["       01 WS-I   PIC 9(4)."]))

A(custom("COUNT-VOWELS", "count_vowels", "text", [("L-TEXT", "PIC X(100)")], "PIC 9(4)",
    ["Count the vowels in text (case-insensitive).",
     ">>> count_vowels(\"education\")", "5"],
    """\
           MOVE 0 TO RESULT
           MOVE FUNCTION UPPER-CASE(L-TEXT) TO WS-T
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 100
               MOVE WS-T(WS-I:1) TO WS-C
               IF WS-C = "A" OR WS-C = "E" OR WS-C = "I" OR
                  WS-C = "O" OR WS-C = "U"
                   ADD 1 TO RESULT
               END-IF
           END-PERFORM""",
    {"inputs": {"L-TEXT": "education"}, "expect": "5"},
    ws=["       01 WS-I   PIC 9(4).", "       01 WS-T   PIC X(100).",
        "       01 WS-C   PIC X."]))

A(scan_str("COUNT-DIGITS-STR", "count_digits_str", "text",
    ["Count the decimal-digit characters in text.",
     ">>> count_digits_str(\"a1b2c3\")", "3"],
    "PIC 9(4)", "0",
    """\
               IF L-TEXT(WS-I:1) >= "0" AND L-TEXT(WS-I:1) <= "9"
                   ADD 1 TO RESULT
               END-IF""",
    {"inputs": {"L-TEXT": "a1b2c3"}, "expect": "3"}))

A(scan_str("COUNT-UPPERCASE", "count_uppercase", "text",
    ["Count the uppercase letters in text.",
     ">>> count_uppercase(\"AbCdE\")", "3"],
    "PIC 9(4)", "0",
    """\
               IF L-TEXT(WS-I:1) >= "A" AND L-TEXT(WS-I:1) <= "Z"
                   ADD 1 TO RESULT
               END-IF""",
    {"inputs": {"L-TEXT": "AbCdE"}, "expect": "3"}))

A(scan_str("COUNT-LOWER", "count_lowercase", "text",
    ["Count the lowercase letters in text.",
     ">>> count_lowercase(\"AbCdE\")", "2"],
    "PIC 9(4)", "0",
    """\
               IF L-TEXT(WS-I:1) >= "a" AND L-TEXT(WS-I:1) <= "z"
                   ADD 1 TO RESULT
               END-IF""",
    {"inputs": {"L-TEXT": "AbCdE"}, "expect": "2"}))

A(scan_str("COUNT-LETTERS", "count_letters", "text",
    ["Count the alphabetic characters in text.",
     ">>> count_letters(\"a1 B2\")", "2"],
    "PIC 9(4)", "0",
    """\
               IF (L-TEXT(WS-I:1) >= "A" AND L-TEXT(WS-I:1) <= "Z") OR
                  (L-TEXT(WS-I:1) >= "a" AND L-TEXT(WS-I:1) <= "z")
                   ADD 1 TO RESULT
               END-IF""",
    {"inputs": {"L-TEXT": "a1 B2"}, "expect": "2"}))

A(custom("TO-UPPER", "to_upper", "string", [("L-TEXT", "PIC X(50)")], "PIC X(50)",
    ["Return text converted to uppercase.", ">>> to_upper(\"cobol\")", "COBOL"],
    "           MOVE FUNCTION UPPER-CASE(L-TEXT) TO RESULT",
    {"inputs": {"L-TEXT": "cobol"}, "expect": "COBOL"}))

A(custom("TO-LOWER", "to_lower", "string", [("L-TEXT", "PIC X(50)")], "PIC X(50)",
    ["Return text converted to lowercase.", ">>> to_lower(\"COBOL\")", "cobol"],
    "           MOVE FUNCTION LOWER-CASE(L-TEXT) TO RESULT",
    {"inputs": {"L-TEXT": "COBOL"}, "expect": "cobol"}))

A(custom("FIRST-CHAR", "first_char", "string", [("L-TEXT", "PIC X(50)")], "PIC X",
    ["Return the first character of text.", ">>> first_char(\"cobol\")", "c"],
    "           MOVE L-TEXT(1:1) TO RESULT",
    {"inputs": {"L-TEXT": "cobol"}, "expect": "c"}))

A(custom("CHAR-AT", "char_at", "string",
    [("L-TEXT", "PIC X(50)"), ("L-POS", "PIC 9(2)")], "PIC X",
    ["Return the character at 1-based position pos.",
     ">>> char_at(\"cobol\", 3)", "b"],
    "           MOVE L-TEXT(L-POS:1) TO RESULT",
    {"inputs": {"L-TEXT": "cobol", "L-POS": 3}, "expect": "b"}))

A(custom("INDEX-OF-CHAR", "index_of_char", "string",
    [("L-TEXT", "PIC X(50)"), ("L-TARGET", "PIC X")], "PIC 9(2)",
    ["Return the 1-based index of the first occurrence of target, or 0.",
     ">>> index_of_char(\"cobol\", \"o\")", "2"],
    """\
           MOVE 0 TO RESULT
           PERFORM VARYING WS-I FROM 50 BY -1 UNTIL WS-I < 1
               IF L-TEXT(WS-I:1) = L-TARGET
                   MOVE WS-I TO RESULT
               END-IF
           END-PERFORM""",
    {"inputs": {"L-TEXT": "cobol", "L-TARGET": "o"}, "expect": "2"},
    ws=["       01 WS-I   PIC 9(2)."]))

A(custom("IS-PALINDROME-STR", "is_palindrome_str", "string",
    [("L-TEXT", "PIC X(50)"), ("L-LEN", "PIC 9(2)")], "PIC 9",
    ["Return 1 if the first len characters form a palindrome, else 0.",
     ">>> is_palindrome_str(\"radar\", 5)", "1"],
    """\
           MOVE 1 TO RESULT
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-LEN
               IF L-TEXT(WS-I:1) NOT = L-TEXT((L-LEN - WS-I + 1):1)
                   MOVE 0 TO RESULT
               END-IF
           END-PERFORM""",
    {"inputs": {"L-TEXT": "radar", "L-LEN": 5}, "expect": "1"},
    ws=["       01 WS-I   PIC 9(2)."]))

A(custom("REPEAT-CHAR", "repeat_char", "string",
    [("L-CH", "PIC X"), ("L-N", "PIC 9(2)")], "PIC X(50)",
    ["Return a string of n copies of the character ch.",
     ">>> repeat_char(\"x\", 3)", "xxx"],
    """\
           MOVE SPACES TO RESULT
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-N
               MOVE L-CH TO RESULT(WS-I:1)
           END-PERFORM""",
    {"inputs": {"L-CH": "x", "L-N": 3}, "expect": "xxx"},
    ws=["       01 WS-I   PIC 9(2)."]))


# ╔══════════════════════════════════════════════════════════════════════════╗
# ║ DATE / CALENDARIO                                                         ║
# ╚══════════════════════════════════════════════════════════════════════════╝

A(custom("DAY-OF-YEAR", "day_of_year", "dates",
    [("L-YEAR", "PIC 9(4)"), ("L-MONTH", "PIC 9(2)"), ("L-DAY", "PIC 9(2)")],
    "PIC 9(3)",
    ["Return the ordinal day of the year (1-366) for a Gregorian date.",
     ">>> day_of_year(2020, 3, 1)", "61"],
    """\
           MOVE 0 TO WS-CUM
           PERFORM VARYING WS-M FROM 1 BY 1 UNTIL WS-M >= L-MONTH
               EVALUATE WS-M
                   WHEN 2
                       MOVE 28 TO WS-DIM
                   WHEN 4
                       MOVE 30 TO WS-DIM
                   WHEN 6
                       MOVE 30 TO WS-DIM
                   WHEN 9
                       MOVE 30 TO WS-DIM
                   WHEN 11
                       MOVE 30 TO WS-DIM
                   WHEN OTHER
                       MOVE 31 TO WS-DIM
               END-EVALUATE
               ADD WS-DIM TO WS-CUM
           END-PERFORM
           ADD L-DAY TO WS-CUM
           IF L-MONTH > 2
               IF (FUNCTION MOD(L-YEAR, 4) = 0 AND
                   FUNCTION MOD(L-YEAR, 100) NOT = 0) OR
                   FUNCTION MOD(L-YEAR, 400) = 0
                   ADD 1 TO WS-CUM
               END-IF
           END-IF
           MOVE WS-CUM TO RESULT""",
    {"inputs": {"L-YEAR": 2020, "L-MONTH": 3, "L-DAY": 1}, "expect": "61"},
    ws=["       01 WS-CUM  PIC 9(3).", "       01 WS-M    PIC 9(2).",
        "       01 WS-DIM  PIC 9(2)."]))

A(custom("IS-LEAP-YEAR", "is_leap_year", "dates", [("L-YEAR", "PIC 9(4)")], "PIC 9",
    ["Return 1 if year is a leap year in the Gregorian calendar, else 0.",
     ">>> is_leap_year(2020)", "1"],
    """\
           IF (FUNCTION MOD(L-YEAR, 4) = 0 AND
               FUNCTION MOD(L-YEAR, 100) NOT = 0) OR
               FUNCTION MOD(L-YEAR, 400) = 0
               MOVE 1 TO RESULT
           ELSE
               MOVE 0 TO RESULT
           END-IF""",
    {"inputs": {"L-YEAR": 2020}, "expect": "1"}))

A(custom("DAYS-IN-MONTH", "days_in_month", "dates",
    [("L-YEAR", "PIC 9(4)"), ("L-MONTH", "PIC 9(2)")], "PIC 9(2)",
    ["Return the number of days in a given month of a given year.",
     ">>> days_in_month(2020, 2)", "29"],
    """\
           EVALUATE L-MONTH
               WHEN 2
                   IF (FUNCTION MOD(L-YEAR, 4) = 0 AND
                       FUNCTION MOD(L-YEAR, 100) NOT = 0) OR
                       FUNCTION MOD(L-YEAR, 400) = 0
                       MOVE 29 TO RESULT
                   ELSE
                       MOVE 28 TO RESULT
                   END-IF
               WHEN 4
                   MOVE 30 TO RESULT
               WHEN 6
                   MOVE 30 TO RESULT
               WHEN 9
                   MOVE 30 TO RESULT
               WHEN 11
                   MOVE 30 TO RESULT
               WHEN OTHER
                   MOVE 31 TO RESULT
           END-EVALUATE""",
    {"inputs": {"L-YEAR": 2020, "L-MONTH": 2}, "expect": "29"}))

A(compute("QUARTER-OF-MONTH", "quarter_of_month", "dates",
    [("L-MONTH", "PIC 9(2)")], "PIC 9",
    ["Return the calendar quarter (1-4) that contains the given month.",
     ">>> quarter_of_month(4)", "2"],
    "(L-MONTH - 1) / 3 + 1", {"inputs": {"L-MONTH": 4}, "expect": "2"}))


# ╔══════════════════════════════════════════════════════════════════════════╗
# ║ VALIDAZIONE                                                               ║
# ╚══════════════════════════════════════════════════════════════════════════╝

A(custom("LUHN-CHECK", "luhn_check", "validation",
    [("L-DIGITS", "OCCURS 16 TIMES INDEXED BY DI PIC 9"), ("L-LEN", "PIC 9(2)")],
    "PIC 9",
    ["Return 1 if the first len digits satisfy the Luhn checksum, else 0.",
     ">>> luhn_check([7,9,9,2,7,3,9,8,7,1,3], 11)", "1"],
    """\
           MOVE 0 TO WS-SUM
           MOVE 0 TO WS-POS
           PERFORM VARYING WS-I FROM L-LEN BY -1 UNTIL WS-I < 1
               ADD 1 TO WS-POS
               MOVE L-DIGITS(WS-I) TO WS-D
               IF FUNCTION MOD(WS-POS, 2) = 0
                   COMPUTE WS-D = WS-D * 2
                   IF WS-D > 9
                       SUBTRACT 9 FROM WS-D
                   END-IF
               END-IF
               ADD WS-D TO WS-SUM
           END-PERFORM
           IF FUNCTION MOD(WS-SUM, 10) = 0
               MOVE 1 TO RESULT
           ELSE
               MOVE 0 TO RESULT
           END-IF""",
    {"inputs": {"L-DIGITS": [7, 9, 9, 2, 7, 3, 9, 8, 7, 1, 3], "L-LEN": 11},
     "expect": "1"},
    ws=["       01 WS-I    PIC 9(2).", "       01 WS-POS  PIC 9(2).",
        "       01 WS-D    PIC 9(2).", "       01 WS-SUM  PIC 9(4)."]))

A(custom("IS-VALID-TRIANGLE", "is_valid_triangle", "validation",
    [("L-A", I), ("L-B", I), ("L-C", I)], "PIC 9",
    ["Return 1 if three side lengths can form a triangle, else 0.",
     ">>> is_valid_triangle(3, 4, 5)", "1"],
    """\
           IF L-A + L-B > L-C AND L-B + L-C > L-A AND
              L-A + L-C > L-B
               MOVE 1 TO RESULT
           ELSE
               MOVE 0 TO RESULT
           END-IF""",
    {"inputs": {"L-A": 3, "L-B": 4, "L-C": 5}, "expect": "1"}))

A(custom("IS-VALID-PERCENT", "is_valid_percent", "validation",
    [("L-P", I)], "PIC 9",
    ["Return 1 if p is a valid percentage in [0, 100], else 0.",
     ">>> is_valid_percent(50)", "1"],
    """\
           IF L-P >= 0 AND L-P <= 100
               MOVE 1 TO RESULT
           ELSE
               MOVE 0 TO RESULT
           END-IF""",
    {"inputs": {"L-P": 50}, "expect": "1"}))


# ╔══════════════════════════════════════════════════════════════════════════╗
# ║ NUMERI ROMANI                                                             ║
# ╚══════════════════════════════════════════════════════════════════════════╝

A(custom("INT-TO-ROMAN", "int_to_roman", "roman_numerals",
    [("L-N", "PIC 9(4)")], "PIC X(20)",
    ["Return the Roman numeral for an integer between 1 and 3999.",
     ">>> int_to_roman(1994)", "MCMXCIV"],
    """\
           MOVE SPACES TO RESULT
           MOVE L-N TO WS-VAL
           MOVE 1 TO WS-PTR
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 13
               PERFORM UNTIL WS-VAL < WS-V(WS-I)
                   STRING FUNCTION TRIM(WS-S(WS-I)) DELIMITED BY SIZE
                       INTO RESULT WITH POINTER WS-PTR
                   SUBTRACT WS-V(WS-I) FROM WS-VAL
               END-PERFORM
           END-PERFORM""",
    {"inputs": {"L-N": 1994}, "expect": "MCMXCIV"},
    ws=["""       01 WS-VALS.
           05 FILLER PIC 9(4) VALUE 1000.
           05 FILLER PIC 9(4) VALUE 0900.
           05 FILLER PIC 9(4) VALUE 0500.
           05 FILLER PIC 9(4) VALUE 0400.
           05 FILLER PIC 9(4) VALUE 0100.
           05 FILLER PIC 9(4) VALUE 0090.
           05 FILLER PIC 9(4) VALUE 0050.
           05 FILLER PIC 9(4) VALUE 0040.
           05 FILLER PIC 9(4) VALUE 0010.
           05 FILLER PIC 9(4) VALUE 0009.
           05 FILLER PIC 9(4) VALUE 0005.
           05 FILLER PIC 9(4) VALUE 0004.
           05 FILLER PIC 9(4) VALUE 0001.
       01 WS-VAL-TBL REDEFINES WS-VALS.
           05 WS-V PIC 9(4) OCCURS 13 TIMES.
       01 WS-SYMS.
           05 FILLER PIC X(2) VALUE "M ".
           05 FILLER PIC X(2) VALUE "CM".
           05 FILLER PIC X(2) VALUE "D ".
           05 FILLER PIC X(2) VALUE "CD".
           05 FILLER PIC X(2) VALUE "C ".
           05 FILLER PIC X(2) VALUE "XC".
           05 FILLER PIC X(2) VALUE "L ".
           05 FILLER PIC X(2) VALUE "XL".
           05 FILLER PIC X(2) VALUE "X ".
           05 FILLER PIC X(2) VALUE "IX".
           05 FILLER PIC X(2) VALUE "V ".
           05 FILLER PIC X(2) VALUE "IV".
           05 FILLER PIC X(2) VALUE "I ".
       01 WS-SYM-TBL REDEFINES WS-SYMS.
           05 WS-S PIC X(2) OCCURS 13 TIMES.
       01 WS-VAL    PIC 9(4).
       01 WS-I      PIC 9(2).
       01 WS-PTR    PIC 9(2)."""]))


# ╔══════════════════════════════════════════════════════════════════════════╗
# ║ ARRAY / LISTE  (riduzioni)                                                ║
# ╚══════════════════════════════════════════════════════════════════════════╝

A(reduce_arr("ARRAY-SUM", "array_sum", "array",
    ["Return the sum of the first count values.",
     ">>> array_sum([1, 2, 3, 4], 4)", "10"],
    I, "PIC S9(18)", "0",
    "               ADD L-VALUES(WS-I) TO RESULT",
    {"inputs": {"L-VALUES": [1, 2, 3, 4], "L-COUNT": 4}, "expect": "10"}))

A(reduce_arr("ARRAY-PRODUCT", "array_product", "array",
    ["Return the product of the first count values.",
     ">>> array_product([1, 2, 3, 4], 4)", "24"],
    I, "PIC S9(18)", "1",
    "               COMPUTE RESULT = RESULT * L-VALUES(WS-I)",
    {"inputs": {"L-VALUES": [1, 2, 3, 4], "L-COUNT": 4}, "expect": "24"}))

A(reduce_arr("ARRAY-MAX", "array_max", "array",
    ["Return the largest of the first count values.",
     ">>> array_max([3, 7, 2, 9, 1], 5)", "9"],
    I, I, None,
    """\
               IF L-VALUES(WS-I) > RESULT
                   MOVE L-VALUES(WS-I) TO RESULT
               END-IF""",
    {"inputs": {"L-VALUES": [3, 7, 2, 9, 1], "L-COUNT": 5}, "expect": "9"},
    init_first=True))

A(reduce_arr("ARRAY-MIN", "array_min", "array",
    ["Return the smallest of the first count values.",
     ">>> array_min([3, 7, 2, 9, 1], 5)", "1"],
    I, I, None,
    """\
               IF L-VALUES(WS-I) < RESULT
                   MOVE L-VALUES(WS-I) TO RESULT
               END-IF""",
    {"inputs": {"L-VALUES": [3, 7, 2, 9, 1], "L-COUNT": 5}, "expect": "1"},
    init_first=True))

# ARRAY-MEAN ha una divisione finale → corpo custom (i builder di riduzione non
# coprono il post-loop).
A(custom("ARRAY-MEAN", "array_mean", "statistics",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI COMP-2"), ("L-COUNT", "PIC 9(4)")],
    F,
    ["Return the arithmetic mean of the first count values.",
     ">>> array_mean([2.0, 4.0, 6.0], 3)", "4.0"],
    """\
           MOVE 0 TO WS-SUM
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               ADD L-VALUES(WS-I) TO WS-SUM
           END-PERFORM
           COMPUTE RESULT = WS-SUM / L-COUNT""",
    {"inputs": {"L-VALUES": [2, 4, 6], "L-COUNT": 3}, "expect": "4"},
    ws=["       01 WS-SUM  COMP-2.", "       01 WS-I    PIC 9(4)."]))

A(reduce_arr("COUNT-POSITIVE", "count_positive", "array",
    ["Return how many of the first count values are strictly positive.",
     ">>> count_positive([-1, 2, -3, 4, 5], 5)", "3"],
    I, "PIC 9(4)", "0",
    """\
               IF L-VALUES(WS-I) > 0
                   ADD 1 TO RESULT
               END-IF""",
    {"inputs": {"L-VALUES": [-1, 2, -3, 4, 5], "L-COUNT": 5}, "expect": "3"}))

A(reduce_arr("COUNT-NEGATIVE", "count_negative", "array",
    ["Return how many of the first count values are strictly negative.",
     ">>> count_negative([-1, 2, -3, 4, 5], 5)", "2"],
    I, "PIC 9(4)", "0",
    """\
               IF L-VALUES(WS-I) < 0
                   ADD 1 TO RESULT
               END-IF""",
    {"inputs": {"L-VALUES": [-1, 2, -3, 4, 5], "L-COUNT": 5}, "expect": "2"}))

A(reduce_arr("COUNT-EVEN", "count_even_values", "array",
    ["Return how many of the first count values are even.",
     ">>> count_even_values([1, 2, 3, 4, 5, 6], 6)", "3"],
    I, "PIC 9(4)", "0",
    """\
               IF FUNCTION MOD(L-VALUES(WS-I), 2) = 0
                   ADD 1 TO RESULT
               END-IF""",
    {"inputs": {"L-VALUES": [1, 2, 3, 4, 5, 6], "L-COUNT": 6}, "expect": "3"}))

A(reduce_arr("COUNT-ZEROS", "count_zeros", "array",
    ["Return how many of the first count values are zero.",
     ">>> count_zeros([0, 1, 0, 2, 0], 5)", "3"],
    I, "PIC 9(4)", "0",
    """\
               IF L-VALUES(WS-I) = 0
                   ADD 1 TO RESULT
               END-IF""",
    {"inputs": {"L-VALUES": [0, 1, 0, 2, 0], "L-COUNT": 5}, "expect": "3"}))

A(reduce_arr("SUM-EVEN", "sum_even_values", "array",
    ["Return the sum of the even values among the first count entries.",
     ">>> sum_even_values([1, 2, 3, 4], 4)", "6"],
    I, "PIC S9(18)", "0",
    """\
               IF FUNCTION MOD(L-VALUES(WS-I), 2) = 0
                   ADD L-VALUES(WS-I) TO RESULT
               END-IF""",
    {"inputs": {"L-VALUES": [1, 2, 3, 4], "L-COUNT": 4}, "expect": "6"}))

A(reduce_arr("SUM-OF-SQUARES", "sum_of_squares", "array",
    ["Return the sum of squares of the first count values.",
     ">>> sum_of_squares([1, 2, 3], 3)", "14"],
    I, "PIC S9(18)", "0",
    "               COMPUTE RESULT = RESULT + L-VALUES(WS-I) * L-VALUES(WS-I)",
    {"inputs": {"L-VALUES": [1, 2, 3], "L-COUNT": 3}, "expect": "14"}))

A(reduce_arr("ABS-SUM", "abs_sum", "array",
    ["Return the sum of absolute values of the first count entries.",
     ">>> abs_sum([-1, 2, -3], 3)", "6"],
    I, "PIC 9(18)", "0",
    "               ADD FUNCTION ABS(L-VALUES(WS-I)) TO RESULT",
    {"inputs": {"L-VALUES": [-1, 2, -3], "L-COUNT": 3}, "expect": "6"}))

A(reduce_arr("ALL-POSITIVE", "all_positive", "array",
    ["Return 1 if all of the first count values are positive, else 0.",
     ">>> all_positive([1, 2, 3], 3)", "1"],
    I, "PIC 9", "1",
    """\
               IF L-VALUES(WS-I) <= 0
                   MOVE 0 TO RESULT
               END-IF""",
    {"inputs": {"L-VALUES": [1, 2, 3], "L-COUNT": 3}, "expect": "1"}))

A(reduce_arr("ANY-NEGATIVE", "any_negative", "array",
    ["Return 1 if any of the first count values is negative, else 0.",
     ">>> any_negative([1, -2, 3], 3)", "1"],
    I, "PIC 9", "0",
    """\
               IF L-VALUES(WS-I) < 0
                   MOVE 1 TO RESULT
               END-IF""",
    {"inputs": {"L-VALUES": [1, -2, 3], "L-COUNT": 3}, "expect": "1"}))

A(custom("ARRAY-RANGE", "array_range", "array",
    [("L-VALUES", f"OCCURS 20 TIMES INDEXED BY VI {I}"), ("L-COUNT", "PIC 9(4)")],
    "PIC 9(18)",
    ["Return the range (max - min) of the first count values.",
     ">>> array_range([3, 7, 2, 9, 1], 5)", "8"],
    """\
           MOVE L-VALUES(1) TO WS-MAX
           MOVE L-VALUES(1) TO WS-MIN
           PERFORM VARYING WS-I FROM 2 BY 1 UNTIL WS-I > L-COUNT
               IF L-VALUES(WS-I) > WS-MAX
                   MOVE L-VALUES(WS-I) TO WS-MAX
               END-IF
               IF L-VALUES(WS-I) < WS-MIN
                   MOVE L-VALUES(WS-I) TO WS-MIN
               END-IF
           END-PERFORM
           COMPUTE RESULT = WS-MAX - WS-MIN""",
    {"inputs": {"L-VALUES": [3, 7, 2, 9, 1], "L-COUNT": 5}, "expect": "8"},
    ws=["       01 WS-I    PIC 9(4).", "       01 WS-MAX  PIC S9(9).",
        "       01 WS-MIN  PIC S9(9)."]))

A(custom("INDEX-OF-MAX", "index_of_max", "array",
    [("L-VALUES", f"OCCURS 20 TIMES INDEXED BY VI {I}"), ("L-COUNT", "PIC 9(4)")],
    "PIC 9(4)",
    ["Return the 1-based index of the largest of the first count values.",
     ">>> index_of_max([3, 7, 2, 9, 1], 5)", "4"],
    """\
           MOVE 1 TO RESULT
           MOVE L-VALUES(1) TO WS-MAX
           PERFORM VARYING WS-I FROM 2 BY 1 UNTIL WS-I > L-COUNT
               IF L-VALUES(WS-I) > WS-MAX
                   MOVE L-VALUES(WS-I) TO WS-MAX
                   MOVE WS-I TO RESULT
               END-IF
           END-PERFORM""",
    {"inputs": {"L-VALUES": [3, 7, 2, 9, 1], "L-COUNT": 5}, "expect": "4"},
    ws=["       01 WS-I    PIC 9(4).", "       01 WS-MAX  PIC S9(9)."]))

A(custom("IS-CONSTANT", "is_constant", "array",
    [("L-VALUES", f"OCCURS 20 TIMES INDEXED BY VI {I}"), ("L-COUNT", "PIC 9(4)")],
    "PIC 9",
    ["Return 1 if the first count values are all equal, else 0.",
     ">>> is_constant([5, 5, 5], 3)", "1"],
    """\
           MOVE 1 TO RESULT
           PERFORM VARYING WS-I FROM 2 BY 1 UNTIL WS-I > L-COUNT
               IF L-VALUES(WS-I) NOT = L-VALUES(1)
                   MOVE 0 TO RESULT
               END-IF
           END-PERFORM""",
    {"inputs": {"L-VALUES": [5, 5, 5], "L-COUNT": 3}, "expect": "1"},
    ws=["       01 WS-I   PIC 9(4)."]))

A(custom("COUNT-ABOVE", "count_above", "array",
    [("L-VALUES", f"OCCURS 20 TIMES INDEXED BY VI {I}"), ("L-COUNT", "PIC 9(4)"),
     ("L-THRESHOLD", I)], "PIC 9(4)",
    ["Return how many of the first count values exceed the threshold.",
     ">>> count_above([1, 5, 3, 8, 2], 5, 3)", "2"],
    """\
           MOVE 0 TO RESULT
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               IF L-VALUES(WS-I) > L-THRESHOLD
                   ADD 1 TO RESULT
               END-IF
           END-PERFORM""",
    {"inputs": {"L-VALUES": [1, 5, 3, 8, 2], "L-COUNT": 5, "L-THRESHOLD": 3},
     "expect": "2"},
    ws=["       01 WS-I   PIC 9(4)."]))

A(custom("DOT-PRODUCT", "dot_product", "linear_algebra",
    [("L-A", "OCCURS 5 TIMES INDEXED BY AI COMP-2"),
     ("L-B", "OCCURS 5 TIMES INDEXED BY BI COMP-2"), ("L-N", "PIC 9(2)")], F,
    ["Return the dot product of the first n entries of vectors a and b.",
     ">>> dot_product([1.0, 2.0, 3.0], [4.0, 5.0, 6.0], 3)", "32.0"],
    """\
           MOVE 0 TO RESULT
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-N
               COMPUTE RESULT = RESULT + L-A(WS-I) * L-B(WS-I)
           END-PERFORM""",
    {"inputs": {"L-A": [1, 2, 3], "L-B": [4, 5, 6], "L-N": 3}, "expect": "32"},
    ws=["       01 WS-I   PIC 9(2)."]))


# ╔══════════════════════════════════════════════════════════════════════════╗
# ║ FINANZA (avanzata)                                                        ║
# ╚══════════════════════════════════════════════════════════════════════════╝

A(compute("PRESENT-VALUE", "present_value", "finance",
    [("L-FV", F), ("L-RATE", F), ("L-YEARS", "PIC 9(4)")], F,
    ["Return the present value of a future amount discounted at rate.",
     ">>> present_value(1102.5, 0.05, 2)", "1000.0"],
    "L-FV / (1 + L-RATE) ** L-YEARS",
    {"inputs": {"L-FV": 1102.5, "L-RATE": 0.05, "L-YEARS": 2}, "expect": "1000"}))

A(compute("SIMPLE-TOTAL", "simple_total", "finance",
    [("L-PRINCIPAL", F), ("L-RATE", F), ("L-YEARS", F)], F,
    ["Return principal plus simple interest.",
     ">>> simple_total(1000.0, 0.05, 3)", "1150.0"],
    "L-PRINCIPAL * (1 + L-RATE * L-YEARS)",
    {"inputs": {"L-PRINCIPAL": 1000, "L-RATE": 0.05, "L-YEARS": 3}, "expect": "1150"}))

A(compute("ROI-PCT", "roi_pct", "finance", [("L-GAIN", F), ("L-COST", F)], F,
    ["Return the return on investment as a percentage.",
     ">>> roi_pct(150.0, 100.0)", "50.0"],
    "(L-GAIN - L-COST) / L-COST * 100",
    {"inputs": {"L-GAIN": 150, "L-COST": 100}, "expect": "50"}))

A(compute("STRAIGHT-LINE-DEP", "straight_line_depreciation", "finance",
    [("L-COST", F), ("L-SALVAGE", F), ("L-LIFE", F)], F,
    ["Return the yearly straight-line depreciation of an asset.",
     ">>> straight_line_depreciation(1000.0, 100.0, 9.0)", "100.0"],
    "(L-COST - L-SALVAGE) / L-LIFE",
    {"inputs": {"L-COST": 1000, "L-SALVAGE": 100, "L-LIFE": 9}, "expect": "100"}))

A(compute("BREAK-EVEN-UNITS", "break_even_units", "finance",
    [("L-FIXED", F), ("L-PRICE", F), ("L-VARCOST", F)], F,
    ["Return the break-even quantity = fixed / (price - variable cost).",
     ">>> break_even_units(1000.0, 10.0, 5.0)", "200.0"],
    "L-FIXED / (L-PRICE - L-VARCOST)",
    {"inputs": {"L-FIXED": 1000, "L-PRICE": 10, "L-VARCOST": 5}, "expect": "200"}))

A(compute("COMMISSION", "commission", "finance", [("L-SALES", F), ("L-PCT", F)], F,
    ["Return the commission earned on sales at a percentage rate.",
     ">>> commission(2000.0, 5.0)", "100.0"],
    "L-SALES * L-PCT / 100",
    {"inputs": {"L-SALES": 2000, "L-PCT": 5}, "expect": "100"}))

A(compute("PROFIT", "profit", "finance", [("L-REVENUE", F), ("L-COST", F)], F,
    ["Return profit = revenue - cost.", ">>> profit(150.0, 90.0)", "60.0"],
    "L-REVENUE - L-COST",
    {"inputs": {"L-REVENUE": 150, "L-COST": 90}, "expect": "60"}))

A(compute("PROFIT-MARGIN", "profit_margin", "finance",
    [("L-REVENUE", F), ("L-COST", F)], F,
    ["Return the profit margin as a percentage of revenue.",
     ">>> profit_margin(200.0, 150.0)", "25.0"],
    "(L-REVENUE - L-COST) / L-REVENUE * 100",
    {"inputs": {"L-REVENUE": 200, "L-COST": 150}, "expect": "25"}))

A(compute("HOURLY-PAY", "hourly_pay", "payroll", [("L-HOURS", F), ("L-RATE", F)], F,
    ["Return pay for hours worked at an hourly rate.",
     ">>> hourly_pay(40.0, 15.0)", "600.0"],
    "L-HOURS * L-RATE",
    {"inputs": {"L-HOURS": 40, "L-RATE": 15}, "expect": "600"}))

A(compute("ANNUAL-SALARY", "annual_salary", "payroll", [("L-MONTHLY", F)], F,
    ["Return the yearly salary from a monthly amount.",
     ">>> annual_salary(2000.0)", "24000.0"],
    "L-MONTHLY * 12", {"inputs": {"L-MONTHLY": 2000}, "expect": "24000"}))

A(compute("UNIT-PRICE", "unit_price", "retail", [("L-TOTAL", F), ("L-QTY", U)], F,
    ["Return the price of a single unit from a total and a quantity.",
     ">>> unit_price(30.0, 12)", "2.5"],
    "L-TOTAL / L-QTY", {"inputs": {"L-TOTAL": 30, "L-QTY": 12}, "expect": "2.5"}))

A(compute("CHANGE-DUE", "change_due", "retail", [("L-PAID", F), ("L-COST", F)], F,
    ["Return the change owed to a customer.", ">>> change_due(20.0, 12.5)", "7.5"],
    "L-PAID - L-COST", {"inputs": {"L-PAID": 20, "L-COST": 12.5}, "expect": "7.5"}))

A(compute("TOTAL-WITH-TAX", "total_with_tax", "tax", [("L-AMOUNT", F), ("L-PCT", F)], F,
    ["Return the total price including a sales-tax percentage.",
     ">>> total_with_tax(100.0, 8.0)", "108.0"],
    "L-AMOUNT * (1 + L-PCT / 100)",
    {"inputs": {"L-AMOUNT": 100, "L-PCT": 8}, "expect": "108"}))


# ╔══════════════════════════════════════════════════════════════════════════╗
# ║ CONVERSIONI (estese)                                                      ║
# ╚══════════════════════════════════════════════════════════════════════════╝

A(compute("FT-TO-M", "feet_to_meters", "units", [("L-FEET", F)], F,
    ["Convert feet to metres.", ">>> feet_to_meters(32.8084)", "10.0"],
    "L-FEET / 3.28084", {"inputs": {"L-FEET": 32.8084}, "expect": "10"}))

A(compute("LB-TO-OZ", "pounds_to_ounces", "units", [("L-LB", F)], F,
    ["Convert pounds to ounces.", ">>> pounds_to_ounces(2.0)", "32.0"],
    "L-LB * 16", {"inputs": {"L-LB": 2}, "expect": "32"}))

A(compute("OZ-TO-LB", "ounces_to_pounds", "units", [("L-OZ", F)], F,
    ["Convert ounces to pounds.", ">>> ounces_to_pounds(32.0)", "2.0"],
    "L-OZ / 16", {"inputs": {"L-OZ": 32}, "expect": "2"}))

A(compute("CM-TO-INCH", "cm_to_inches", "units", [("L-CM", F)], F,
    ["Convert centimetres to inches.", ">>> cm_to_inches(2.54)", "1.0"],
    "L-CM / 2.54", {"inputs": {"L-CM": 2.54}, "expect": "1"}))

A(compute("INCH-TO-CM", "inches_to_cm", "units", [("L-IN", F)], F,
    ["Convert inches to centimetres.", ">>> inches_to_cm(1.0)", "2.54"],
    "L-IN * 2.54", {"inputs": {"L-IN": 1}, "expect": "2.54"}))

A(compute("L-TO-ML", "liters_to_ml", "units", [("L-LITERS", F)], F,
    ["Convert litres to millilitres.", ">>> liters_to_ml(2.0)", "2000.0"],
    "L-LITERS * 1000", {"inputs": {"L-LITERS": 2}, "expect": "2000"}))

A(compute("ML-TO-L", "ml_to_liters", "units", [("L-ML", F)], F,
    ["Convert millilitres to litres.", ">>> ml_to_liters(2000.0)", "2.0"],
    "L-ML / 1000", {"inputs": {"L-ML": 2000}, "expect": "2"}))

A(compute("KB-TO-BYTES", "kb_to_bytes", "units", [("L-KB", U)], U,
    ["Convert kilobytes to bytes.", ">>> kb_to_bytes(2)", "2048"],
    "L-KB * 1024", {"inputs": {"L-KB": 2}, "expect": "2048"}))

A(compute("MB-TO-KB", "mb_to_kb", "units", [("L-MB", U)], U,
    ["Convert megabytes to kilobytes.", ">>> mb_to_kb(2)", "2048"],
    "L-MB * 1024", {"inputs": {"L-MB": 2}, "expect": "2048"}))

A(compute("KMH-TO-MS", "kmh_to_ms", "units", [("L-KMH", F)], F,
    ["Convert kilometres per hour to metres per second.",
     ">>> kmh_to_ms(36.0)", "10.0"],
    "L-KMH / 3.6", {"inputs": {"L-KMH": 36}, "expect": "10"}))

A(compute("MS-TO-KMH", "ms_to_kmh", "units", [("L-MS", F)], F,
    ["Convert metres per second to kilometres per hour.",
     ">>> ms_to_kmh(10.0)", "36.0"],
    "L-MS * 3.6", {"inputs": {"L-MS": 10}, "expect": "36"}))

A(compute("KELVIN-TO-C", "kelvin_to_celsius", "temperature", [("L-K", F)], F,
    ["Convert Kelvin to Celsius.", ">>> kelvin_to_celsius(273.15)", "0.0"],
    "L-K - 273.15", {"inputs": {"L-K": 273.15}, "expect": "0"}))

A(compute("RAD-TO-DEG", "rad_to_degrees", "units", [("L-RAD", F)], F,
    ["Convert radians to degrees.", ">>> rad_to_degrees(3.14159265)", "180.0"],
    "L-RAD * 180 / 3.14159265", {"inputs": {"L-RAD": 3.14159265}, "expect": "180"}))

A(compute("DEG-TO-RAD", "degrees_to_radians", "units", [("L-DEG", F)], F,
    ["Convert degrees to radians.", ">>> degrees_to_radians(180.0)", "3.14159"],
    "L-DEG * 3.14159265 / 180", {"inputs": {"L-DEG": 180}, "expect": "3.14159"}))

A(compute("DAYS-TO-HOURS", "days_to_hours", "units", [("L-DAYS", U)], U,
    ["Convert days to hours.", ">>> days_to_hours(3)", "72"],
    "L-DAYS * 24", {"inputs": {"L-DAYS": 3}, "expect": "72"}))

A(compute("DAYS-TO-WEEKS", "days_to_weeks", "units", [("L-DAYS", U)], U,
    ["Convert a whole number of days to weeks (integer).",
     ">>> days_to_weeks(21)", "3"],
    "L-DAYS / 7", {"inputs": {"L-DAYS": 21}, "expect": "3"}))

A(compute("WEEKS-TO-DAYS", "weeks_to_days", "units", [("L-WEEKS", U)], U,
    ["Convert weeks to days.", ">>> weeks_to_days(3)", "21"],
    "L-WEEKS * 7", {"inputs": {"L-WEEKS": 3}, "expect": "21"}))

A(compute("SECONDS-TO-DAYS", "seconds_to_days", "units", [("L-SECS", U)], U,
    ["Convert a whole number of seconds to days (integer).",
     ">>> seconds_to_days(172800)", "2"],
    "L-SECS / 86400", {"inputs": {"L-SECS": 172800}, "expect": "2"}))


# ╔══════════════════════════════════════════════════════════════════════════╗
# ║ GEOMETRIA (estesa)                                                        ║
# ╚══════════════════════════════════════════════════════════════════════════╝

A(compute("CIRCLE-DIAMETER", "circle_diameter", "geometry", [("L-R", F)], F,
    ["Return the diameter of a circle.", ">>> circle_diameter(5.0)", "10.0"],
    "2 * L-R", {"inputs": {"L-R": 5}, "expect": "10"}))

A(compute("RECT-DIAGONAL", "rect_diagonal", "geometry", [("L-W", F), ("L-H", F)], F,
    ["Return the diagonal of a rectangle.", ">>> rect_diagonal(3.0, 4.0)", "5.0"],
    "FUNCTION SQRT(L-W ** 2 + L-H ** 2)",
    {"inputs": {"L-W": 3, "L-H": 4}, "expect": "5"}))

A(compute("SQUARE-DIAGONAL", "square_diagonal", "geometry", [("L-SIDE", F)], F,
    ["Return the diagonal of a square.", ">>> square_diagonal(1.0)", "1.41421"],
    "L-SIDE * FUNCTION SQRT(2)", {"inputs": {"L-SIDE": 1}, "expect": "1.41421"}))

A(compute("CUBE-DIAGONAL", "cube_diagonal", "geometry", [("L-SIDE", F)], F,
    ["Return the space diagonal of a cube.", ">>> cube_diagonal(1.0)", "1.73205"],
    "L-SIDE * FUNCTION SQRT(3)", {"inputs": {"L-SIDE": 1}, "expect": "1.73205"}))

A(compute("TRIANGLE-AREA-BH", "triangle_area_bh", "geometry",
    [("L-BASE", F), ("L-HEIGHT", F)], F,
    ["Return triangle area from base and height.",
     ">>> triangle_area_bh(10.0, 4.0)", "20.0"],
    "L-BASE * L-HEIGHT / 2", {"inputs": {"L-BASE": 10, "L-HEIGHT": 4}, "expect": "20"}))

A(compute("RHOMBUS-AREA", "rhombus_area", "geometry", [("L-D1", F), ("L-D2", F)], F,
    ["Return the area of a rhombus from its two diagonals.",
     ">>> rhombus_area(6.0, 8.0)", "24.0"],
    "L-D1 * L-D2 / 2", {"inputs": {"L-D1": 6, "L-D2": 8}, "expect": "24"}))

A(compute("CONE-VOLUME", "cone_volume", "geometry", [("L-R", F), ("L-H", F)], F,
    ["Return the volume of a cone.", ">>> cone_volume(3.0, 3.0)", "28.274"],
    "3.14159265 * L-R * L-R * L-H / 3",
    {"inputs": {"L-R": 3, "L-H": 3}, "expect": "28.274"}))

A(compute("PYRAMID-VOLUME", "pyramid_volume", "geometry",
    [("L-BASE", F), ("L-HEIGHT", F)], F,
    ["Return the volume of a pyramid from base area and height.",
     ">>> pyramid_volume(9.0, 5.0)", "15.0"],
    "L-BASE * L-HEIGHT / 3", {"inputs": {"L-BASE": 9, "L-HEIGHT": 5}, "expect": "15"}))

A(compute("ELLIPSE-AREA", "ellipse_area", "geometry", [("L-A", F), ("L-B", F)], F,
    ["Return the area of an ellipse from its two semi-axes.",
     ">>> ellipse_area(3.0, 2.0)", "18.8496"],
    "3.14159265 * L-A * L-B", {"inputs": {"L-A": 3, "L-B": 2}, "expect": "18.8496"}))

A(compute("SECTOR-AREA", "sector_area", "geometry",
    [("L-R", F), ("L-ANGLE", F)], F,
    ["Return the area of a circular sector (angle in radians).",
     ">>> sector_area(2.0, 1.5708)", "3.1416"],
    "0.5 * L-R * L-R * L-ANGLE",
    {"inputs": {"L-R": 2, "L-ANGLE": 1.5708}, "expect": "3.1416"}))

A(compute("ANNULUS-AREA", "annulus_area", "geometry", [("L-R1", F), ("L-R2", F)], F,
    ["Return the area of an annulus (ring) between two radii.",
     ">>> annulus_area(3.0, 2.0)", "15.708"],
    "3.14159265 * (L-R1 ** 2 - L-R2 ** 2)",
    {"inputs": {"L-R1": 3, "L-R2": 2}, "expect": "15.708"}))

A(compute("REGULAR-POLY-PERIM", "regular_poly_perimeter", "geometry",
    [("L-SIDES", "PIC 9(3)"), ("L-LENGTH", F)], F,
    ["Return the perimeter of a regular polygon.",
     ">>> regular_poly_perimeter(6, 2.0)", "12.0"],
    "L-SIDES * L-LENGTH", {"inputs": {"L-SIDES": 6, "L-LENGTH": 2}, "expect": "12"}))

A(custom("DISTANCE-3D", "distance_3d", "geometry",
    [("L-X", F), ("L-Y", F), ("L-Z", F)], F,
    ["Return the distance of a 3D point from the origin.",
     ">>> distance_3d(1.0, 2.0, 2.0)", "3.0"],
    """\
           COMPUTE RESULT =
               FUNCTION SQRT(L-X ** 2 + L-Y ** 2 + L-Z ** 2)""",
    {"inputs": {"L-X": 1, "L-Y": 2, "L-Z": 2}, "expect": "3"}))

A(custom("HERON-AREA", "heron_area", "geometry",
    [("L-A", F), ("L-B", F), ("L-C", F)], F,
    ["Return triangle area from its three sides (Heron's formula).",
     ">>> heron_area(3.0, 4.0, 5.0)", "6.0"],
    """\
           COMPUTE WS-S = (L-A + L-B + L-C) / 2
           COMPUTE RESULT = FUNCTION SQRT(
               WS-S * (WS-S - L-A) * (WS-S - L-B) * (WS-S - L-C))""",
    {"inputs": {"L-A": 3, "L-B": 4, "L-C": 5}, "expect": "6"},
    ws=["       01 WS-S   COMP-2."]))


# ╔══════════════════════════════════════════════════════════════════════════╗
# ║ FISICA                                                                    ║
# ╚══════════════════════════════════════════════════════════════════════════╝

A(compute("FORCE", "force", "physics", [("L-MASS", F), ("L-ACCEL", F)], F,
    ["Return force = mass * acceleration.", ">>> force(2.0, 3.0)", "6.0"],
    "L-MASS * L-ACCEL", {"inputs": {"L-MASS": 2, "L-ACCEL": 3}, "expect": "6"}))

A(compute("DENSITY", "density", "physics", [("L-MASS", F), ("L-VOLUME", F)], F,
    ["Return density = mass / volume.", ">>> density(10.0, 2.0)", "5.0"],
    "L-MASS / L-VOLUME", {"inputs": {"L-MASS": 10, "L-VOLUME": 2}, "expect": "5"}))

A(compute("MOMENTUM", "momentum", "physics", [("L-MASS", F), ("L-VEL", F)], F,
    ["Return momentum = mass * velocity.", ">>> momentum(2.0, 3.0)", "6.0"],
    "L-MASS * L-VEL", {"inputs": {"L-MASS": 2, "L-VEL": 3}, "expect": "6"}))

A(compute("PRESSURE", "pressure", "physics", [("L-FORCE", F), ("L-AREA", F)], F,
    ["Return pressure = force / area.", ">>> pressure(100.0, 4.0)", "25.0"],
    "L-FORCE / L-AREA", {"inputs": {"L-FORCE": 100, "L-AREA": 4}, "expect": "25"}))

A(compute("WORK", "work", "physics", [("L-FORCE", F), ("L-DIST", F)], F,
    ["Return work = force * distance.", ">>> work(10.0, 5.0)", "50.0"],
    "L-FORCE * L-DIST", {"inputs": {"L-FORCE": 10, "L-DIST": 5}, "expect": "50"}))

A(compute("POWER-PHYS", "power_phys", "physics", [("L-WORK", F), ("L-TIME", F)], F,
    ["Return power = work / time.", ">>> power_phys(100.0, 4.0)", "25.0"],
    "L-WORK / L-TIME", {"inputs": {"L-WORK": 100, "L-TIME": 4}, "expect": "25"}))

A(compute("OHM-VOLTAGE", "ohm_voltage", "physics",
    [("L-CURRENT", F), ("L-RESISTANCE", F)], F,
    ["Return voltage = current * resistance (Ohm's law).",
     ">>> ohm_voltage(2.0, 5.0)", "10.0"],
    "L-CURRENT * L-RESISTANCE",
    {"inputs": {"L-CURRENT": 2, "L-RESISTANCE": 5}, "expect": "10"}))

A(compute("WAVELENGTH", "wavelength", "physics", [("L-SPEED", F), ("L-FREQ", F)], F,
    ["Return wavelength = speed / frequency.", ">>> wavelength(300.0, 150.0)", "2.0"],
    "L-SPEED / L-FREQ", {"inputs": {"L-SPEED": 300, "L-FREQ": 150}, "expect": "2"}))


# ╔══════════════════════════════════════════════════════════════════════════╗
# ║ MATEMATICA SCALARE (estesa)                                               ║
# ╚══════════════════════════════════════════════════════════════════════════╝

A(compute("DOUBLE-NUM", "double_num", "math", [("L-N", I)], "PIC S9(10)",
    ["Return n doubled.", ">>> double_num(5)", "10"],
    "L-N * 2", {"inputs": {"L-N": 5}, "expect": "10"}))

A(compute("HALF-NUM", "half_num", "math", [("L-N", I)], F,
    ["Return half of n.", ">>> half_num(5)", "2.5"],
    "L-N / 2", {"inputs": {"L-N": 5}, "expect": "2.5"}))

A(compute("NEGATE", "negate", "math", [("L-N", I)], I,
    ["Return the additive inverse of n.", ">>> negate(5)", "-5"],
    "0 - L-N", {"inputs": {"L-N": 5}, "expect": "-5"}))

A(compute("ABS-VAL", "abs_val", "math", [("L-N", I)], "PIC 9(9)",
    ["Return the absolute value of n.", ">>> abs_val(-7)", "7"],
    "FUNCTION ABS(L-N)", {"inputs": {"L-N": -7}, "expect": "7"}))

A(compute("RECIPROCAL", "reciprocal", "math", [("L-N", F)], F,
    ["Return 1 divided by n.", ">>> reciprocal(4.0)", "0.25"],
    "1 / L-N", {"inputs": {"L-N": 4}, "expect": "0.25"}))

A(compute("PERCENT-TO-FRAC", "percent_to_frac", "math", [("L-PCT", F)], F,
    ["Convert a percentage to a fraction.", ">>> percent_to_frac(50.0)", "0.5"],
    "L-PCT / 100", {"inputs": {"L-PCT": 50}, "expect": "0.5"}))

A(compute("FRAC-TO-PERCENT", "frac_to_percent", "math", [("L-FRAC", F)], F,
    ["Convert a fraction to a percentage.", ">>> frac_to_percent(0.5)", "50.0"],
    "L-FRAC * 100", {"inputs": {"L-FRAC": 0.5}, "expect": "50"}))

A(compute("MOD-OP", "mod_op", "math", [("L-A", U), ("L-B", U)], U,
    ["Return a modulo b.", ">>> mod_op(17, 5)", "2"],
    "FUNCTION MOD(L-A, L-B)", {"inputs": {"L-A": 17, "L-B": 5}, "expect": "2"}))

A(compute("INT-DIV", "int_div", "math", [("L-A", U), ("L-B", U)], U,
    ["Return the integer quotient of a divided by b.",
     ">>> int_div(17, 5)", "3"],
    "L-A / L-B", {"inputs": {"L-A": 17, "L-B": 5}, "expect": "3"}))

A(compute("AVERAGE-FOUR", "average_four", "math",
    [("L-A", I), ("L-B", I), ("L-C", I), ("L-D", I)], F,
    ["Return the average of four numbers.",
     ">>> average_four(2, 4, 6, 8)", "5.0"],
    "(L-A + L-B + L-C + L-D) / 4",
    {"inputs": {"L-A": 2, "L-B": 4, "L-C": 6, "L-D": 8}, "expect": "5"}))

A(compute("MAX-FOUR", "max_four", "math",
    [("L-A", I), ("L-B", I), ("L-C", I), ("L-D", I)], I,
    ["Return the largest of four integers.", ">>> max_four(3, 8, 5, 2)", "8"],
    "FUNCTION MAX(L-A, L-B, L-C, L-D)",
    {"inputs": {"L-A": 3, "L-B": 8, "L-C": 5, "L-D": 2}, "expect": "8"}))

A(compute("MIN-FOUR", "min_four", "math",
    [("L-A", I), ("L-B", I), ("L-C", I), ("L-D", I)], I,
    ["Return the smallest of four integers.", ">>> min_four(3, 8, 5, 2)", "2"],
    "FUNCTION MIN(L-A, L-B, L-C, L-D)",
    {"inputs": {"L-A": 3, "L-B": 8, "L-C": 5, "L-D": 2}, "expect": "2"}))

A(compute("CLAMP-LOW", "clamp_low", "math", [("L-X", I), ("L-LO", I)], I,
    ["Return x but never below lo.", ">>> clamp_low(3, 5)", "5"],
    "FUNCTION MAX(L-X, L-LO)", {"inputs": {"L-X": 3, "L-LO": 5}, "expect": "5"}))

A(compute("CLAMP-HIGH", "clamp_high", "math", [("L-X", I), ("L-HI", I)], I,
    ["Return x but never above hi.", ">>> clamp_high(8, 5)", "5"],
    "FUNCTION MIN(L-X, L-HI)", {"inputs": {"L-X": 8, "L-HI": 5}, "expect": "5"}))

A(custom("ROUND-TO-INT", "round_to_int", "math", [("L-X", F)], I,
    ["Round a real number to the nearest integer.", ">>> round_to_int(2.7)", "3"],
    "           COMPUTE RESULT ROUNDED = L-X",
    {"inputs": {"L-X": 2.7}, "expect": "3"}))


# ╔══════════════════════════════════════════════════════════════════════════╗
# ║ TEORIA DEI NUMERI (estesa)                                                ║
# ╚══════════════════════════════════════════════════════════════════════════╝

A(compute("SUM-RANGE-INCL", "sum_range_incl", "number_theory",
    [("L-A", U), ("L-B", U)], "PIC 9(18)",
    ["Return the sum of all integers from a to b inclusive.",
     ">>> sum_range_incl(1, 5)", "15"],
    "(L-A + L-B) * (L-B - L-A + 1) / 2",
    {"inputs": {"L-A": 1, "L-B": 5}, "expect": "15"}))

A(compute("COUNT-RANGE", "count_range", "number_theory",
    [("L-A", U), ("L-B", U)], U,
    ["Return how many integers lie in [a, b] inclusive.",
     ">>> count_range(1, 5)", "5"],
    "L-B - L-A + 1", {"inputs": {"L-A": 1, "L-B": 5}, "expect": "5"}))

A(compute("SUM-EVEN-UPTO", "sum_even_upto", "number_theory", [("L-N", U)], "PIC 9(18)",
    ["Return the sum of the even numbers from 1 to n.",
     ">>> sum_even_upto(10)", "30"],
    "(L-N / 2) * (L-N / 2 + 1)", {"inputs": {"L-N": 10}, "expect": "30"}))

A(compute("SUM-ODD-UPTO", "sum_odd_upto", "number_theory", [("L-N", U)], "PIC 9(18)",
    ["Return the sum of the odd numbers from 1 to n.",
     ">>> sum_odd_upto(9)", "25"],
    "((L-N + 1) / 2) ** 2", {"inputs": {"L-N": 9}, "expect": "25"}))

A(compute("SUM-SQUARES-UPTO", "sum_squares_upto", "number_theory",
    [("L-N", U)], "PIC 9(18)",
    ["Return 1^2 + 2^2 + ... + n^2.", ">>> sum_squares_upto(3)", "14"],
    "L-N * (L-N + 1) * (2 * L-N + 1) / 6",
    {"inputs": {"L-N": 3}, "expect": "14"}))

A(compute("SUM-CUBES-UPTO", "sum_cubes_upto", "number_theory",
    [("L-N", U)], "PIC 9(18)",
    ["Return 1^3 + 2^3 + ... + n^3.", ">>> sum_cubes_upto(3)", "36"],
    "(L-N * (L-N + 1) / 2) ** 2", {"inputs": {"L-N": 3}, "expect": "36"}))

A(compute("LAST-DIGIT", "last_digit", "digits", [("L-N", U)], "PIC 9",
    ["Return the last decimal digit of n.", ">>> last_digit(1234)", "4"],
    "FUNCTION MOD(L-N, 10)", {"inputs": {"L-N": 1234}, "expect": "4"}))

A(compute("DROP-LAST-DIGIT", "drop_last_digit", "digits", [("L-N", U)], U,
    ["Return n with its last digit removed.", ">>> drop_last_digit(1234)", "123"],
    "L-N / 10", {"inputs": {"L-N": 1234}, "expect": "123"}))

A(custom("FIRST-DIGIT", "first_digit", "digits", [("L-N", "PIC 9(9)")], "PIC 9",
    ["Return the leading decimal digit of n.", ">>> first_digit(1234)", "1"],
    """\
           MOVE L-N TO WS-N
           PERFORM UNTIL WS-N < 10
               DIVIDE WS-N BY 10 GIVING WS-N
           END-PERFORM
           MOVE WS-N TO RESULT""",
    {"inputs": {"L-N": 1234}, "expect": "1"},
    ws=["       01 WS-N   PIC 9(9)."]))

A(custom("IS-ARMSTRONG", "is_armstrong", "number_theory",
    [("L-N", "PIC 9(3)")], "PIC 9",
    ["Return 1 if a 3-digit number equals the sum of the cubes of its digits.",
     ">>> is_armstrong(153)", "1"],
    """\
           MOVE 0 TO WS-S
           MOVE L-N TO WS-N
           PERFORM UNTIL WS-N = 0
               DIVIDE WS-N BY 10 GIVING WS-N REMAINDER WS-D
               COMPUTE WS-S = WS-S + WS-D ** 3
           END-PERFORM
           IF WS-S = L-N
               MOVE 1 TO RESULT
           ELSE
               MOVE 0 TO RESULT
           END-IF""",
    {"inputs": {"L-N": 153}, "expect": "1"},
    ws=["       01 WS-N   PIC 9(3).", "       01 WS-D   PIC 9.",
        "       01 WS-S   PIC 9(6)."]))

A(custom("IS-HARSHAD", "is_harshad", "number_theory",
    [("L-N", "PIC 9(9)")], "PIC 9",
    ["Return 1 if n is divisible by the sum of its digits, else 0.",
     ">>> is_harshad(18)", "1"],
    """\
           MOVE 0 TO WS-S
           MOVE L-N TO WS-N
           PERFORM UNTIL WS-N = 0
               DIVIDE WS-N BY 10 GIVING WS-N REMAINDER WS-D
               ADD WS-D TO WS-S
           END-PERFORM
           IF FUNCTION MOD(L-N, WS-S) = 0
               MOVE 1 TO RESULT
           ELSE
               MOVE 0 TO RESULT
           END-IF""",
    {"inputs": {"L-N": 18}, "expect": "1"},
    ws=["       01 WS-N   PIC 9(9).", "       01 WS-D   PIC 9.",
        "       01 WS-S   PIC 9(3)."]))

A(custom("SUM-DIGITS-SQUARED", "sum_digits_squared", "digits",
    [("L-N", "PIC 9(9)")], "PIC 9(4)",
    ["Return the sum of the squares of the digits of n.",
     ">>> sum_digits_squared(123)", "14"],
    """\
           MOVE 0 TO RESULT
           MOVE L-N TO WS-N
           PERFORM UNTIL WS-N = 0
               DIVIDE WS-N BY 10 GIVING WS-N REMAINDER WS-D
               COMPUTE RESULT = RESULT + WS-D * WS-D
           END-PERFORM""",
    {"inputs": {"L-N": 123}, "expect": "14"},
    ws=["       01 WS-N   PIC 9(9).", "       01 WS-D   PIC 9."]))

A(custom("NEXT-PRIME", "next_prime", "number_theory",
    [("L-N", "PIC 9(7)")], "PIC 9(7)",
    ["Return the smallest prime strictly greater than n.",
     ">>> next_prime(7)", "11"],
    """\
           MOVE L-N TO WS-C
           MOVE 0 TO WS-P
           PERFORM UNTIL WS-P = 1
               ADD 1 TO WS-C
               IF WS-C < 2
                   MOVE 0 TO WS-P
               ELSE
                   MOVE 1 TO WS-P
                   PERFORM VARYING WS-I FROM 2 BY 1
                       UNTIL WS-I * WS-I > WS-C
                       IF FUNCTION MOD(WS-C, WS-I) = 0
                           MOVE 0 TO WS-P
                       END-IF
                   END-PERFORM
               END-IF
           END-PERFORM
           MOVE WS-C TO RESULT""",
    {"inputs": {"L-N": 7}, "expect": "11"},
    ws=["       01 WS-C   PIC 9(7).", "       01 WS-I   PIC 9(7).",
        "       01 WS-P   PIC 9."]))

A(custom("NTH-PRIME", "nth_prime", "number_theory",
    [("L-N", "PIC 9(4)")], "PIC 9(7)",
    ["Return the n-th prime number (2 is the first).", ">>> nth_prime(4)", "7"],
    """\
           MOVE 0 TO WS-CNT
           MOVE 1 TO WS-C
           PERFORM UNTIL WS-CNT = L-N
               ADD 1 TO WS-C
               MOVE 1 TO WS-P
               IF WS-C < 2
                   MOVE 0 TO WS-P
               END-IF
               PERFORM VARYING WS-I FROM 2 BY 1 UNTIL WS-I * WS-I > WS-C
                   IF FUNCTION MOD(WS-C, WS-I) = 0
                       MOVE 0 TO WS-P
                   END-IF
               END-PERFORM
               IF WS-P = 1
                   ADD 1 TO WS-CNT
               END-IF
           END-PERFORM
           MOVE WS-C TO RESULT""",
    {"inputs": {"L-N": 4}, "expect": "7"},
    ws=["       01 WS-C    PIC 9(7).", "       01 WS-I    PIC 9(7).",
        "       01 WS-P    PIC 9.", "       01 WS-CNT  PIC 9(4)."]))

A(custom("COUNT-FACTORS-OF", "count_factors_of", "number_theory",
    [("L-N", "PIC 9(12)"), ("L-P", "PIC 9(4)")], "PIC 9(3)",
    ["Return how many times p divides n (the multiplicity of p in n).",
     ">>> count_factors_of(24, 2)", "3"],
    """\
           MOVE 0 TO RESULT
           MOVE L-N TO WS-N
           PERFORM UNTIL FUNCTION MOD(WS-N, L-P) NOT = 0 OR WS-N = 0
               DIVIDE WS-N BY L-P GIVING WS-N
               ADD 1 TO RESULT
           END-PERFORM""",
    {"inputs": {"L-N": 24, "L-P": 2}, "expect": "3"},
    ws=["       01 WS-N   PIC 9(12)."]))

A(custom("IS-COPRIME", "is_coprime", "number_theory",
    [("L-A", "PIC 9(9)"), ("L-B", "PIC 9(9)")], "PIC 9",
    ["Return 1 if a and b share no common factor above 1, else 0.",
     ">>> is_coprime(8, 9)", "1"],
    """\
           MOVE L-A TO WS-A
           MOVE L-B TO WS-B
           PERFORM UNTIL WS-B = 0
               MOVE WS-B TO WS-T
               COMPUTE WS-B = FUNCTION MOD(WS-A, WS-B)
               MOVE WS-T TO WS-A
           END-PERFORM
           IF WS-A = 1
               MOVE 1 TO RESULT
           ELSE
               MOVE 0 TO RESULT
           END-IF""",
    {"inputs": {"L-A": 8, "L-B": 9}, "expect": "1"},
    ws=["       01 WS-A   PIC 9(9).", "       01 WS-B   PIC 9(9).",
        "       01 WS-T   PIC 9(9)."]))


# ╔══════════════════════════════════════════════════════════════════════════╗
# ║ COMBINATORIA                                                              ║
# ╚══════════════════════════════════════════════════════════════════════════╝

A(custom("PERMUTATIONS-NPR", "permutations_npr", "combinatorics",
    [("L-N", "PIC 9(2)"), ("L-R", "PIC 9(2)")], "PIC 9(18)",
    ["Return the number of ordered arrangements nPr.",
     ">>> permutations_npr(5, 2)", "20"],
    """\
           MOVE 1 TO RESULT
           PERFORM VARYING WS-I FROM 0 BY 1 UNTIL WS-I >= L-R
               COMPUTE RESULT = RESULT * (L-N - WS-I)
           END-PERFORM""",
    {"inputs": {"L-N": 5, "L-R": 2}, "expect": "20"},
    ws=["       01 WS-I   PIC 9(2)."]))

A(custom("COMBINATIONS-NCR", "combinations_ncr", "combinatorics",
    [("L-N", "PIC 9(2)"), ("L-R", "PIC 9(2)")], "PIC 9(18)",
    ["Return the number of unordered selections nCr.",
     ">>> combinations_ncr(5, 2)", "10"],
    """\
           MOVE 1 TO WS-NPR
           PERFORM VARYING WS-I FROM 0 BY 1 UNTIL WS-I >= L-R
               COMPUTE WS-NPR = WS-NPR * (L-N - WS-I)
           END-PERFORM
           MOVE 1 TO WS-RF
           PERFORM VARYING WS-I FROM 2 BY 1 UNTIL WS-I > L-R
               COMPUTE WS-RF = WS-RF * WS-I
           END-PERFORM
           COMPUTE RESULT = WS-NPR / WS-RF""",
    {"inputs": {"L-N": 5, "L-R": 2}, "expect": "10"},
    ws=["       01 WS-I    PIC 9(2).", "       01 WS-NPR  PIC 9(18).",
        "       01 WS-RF   PIC 9(18)."]))

A(custom("CATALAN", "catalan_number", "combinatorics",
    [("L-N", "PIC 9(2)")], "PIC 9(18)",
    ["Return the n-th Catalan number.", ">>> catalan_number(3)", "5"],
    """\
           MOVE 1 TO WS-C
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-N
               COMPUTE WS-C = WS-C * 2 * (2 * WS-I - 1) / (WS-I + 1)
           END-PERFORM
           MOVE WS-C TO RESULT""",
    {"inputs": {"L-N": 3}, "expect": "5"},
    ws=["       01 WS-I   PIC 9(2).", "       01 WS-C   PIC 9(18)."]))


# ╔══════════════════════════════════════════════════════════════════════════╗
# ║ BIT (estesi)                                                              ║
# ╚══════════════════════════════════════════════════════════════════════════╝

A(compute("SHIFT-LEFT", "shift_left", "bits", [("L-N", U), ("L-K", "PIC 9(2)")], "PIC 9(18)",
    ["Return n shifted left by k bits (n * 2^k).", ">>> shift_left(3, 2)", "12"],
    "L-N * 2 ** L-K", {"inputs": {"L-N": 3, "L-K": 2}, "expect": "12"}))

A(compute("SHIFT-RIGHT", "shift_right", "bits", [("L-N", U), ("L-K", "PIC 9(2)")], U,
    ["Return n shifted right by k bits (n / 2^k).", ">>> shift_right(12, 2)", "3"],
    "L-N / 2 ** L-K", {"inputs": {"L-N": 12, "L-K": 2}, "expect": "3"}))

A(compute("IS-BIT-SET", "is_bit_set", "bits", [("L-N", U), ("L-K", "PIC 9(2)")], "PIC 9",
    ["Return 1 if bit k (0-indexed) of n is set, else 0.",
     ">>> is_bit_set(13, 2)", "1"],
    "FUNCTION MOD(L-N / 2 ** L-K, 2)",
    {"inputs": {"L-N": 13, "L-K": 2}, "expect": "1"}))

A(compute("LOW-BYTE", "low_byte", "bits", [("L-N", U)], "PIC 9(3)",
    ["Return the low byte of n (n modulo 256).", ">>> low_byte(300)", "44"],
    "FUNCTION MOD(L-N, 256)", {"inputs": {"L-N": 300}, "expect": "44"}))


# ╔══════════════════════════════════════════════════════════════════════════╗
# ║ CARATTERI / ASCII                                                         ║
# ╚══════════════════════════════════════════════════════════════════════════╝

A(compute("CHAR-ORD", "char_ord", "encoding", [("L-CH", "PIC X")], "PIC 9(4)",
    ["Return the ASCII code of a character.", ">>> char_ord(\"A\")", "65"],
    "FUNCTION ORD(L-CH) - 1", {"inputs": {"L-CH": "A"}, "expect": "65"}))

A(custom("CHAR-FROM-CODE", "char_from_code", "encoding",
    [("L-CODE", "PIC 9(4)")], "PIC X",
    ["Return the character with the given ASCII code.",
     ">>> char_from_code(65)", "A"],
    "           MOVE FUNCTION CHAR(L-CODE + 1) TO RESULT",
    {"inputs": {"L-CODE": 65}, "expect": "A"}))

A(compute("DIGIT-CHAR-VALUE", "digit_char_value", "encoding",
    [("L-CH", "PIC X")], "PIC 9",
    ["Return the numeric value of a single digit character.",
     ">>> digit_char_value(\"7\")", "7"],
    "FUNCTION NUMVAL(L-CH)", {"inputs": {"L-CH": "7"}, "expect": "7"}))

A(custom("HEX-DIGIT-VALUE", "hex_digit_value", "encoding",
    [("L-CH", "PIC X")], "PIC 9(2)",
    ["Return the value 0-15 of a hexadecimal digit (0-9, A-F).",
     ">>> hex_digit_value(\"A\")", "10"],
    """\
           EVALUATE TRUE
               WHEN L-CH >= "0" AND L-CH <= "9"
                   COMPUTE RESULT = FUNCTION NUMVAL(L-CH)
               WHEN L-CH >= "A" AND L-CH <= "F"
                   COMPUTE RESULT = FUNCTION ORD(L-CH) - 1 - 55
               WHEN OTHER
                   MOVE 0 TO RESULT
           END-EVALUATE""",
    {"inputs": {"L-CH": "A"}, "expect": "10"}))

A(custom("CAESAR-SHIFT-CHAR", "caesar_shift_char", "encoding",
    [("L-CH", "PIC X"), ("L-K", "PIC 9(2)")], "PIC X",
    ["Shift an uppercase letter forward by k positions (wrapping A-Z).",
     ">>> caesar_shift_char(\"A\", 3)", "D"],
    """\
           COMPUTE WS-O = FUNCTION ORD(L-CH) - 1
           COMPUTE WS-P = FUNCTION MOD(WS-O - 65 + L-K, 26) + 65
           MOVE FUNCTION CHAR(WS-P + 1) TO RESULT""",
    {"inputs": {"L-CH": "A", "L-K": 3}, "expect": "D"},
    ws=["       01 WS-O   PIC 9(4).", "       01 WS-P   PIC 9(4)."]))


# ╔══════════════════════════════════════════════════════════════════════════╗
# ║ PREDICATI SU CARATTERE                                                    ║
# ╚══════════════════════════════════════════════════════════════════════════╝

A(custom("IS-UPPERCASE-CHAR", "is_uppercase_char", "text",
    [("L-CH", "PIC X")], "PIC 9",
    ["Return 1 if the character is an uppercase letter, else 0.",
     ">>> is_uppercase_char(\"A\")", "1"],
    """\
           IF L-CH >= "A" AND L-CH <= "Z"
               MOVE 1 TO RESULT
           ELSE
               MOVE 0 TO RESULT
           END-IF""",
    {"inputs": {"L-CH": "A"}, "expect": "1"}))

A(custom("IS-DIGIT-CHAR", "is_digit_char", "text", [("L-CH", "PIC X")], "PIC 9",
    ["Return 1 if the character is a decimal digit, else 0.",
     ">>> is_digit_char(\"5\")", "1"],
    """\
           IF L-CH >= "0" AND L-CH <= "9"
               MOVE 1 TO RESULT
           ELSE
               MOVE 0 TO RESULT
           END-IF""",
    {"inputs": {"L-CH": "5"}, "expect": "1"}))

A(custom("IS-VOWEL-CHAR", "is_vowel_char", "text", [("L-CH", "PIC X")], "PIC 9",
    ["Return 1 if the character is a vowel (either case), else 0.",
     ">>> is_vowel_char(\"e\")", "1"],
    """\
           IF L-CH = "a" OR L-CH = "e" OR L-CH = "i" OR L-CH = "o" OR
              L-CH = "u" OR L-CH = "A" OR L-CH = "E" OR L-CH = "I" OR
              L-CH = "O" OR L-CH = "U"
               MOVE 1 TO RESULT
           ELSE
               MOVE 0 TO RESULT
           END-IF""",
    {"inputs": {"L-CH": "e"}, "expect": "1"}))

A(custom("COUNT-OCCURRENCES", "count_occurrences", "text",
    [("L-TEXT", "PIC X(100)"), ("L-TARGET", "PIC X")], "PIC 9(4)",
    ["Count how many times the character target occurs in text.",
     ">>> count_occurrences(\"banana\", \"a\")", "3"],
    """\
           MOVE 0 TO RESULT
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 100
               IF L-TEXT(WS-I:1) = L-TARGET
                   ADD 1 TO RESULT
               END-IF
           END-PERFORM""",
    {"inputs": {"L-TEXT": "banana", "L-TARGET": "a"}, "expect": "3"},
    ws=["       01 WS-I   PIC 9(4)."]))


# ╔══════════════════════════════════════════════════════════════════════════╗
# ║ VALUTAZIONE / GRADING                                                     ║
# ╚══════════════════════════════════════════════════════════════════════════╝

A(custom("LETTER-GRADE", "letter_grade", "grading", [("L-SCORE", "PIC 9(3)")], "PIC X",
    ["Return the letter grade A-F for a 0-100 score.",
     ">>> letter_grade(85)", "B"],
    """\
           EVALUATE TRUE
               WHEN L-SCORE >= 90
                   MOVE "A" TO RESULT
               WHEN L-SCORE >= 80
                   MOVE "B" TO RESULT
               WHEN L-SCORE >= 70
                   MOVE "C" TO RESULT
               WHEN L-SCORE >= 60
                   MOVE "D" TO RESULT
               WHEN OTHER
                   MOVE "F" TO RESULT
           END-EVALUATE""",
    {"inputs": {"L-SCORE": 85}, "expect": "B"}))

A(custom("PASS-FAIL", "pass_fail", "grading", [("L-SCORE", "PIC 9(3)")], "PIC 9",
    ["Return 1 if the score is a pass (>= 60), else 0.",
     ">>> pass_fail(72)", "1"],
    """\
           IF L-SCORE >= 60
               MOVE 1 TO RESULT
           ELSE
               MOVE 0 TO RESULT
           END-IF""",
    {"inputs": {"L-SCORE": 72}, "expect": "1"}))

A(custom("FIZZBUZZ-CODE", "fizzbuzz_code", "grading", [("L-N", U)], "PIC 9",
    ["Return 3 if n divides by 15, 1 if by 3, 2 if by 5, else 0.",
     ">>> fizzbuzz_code(15)", "3"],
    """\
           EVALUATE TRUE
               WHEN FUNCTION MOD(L-N, 15) = 0
                   MOVE 3 TO RESULT
               WHEN FUNCTION MOD(L-N, 3) = 0
                   MOVE 1 TO RESULT
               WHEN FUNCTION MOD(L-N, 5) = 0
                   MOVE 2 TO RESULT
               WHEN OTHER
                   MOVE 0 TO RESULT
           END-EVALUATE""",
    {"inputs": {"L-N": 15}, "expect": "3"}))


# ╔══════════════════════════════════════════════════════════════════════════╗
# ║ ARRAY (estesi)                                                            ║
# ╚══════════════════════════════════════════════════════════════════════════╝

A(compute("ARRAY-FIRST", "array_first", "array",
    [("L-VALUES", f"OCCURS 20 TIMES INDEXED BY VI {I}"), ("L-COUNT", "PIC 9(4)")], I,
    ["Return the first of the count values.",
     ">>> array_first([3, 7, 2], 3)", "3"],
    "L-VALUES(1)", {"inputs": {"L-VALUES": [3, 7, 2], "L-COUNT": 3}, "expect": "3"}))

A(compute("ARRAY-LAST", "array_last", "array",
    [("L-VALUES", f"OCCURS 20 TIMES INDEXED BY VI {I}"), ("L-COUNT", "PIC 9(4)")], I,
    ["Return the last of the count values.",
     ">>> array_last([3, 7, 2], 3)", "2"],
    "L-VALUES(L-COUNT)", {"inputs": {"L-VALUES": [3, 7, 2], "L-COUNT": 3}, "expect": "2"}))

A(reduce_arr("COUNT-ODD-VALUES", "count_odd_values", "array",
    ["Return how many of the first count values are odd.",
     ">>> count_odd_values([1, 2, 3, 4, 5], 5)", "3"],
    I, "PIC 9(4)", "0",
    """\
               IF FUNCTION MOD(L-VALUES(WS-I), 2) NOT = 0
                   ADD 1 TO RESULT
               END-IF""",
    {"inputs": {"L-VALUES": [1, 2, 3, 4, 5], "L-COUNT": 5}, "expect": "3"}))

A(reduce_arr("SUM-ODD-VALUES", "sum_odd_values", "array",
    ["Return the sum of the odd values among the first count entries.",
     ">>> sum_odd_values([1, 2, 3, 4], 4)", "4"],
    I, "PIC S9(18)", "0",
    """\
               IF FUNCTION MOD(L-VALUES(WS-I), 2) NOT = 0
                   ADD L-VALUES(WS-I) TO RESULT
               END-IF""",
    {"inputs": {"L-VALUES": [1, 2, 3, 4], "L-COUNT": 4}, "expect": "4"}))

A(reduce_arr("ARRAY-SUM-FLOAT", "array_sum_float", "array",
    ["Return the sum of the first count real values.",
     ">>> array_sum_float([1.5, 2.5], 2)", "4.0"],
    F, F, "0",
    "               ADD L-VALUES(WS-I) TO RESULT",
    {"inputs": {"L-VALUES": [1.5, 2.5], "L-COUNT": 2}, "expect": "4"}))

A(reduce_arr("ARRAY-MAX-FLOAT", "array_max_float", "array",
    ["Return the largest of the first count real values.",
     ">>> array_max_float([1.5, 3.2, 2.1], 3)", "3.2"],
    F, F, None,
    """\
               IF L-VALUES(WS-I) > RESULT
                   MOVE L-VALUES(WS-I) TO RESULT
               END-IF""",
    {"inputs": {"L-VALUES": [1.5, 3.2, 2.1], "L-COUNT": 3}, "expect": "3.2"},
    init_first=True))

A(custom("MAX-ABS", "max_abs", "array",
    [("L-VALUES", f"OCCURS 20 TIMES INDEXED BY VI {I}"), ("L-COUNT", "PIC 9(4)")],
    "PIC 9(18)",
    ["Return the largest absolute value among the first count entries.",
     ">>> max_abs([-5, 2, 3], 3)", "5"],
    """\
           MOVE FUNCTION ABS(L-VALUES(1)) TO RESULT
           PERFORM VARYING WS-I FROM 2 BY 1 UNTIL WS-I > L-COUNT
               COMPUTE WS-A = FUNCTION ABS(L-VALUES(WS-I))
               IF WS-A > RESULT
                   MOVE WS-A TO RESULT
               END-IF
           END-PERFORM""",
    {"inputs": {"L-VALUES": [-5, 2, 3], "L-COUNT": 3}, "expect": "5"},
    ws=["       01 WS-I   PIC 9(4).", "       01 WS-A   PIC 9(18)."]))

A(custom("ARRAY-CONTAINS", "array_contains", "array",
    [("L-VALUES", f"OCCURS 20 TIMES INDEXED BY VI {I}"), ("L-COUNT", "PIC 9(4)"),
     ("L-TARGET", I)], "PIC 9",
    ["Return 1 if target is among the first count values, else 0.",
     ">>> array_contains([1, 2, 3], 3, 2)", "1"],
    """\
           MOVE 0 TO RESULT
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               IF L-VALUES(WS-I) = L-TARGET
                   MOVE 1 TO RESULT
               END-IF
           END-PERFORM""",
    {"inputs": {"L-VALUES": [1, 2, 3], "L-COUNT": 3, "L-TARGET": 2}, "expect": "1"},
    ws=["       01 WS-I   PIC 9(4)."]))

A(custom("COUNT-EQUAL-TO", "count_equal_to", "array",
    [("L-VALUES", f"OCCURS 20 TIMES INDEXED BY VI {I}"), ("L-COUNT", "PIC 9(4)"),
     ("L-TARGET", I)], "PIC 9(4)",
    ["Return how many of the first count values equal target.",
     ">>> count_equal_to([1, 2, 2, 3], 4, 2)", "2"],
    """\
           MOVE 0 TO RESULT
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               IF L-VALUES(WS-I) = L-TARGET
                   ADD 1 TO RESULT
               END-IF
           END-PERFORM""",
    {"inputs": {"L-VALUES": [1, 2, 2, 3], "L-COUNT": 4, "L-TARGET": 2}, "expect": "2"},
    ws=["       01 WS-I   PIC 9(4)."]))

A(custom("COUNT-DISTINCT", "count_distinct", "array",
    [("L-VALUES", f"OCCURS 20 TIMES INDEXED BY VI {I}"), ("L-COUNT", "PIC 9(4)")],
    "PIC 9(4)",
    ["Return how many distinct values are among the first count entries.",
     ">>> count_distinct([1, 2, 2, 3, 3, 3], 6)", "3"],
    """\
           MOVE 0 TO RESULT
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               MOVE 0 TO WS-SEEN
               PERFORM VARYING WS-J FROM 1 BY 1 UNTIL WS-J >= WS-I
                   IF L-VALUES(WS-J) = L-VALUES(WS-I)
                       MOVE 1 TO WS-SEEN
                   END-IF
               END-PERFORM
               IF WS-SEEN = 0
                   ADD 1 TO RESULT
               END-IF
           END-PERFORM""",
    {"inputs": {"L-VALUES": [1, 2, 2, 3, 3, 3], "L-COUNT": 6}, "expect": "3"},
    ws=["       01 WS-I    PIC 9(4).", "       01 WS-J    PIC 9(4).",
        "       01 WS-SEEN PIC 9."]))

A(custom("MEAN-INT", "mean_int", "array",
    [("L-VALUES", f"OCCURS 20 TIMES INDEXED BY VI {I}"), ("L-COUNT", "PIC 9(4)")],
    "PIC S9(18)",
    ["Return the integer (truncated) mean of the first count values.",
     ">>> mean_int([1, 2, 3, 4], 4)", "2"],
    """\
           MOVE 0 TO WS-SUM
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               ADD L-VALUES(WS-I) TO WS-SUM
           END-PERFORM
           COMPUTE RESULT = WS-SUM / L-COUNT""",
    {"inputs": {"L-VALUES": [1, 2, 3, 4], "L-COUNT": 4}, "expect": "2"},
    ws=["       01 WS-I    PIC 9(4).", "       01 WS-SUM  PIC S9(18)."]))

A(custom("SUM-ABS-DIFFS", "sum_abs_diffs", "array",
    [("L-VALUES", f"OCCURS 20 TIMES INDEXED BY VI {I}"), ("L-COUNT", "PIC 9(4)")],
    "PIC 9(18)",
    ["Return the sum of absolute differences of consecutive values.",
     ">>> sum_abs_diffs([1, 3, 2], 3)", "3"],
    """\
           MOVE 0 TO RESULT
           PERFORM VARYING WS-I FROM 2 BY 1 UNTIL WS-I > L-COUNT
               COMPUTE RESULT = RESULT +
                   FUNCTION ABS(L-VALUES(WS-I) - L-VALUES(WS-I - 1))
           END-PERFORM""",
    {"inputs": {"L-VALUES": [1, 3, 2], "L-COUNT": 3}, "expect": "3"},
    ws=["       01 WS-I   PIC 9(4)."]))

A(custom("ARRAY-SECOND-MAX", "array_second_max", "array",
    [("L-VALUES", f"OCCURS 20 TIMES INDEXED BY VI {I}"), ("L-COUNT", "PIC 9(4)")], I,
    ["Return the second largest of the first count values.",
     ">>> array_second_max([3, 7, 2, 9, 1], 5)", "7"],
    """\
           MOVE L-VALUES(1) TO WS-MAX
           MOVE -999999999 TO WS-2ND
           PERFORM VARYING WS-I FROM 2 BY 1 UNTIL WS-I > L-COUNT
               IF L-VALUES(WS-I) > WS-MAX
                   MOVE WS-MAX TO WS-2ND
                   MOVE L-VALUES(WS-I) TO WS-MAX
               ELSE
                   IF L-VALUES(WS-I) > WS-2ND
                       MOVE L-VALUES(WS-I) TO WS-2ND
                   END-IF
               END-IF
           END-PERFORM
           MOVE WS-2ND TO RESULT""",
    {"inputs": {"L-VALUES": [3, 7, 2, 9, 1], "L-COUNT": 5}, "expect": "7"},
    ws=["       01 WS-I    PIC 9(4).", "       01 WS-MAX  PIC S9(9).",
        "       01 WS-2ND  PIC S9(9)."]))

A(custom("SECOND-MIN", "second_min", "array",
    [("L-VALUES", f"OCCURS 20 TIMES INDEXED BY VI {I}"), ("L-COUNT", "PIC 9(4)")], I,
    ["Return the second smallest of the first count values.",
     ">>> second_min([3, 1, 2], 3)", "2"],
    """\
           MOVE L-VALUES(1) TO WS-MIN
           MOVE 999999999 TO WS-2ND
           PERFORM VARYING WS-I FROM 2 BY 1 UNTIL WS-I > L-COUNT
               IF L-VALUES(WS-I) < WS-MIN
                   MOVE WS-MIN TO WS-2ND
                   MOVE L-VALUES(WS-I) TO WS-MIN
               ELSE
                   IF L-VALUES(WS-I) < WS-2ND
                       MOVE L-VALUES(WS-I) TO WS-2ND
                   END-IF
               END-IF
           END-PERFORM
           MOVE WS-2ND TO RESULT""",
    {"inputs": {"L-VALUES": [3, 1, 2], "L-COUNT": 3}, "expect": "2"},
    ws=["       01 WS-I    PIC 9(4).", "       01 WS-MIN  PIC S9(9).",
        "       01 WS-2ND  PIC S9(9)."]))

A(custom("IS-SORTED-ASC", "is_sorted_asc", "sorting",
    [("L-VALUES", f"OCCURS 20 TIMES INDEXED BY VI {I}"), ("L-COUNT", "PIC 9(4)")],
    "PIC 9",
    ["Return 1 if the first count values are non-decreasing, else 0.",
     ">>> is_sorted_asc([1, 2, 2, 5], 4)", "1"],
    """\
           MOVE 1 TO RESULT
           PERFORM VARYING WS-I FROM 2 BY 1 UNTIL WS-I > L-COUNT
               IF L-VALUES(WS-I) < L-VALUES(WS-I - 1)
                   MOVE 0 TO RESULT
               END-IF
           END-PERFORM""",
    {"inputs": {"L-VALUES": [1, 2, 2, 5], "L-COUNT": 4}, "expect": "1"},
    ws=["       01 WS-I   PIC 9(4)."]))

A(custom("IS-SORTED-DESC", "is_sorted_desc", "sorting",
    [("L-VALUES", f"OCCURS 20 TIMES INDEXED BY VI {I}"), ("L-COUNT", "PIC 9(4)")],
    "PIC 9",
    ["Return 1 if the first count values are non-increasing, else 0.",
     ">>> is_sorted_desc([5, 3, 3, 1], 4)", "1"],
    """\
           MOVE 1 TO RESULT
           PERFORM VARYING WS-I FROM 2 BY 1 UNTIL WS-I > L-COUNT
               IF L-VALUES(WS-I) > L-VALUES(WS-I - 1)
                   MOVE 0 TO RESULT
               END-IF
           END-PERFORM""",
    {"inputs": {"L-VALUES": [5, 3, 3, 1], "L-COUNT": 4}, "expect": "1"},
    ws=["       01 WS-I   PIC 9(4)."]))

A(custom("COUNT-INVERSIONS", "count_inversions", "sorting",
    [("L-VALUES", f"OCCURS 20 TIMES INDEXED BY VI {I}"), ("L-COUNT", "PIC 9(4)")],
    "PIC 9(6)",
    ["Return the number of out-of-order pairs (i<j with a[i]>a[j]).",
     ">>> count_inversions([2, 1, 3], 3)", "1"],
    """\
           MOVE 0 TO RESULT
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               PERFORM VARYING WS-J FROM WS-I BY 1 UNTIL WS-J > L-COUNT
                   IF L-VALUES(WS-I) > L-VALUES(WS-J)
                       ADD 1 TO RESULT
                   END-IF
               END-PERFORM
           END-PERFORM""",
    {"inputs": {"L-VALUES": [2, 1, 3], "L-COUNT": 3}, "expect": "1"},
    ws=["       01 WS-I   PIC 9(4).", "       01 WS-J   PIC 9(4)."]))


# ╔══════════════════════════════════════════════════════════════════════════╗
# ║ MATRICI (array piatto: elemento (r,c) = M((r-1)*cols + c))                ║
# ╚══════════════════════════════════════════════════════════════════════════╝

A(custom("MATRIX-TRACE", "matrix_trace", "matrix",
    [("L-MATRIX", f"OCCURS 25 TIMES INDEXED BY MI {I}"), ("L-N", "PIC 9(2)")],
    "PIC S9(18)",
    ["Return the trace (diagonal sum) of an n x n matrix stored row-major.",
     ">>> matrix_trace([1,2,3,4,5,6,7,8,9], 3)", "15"],
    """\
           MOVE 0 TO RESULT
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-N
               COMPUTE WS-IDX = (WS-I - 1) * L-N + WS-I
               ADD L-MATRIX(WS-IDX) TO RESULT
           END-PERFORM""",
    {"inputs": {"L-MATRIX": [1, 2, 3, 4, 5, 6, 7, 8, 9], "L-N": 3}, "expect": "15"},
    ws=["       01 WS-I    PIC 9(2).", "       01 WS-IDX  PIC 9(3)."]))

A(custom("MATRIX-ROW-SUM", "matrix_row_sum", "matrix",
    [("L-MATRIX", f"OCCURS 25 TIMES INDEXED BY MI {I}"), ("L-COLS", "PIC 9(2)"),
     ("L-ROW", "PIC 9(2)")], "PIC S9(18)",
    ["Return the sum of a given row of a row-major matrix.",
     ">>> matrix_row_sum([1,2,3,4,5,6], 3, 2)", "15"],
    """\
           MOVE 0 TO RESULT
           PERFORM VARYING WS-C FROM 1 BY 1 UNTIL WS-C > L-COLS
               COMPUTE WS-IDX = (L-ROW - 1) * L-COLS + WS-C
               ADD L-MATRIX(WS-IDX) TO RESULT
           END-PERFORM""",
    {"inputs": {"L-MATRIX": [1, 2, 3, 4, 5, 6], "L-COLS": 3, "L-ROW": 2},
     "expect": "15"},
    ws=["       01 WS-C    PIC 9(2).", "       01 WS-IDX  PIC 9(3)."]))

A(custom("MATRIX-MAX", "matrix_max", "matrix",
    [("L-MATRIX", f"OCCURS 25 TIMES INDEXED BY MI {I}"), ("L-COUNT", "PIC 9(2)")], I,
    ["Return the largest element among the first count matrix cells.",
     ">>> matrix_max([3,7,2,9,1,4], 6)", "9"],
    """\
           MOVE L-MATRIX(1) TO RESULT
           PERFORM VARYING WS-I FROM 2 BY 1 UNTIL WS-I > L-COUNT
               IF L-MATRIX(WS-I) > RESULT
                   MOVE L-MATRIX(WS-I) TO RESULT
               END-IF
           END-PERFORM""",
    {"inputs": {"L-MATRIX": [3, 7, 2, 9, 1, 4], "L-COUNT": 6}, "expect": "9"},
    ws=["       01 WS-I   PIC 9(2)."]))

A(custom("MATRIX-IS-DIAGONAL", "matrix_is_diagonal", "matrix",
    [("L-MATRIX", f"OCCURS 25 TIMES INDEXED BY MI {I}"), ("L-N", "PIC 9(2)")], "PIC 9",
    ["Return 1 if all off-diagonal cells of an n x n matrix are zero.",
     ">>> matrix_is_diagonal([5,0,0,3], 2)", "1"],
    """\
           MOVE 1 TO RESULT
           PERFORM VARYING WS-R FROM 1 BY 1 UNTIL WS-R > L-N
               PERFORM VARYING WS-C FROM 1 BY 1 UNTIL WS-C > L-N
                   IF WS-R NOT = WS-C
                       COMPUTE WS-IDX = (WS-R - 1) * L-N + WS-C
                       IF L-MATRIX(WS-IDX) NOT = 0
                           MOVE 0 TO RESULT
                       END-IF
                   END-IF
               END-PERFORM
           END-PERFORM""",
    {"inputs": {"L-MATRIX": [5, 0, 0, 3], "L-N": 2}, "expect": "1"},
    ws=["       01 WS-R    PIC 9(2).", "       01 WS-C    PIC 9(2).",
        "       01 WS-IDX  PIC 9(3)."]))


# ╔══════════════════════════════════════════════════════════════════════════╗
# ║ STRINGHE (estese)                                                         ║
# ╚══════════════════════════════════════════════════════════════════════════╝

A(custom("CONTAINS-CHAR", "contains_char", "text",
    [("L-TEXT", "PIC X(100)"), ("L-TARGET", "PIC X")], "PIC 9",
    ["Return 1 if text contains the character target, else 0.",
     ">>> contains_char(\"banana\", \"n\")", "1"],
    """\
           MOVE 0 TO RESULT
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 100
               IF L-TEXT(WS-I:1) = L-TARGET
                   MOVE 1 TO RESULT
               END-IF
           END-PERFORM""",
    {"inputs": {"L-TEXT": "banana", "L-TARGET": "n"}, "expect": "1"},
    ws=["       01 WS-I   PIC 9(4)."]))

A(custom("FIRST-VOWEL-POS", "first_vowel_pos", "text",
    [("L-TEXT", "PIC X(50)")], "PIC 9(4)",
    ["Return the position of the first vowel in text, or 0 if none.",
     ">>> first_vowel_pos(\"cobol\")", "2"],
    """\
           MOVE 0 TO RESULT
           MOVE FUNCTION UPPER-CASE(L-TEXT) TO WS-T
           PERFORM VARYING WS-I FROM 50 BY -1 UNTIL WS-I < 1
               MOVE WS-T(WS-I:1) TO WS-C
               IF WS-C = "A" OR WS-C = "E" OR WS-C = "I" OR
                  WS-C = "O" OR WS-C = "U"
                   MOVE WS-I TO RESULT
               END-IF
           END-PERFORM""",
    {"inputs": {"L-TEXT": "cobol"}, "expect": "2"},
    ws=["       01 WS-I   PIC 9(4).", "       01 WS-T   PIC X(50).",
        "       01 WS-C   PIC X."]))

A(custom("ASCII-SUM", "ascii_sum", "text",
    [("L-TEXT", "PIC X(50)"), ("L-LEN", "PIC 9(2)")], "PIC 9(6)",
    ["Return the sum of the ASCII codes of the first len characters.",
     ">>> ascii_sum(\"AB\", 2)", "131"],
    """\
           MOVE 0 TO RESULT
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-LEN
               COMPUTE RESULT =
                   RESULT + FUNCTION ORD(L-TEXT(WS-I:1)) - 1
           END-PERFORM""",
    {"inputs": {"L-TEXT": "AB", "L-LEN": 2}, "expect": "131"},
    ws=["       01 WS-I   PIC 9(4)."]))

A(custom("FIRST-N-CHARS", "first_n_chars", "string",
    [("L-TEXT", "PIC X(50)"), ("L-N", "PIC 9(2)")], "PIC X(50)",
    ["Return the first n characters of text.",
     ">>> first_n_chars(\"cobol\", 3)", "cob"],
    """\
           MOVE SPACES TO RESULT
           MOVE L-TEXT(1:L-N) TO RESULT(1:L-N)""",
    {"inputs": {"L-TEXT": "cobol", "L-N": 3}, "expect": "cob"}))

A(custom("LAST-CHAR", "last_char", "string",
    [("L-TEXT", "PIC X(50)"), ("L-LEN", "PIC 9(2)")], "PIC X",
    ["Return the character at position len (the last meaningful character).",
     ">>> last_char(\"cobol\", 5)", "l"],
    "           MOVE L-TEXT(L-LEN:1) TO RESULT",
    {"inputs": {"L-TEXT": "cobol", "L-LEN": 5}, "expect": "l"}))

A(custom("IS-LETTER-CHAR", "is_letter_char", "text", [("L-CH", "PIC X")], "PIC 9",
    ["Return 1 if the character is a letter, else 0.",
     ">>> is_letter_char(\"x\")", "1"],
    """\
           IF (L-CH >= "A" AND L-CH <= "Z") OR
              (L-CH >= "a" AND L-CH <= "z")
               MOVE 1 TO RESULT
           ELSE
               MOVE 0 TO RESULT
           END-IF""",
    {"inputs": {"L-CH": "x"}, "expect": "1"}))

A(custom("SWAP-CASE-CHAR", "swap_case_char", "string", [("L-CH", "PIC X")], "PIC X",
    ["Return the character with its letter case swapped.",
     ">>> swap_case_char(\"a\")", "A"],
    """\
           EVALUATE TRUE
               WHEN L-CH >= "a" AND L-CH <= "z"
                   MOVE FUNCTION UPPER-CASE(L-CH) TO RESULT
               WHEN L-CH >= "A" AND L-CH <= "Z"
                   MOVE FUNCTION LOWER-CASE(L-CH) TO RESULT
               WHEN OTHER
                   MOVE L-CH TO RESULT
           END-EVALUATE""",
    {"inputs": {"L-CH": "a"}, "expect": "A"}))


# ╔══════════════════════════════════════════════════════════════════════════╗
# ║ DATE (estese)                                                             ║
# ╚══════════════════════════════════════════════════════════════════════════╝

A(custom("IS-WEEKEND", "is_weekend", "dates", [("L-DAY", "PIC 9(1)")], "PIC 9",
    ["Return 1 if a weekday number (1=Mon..7=Sun) is a weekend day.",
     ">>> is_weekend(6)", "1"],
    """\
           IF L-DAY >= 6
               MOVE 1 TO RESULT
           ELSE
               MOVE 0 TO RESULT
           END-IF""",
    {"inputs": {"L-DAY": 6}, "expect": "1"}))

A(compute("DAYS-LEFT-IN-WEEK", "days_left_in_week", "dates",
    [("L-DAY", "PIC 9(1)")], "PIC 9",
    ["Return how many days remain in the week after a weekday (1..7).",
     ">>> days_left_in_week(3)", "4"],
    "7 - L-DAY", {"inputs": {"L-DAY": 3}, "expect": "4"}))

A(custom("SEASON-CODE", "season_code", "dates", [("L-MONTH", "PIC 9(2)")], "PIC 9",
    ["Return the season (1=winter,2=spring,3=summer,4=autumn) of a month.",
     ">>> season_code(4)", "2"],
    """\
           EVALUATE L-MONTH
               WHEN 12
                   MOVE 1 TO RESULT
               WHEN 1
                   MOVE 1 TO RESULT
               WHEN 2
                   MOVE 1 TO RESULT
               WHEN 3 THRU 5
                   MOVE 2 TO RESULT
               WHEN 6 THRU 8
                   MOVE 3 TO RESULT
               WHEN OTHER
                   MOVE 4 TO RESULT
           END-EVALUATE""",
    {"inputs": {"L-MONTH": 4}, "expect": "2"}))

A(custom("IS-FIRST-HALF-YEAR", "is_first_half_year", "dates",
    [("L-MONTH", "PIC 9(2)")], "PIC 9",
    ["Return 1 if the month is in the first half of the year, else 0.",
     ">>> is_first_half_year(4)", "1"],
    """\
           IF L-MONTH <= 6
               MOVE 1 TO RESULT
           ELSE
               MOVE 0 TO RESULT
           END-IF""",
    {"inputs": {"L-MONTH": 4}, "expect": "1"}))

A(compute("AGE-YEARS", "age_years", "dates",
    [("L-BIRTH", "PIC 9(4)"), ("L-CURRENT", "PIC 9(4)")], "PIC 9(3)",
    ["Return an age in whole years from birth year and current year.",
     ">>> age_years(1990, 2020)", "30"],
    "L-CURRENT - L-BIRTH",
    {"inputs": {"L-BIRTH": 1990, "L-CURRENT": 2020}, "expect": "30"}))


# ╔══════════════════════════════════════════════════════════════════════════╗
# ║ FINANZA / RETAIL (altre)                                                  ║
# ╚══════════════════════════════════════════════════════════════════════════╝

A(custom("TWO-DISCOUNTS", "two_discounts", "retail",
    [("L-PRICE", F), ("L-D1", F), ("L-D2", F)], F,
    ["Return the price after applying two successive percentage discounts.",
     ">>> two_discounts(100.0, 10.0, 20.0)", "72.0"],
    """\
           COMPUTE RESULT =
               L-PRICE * (1 - L-D1 / 100) * (1 - L-D2 / 100)""",
    {"inputs": {"L-PRICE": 100, "L-D1": 10, "L-D2": 20}, "expect": "72"}))

A(compute("PRICE-PER-100G", "price_per_100g", "retail",
    [("L-PRICE", F), ("L-GRAMS", F)], F,
    ["Return the price per 100 grams of a product.",
     ">>> price_per_100g(2.0, 250.0)", "0.8"],
    "L-PRICE / L-GRAMS * 100",
    {"inputs": {"L-PRICE": 2, "L-GRAMS": 250}, "expect": "0.8"}))

A(compute("FUEL-EFFICIENCY", "fuel_efficiency", "physics",
    [("L-DIST", F), ("L-FUEL", F)], F,
    ["Return distance travelled per unit of fuel.",
     ">>> fuel_efficiency(500.0, 40.0)", "12.5"],
    "L-DIST / L-FUEL", {"inputs": {"L-DIST": 500, "L-FUEL": 40}, "expect": "12.5"}))


# ╔══════════════════════════════════════════════════════════════════════════╗
# ║ TEORIA DEI NUMERI (altre)                                                 ║
# ╚══════════════════════════════════════════════════════════════════════════╝

A(custom("IS-MULTIPLE-OF-BOTH", "is_multiple_of_both", "number_theory",
    [("L-N", U), ("L-A", U), ("L-B", U)], "PIC 9",
    ["Return 1 if n is a multiple of both a and b, else 0.",
     ">>> is_multiple_of_both(30, 5, 6)", "1"],
    """\
           IF FUNCTION MOD(L-N, L-A) = 0 AND FUNCTION MOD(L-N, L-B) = 0
               MOVE 1 TO RESULT
           ELSE
               MOVE 0 TO RESULT
           END-IF""",
    {"inputs": {"L-N": 30, "L-A": 5, "L-B": 6}, "expect": "1"}))

A(custom("SUM-MULTIPLES-3-5", "sum_multiples_3_5_below", "number_theory",
    [("L-N", "PIC 9(7)")], "PIC 9(12)",
    ["Return the sum of numbers below n that are multiples of 3 or 5.",
     ">>> sum_multiples_3_5_below(10)", "23"],
    """\
           MOVE 0 TO RESULT
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I >= L-N
               IF FUNCTION MOD(WS-I, 3) = 0 OR FUNCTION MOD(WS-I, 5) = 0
                   ADD WS-I TO RESULT
               END-IF
           END-PERFORM""",
    {"inputs": {"L-N": 10}, "expect": "23"},
    ws=["       01 WS-I   PIC 9(7)."]))

A(custom("COUNT-ODD-DIVISORS", "count_odd_divisors", "number_theory",
    [("L-N", "PIC 9(7)")], "PIC 9(5)",
    ["Return how many odd numbers divide n exactly.",
     ">>> count_odd_divisors(12)", "2"],
    """\
           MOVE 0 TO RESULT
           PERFORM VARYING WS-I FROM 1 BY 2 UNTIL WS-I > L-N
               IF FUNCTION MOD(L-N, WS-I) = 0
                   ADD 1 TO RESULT
               END-IF
           END-PERFORM""",
    {"inputs": {"L-N": 12}, "expect": "2"},
    ws=["       01 WS-I   PIC 9(7)."]))

A(custom("COUNT-COMMON-DIVISORS", "count_common_divisors", "number_theory",
    [("L-A", "PIC 9(7)"), ("L-B", "PIC 9(7)")], "PIC 9(5)",
    ["Return how many positive integers divide both a and b.",
     ">>> count_common_divisors(12, 18)", "4"],
    """\
           MOVE L-A TO WS-A
           MOVE L-B TO WS-B
           PERFORM UNTIL WS-B = 0
               MOVE WS-B TO WS-T
               COMPUTE WS-B = FUNCTION MOD(WS-A, WS-B)
               MOVE WS-T TO WS-A
           END-PERFORM
           MOVE 0 TO RESULT
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > WS-A
               IF FUNCTION MOD(WS-A, WS-I) = 0
                   ADD 1 TO RESULT
               END-IF
           END-PERFORM""",
    {"inputs": {"L-A": 12, "L-B": 18}, "expect": "4"},
    ws=["       01 WS-A   PIC 9(7).", "       01 WS-B   PIC 9(7).",
        "       01 WS-T   PIC 9(7).", "       01 WS-I   PIC 9(7)."]))

A(custom("IS-SQUARE", "is_square", "number_theory", [("L-N", "PIC 9(9)")], "PIC 9",
    ["Return 1 if n is a perfect square, else 0.", ">>> is_square(16)", "1"],
    """\
           COMPUTE WS-R = FUNCTION INTEGER-PART(FUNCTION SQRT(L-N))
           IF WS-R * WS-R = L-N
               MOVE 1 TO RESULT
           ELSE
               MOVE 0 TO RESULT
           END-IF""",
    {"inputs": {"L-N": 16}, "expect": "1"},
    ws=["       01 WS-R   PIC 9(9)."]))

A(custom("IS-CUBE", "is_cube", "number_theory", [("L-N", "PIC 9(9)")], "PIC 9",
    ["Return 1 if n is a perfect cube, else 0.", ">>> is_cube(27)", "1"],
    """\
           COMPUTE WS-R =
               FUNCTION INTEGER-PART(L-N ** (1.0 / 3.0) + 0.5)
           IF WS-R ** 3 = L-N
               MOVE 1 TO RESULT
           ELSE
               MOVE 0 TO RESULT
           END-IF""",
    {"inputs": {"L-N": 27}, "expect": "1"},
    ws=["       01 WS-R   PIC 9(9)."]))

A(compute("INT-SQRT", "int_sqrt", "number_theory", [("L-N", "PIC 9(9)")], "PIC 9(5)",
    ["Return the integer part of the square root of n.",
     ">>> int_sqrt(17)", "4"],
    "FUNCTION INTEGER-PART(FUNCTION SQRT(L-N))",
    {"inputs": {"L-N": 17}, "expect": "4"}))


# ╔══════════════════════════════════════════════════════════════════════════╗
# ║ GEOMETRIA / FISICA (altre)                                                ║
# ╚══════════════════════════════════════════════════════════════════════════╝

A(custom("TRIANGLE-IS-RIGHT", "triangle_is_right", "geometry",
    [("L-A", U), ("L-B", U), ("L-C", U)], "PIC 9",
    ["Return 1 if three side lengths form a right triangle, else 0.",
     ">>> triangle_is_right(3, 4, 5)", "1"],
    """\
           IF L-A ** 2 + L-B ** 2 = L-C ** 2 OR
              L-A ** 2 + L-C ** 2 = L-B ** 2 OR
              L-B ** 2 + L-C ** 2 = L-A ** 2
               MOVE 1 TO RESULT
           ELSE
               MOVE 0 TO RESULT
           END-IF""",
    {"inputs": {"L-A": 3, "L-B": 4, "L-C": 5}, "expect": "1"}))

A(custom("TRIANGLE-TYPE", "triangle_type", "geometry",
    [("L-A", U), ("L-B", U), ("L-C", U)], "PIC 9",
    ["Return 1 equilateral, 2 isosceles, 3 scalene for three side lengths.",
     ">>> triangle_type(3, 3, 3)", "1"],
    """\
           EVALUATE TRUE
               WHEN L-A = L-B AND L-B = L-C
                   MOVE 1 TO RESULT
               WHEN L-A = L-B OR L-B = L-C OR L-A = L-C
                   MOVE 2 TO RESULT
               WHEN OTHER
                   MOVE 3 TO RESULT
           END-EVALUATE""",
    {"inputs": {"L-A": 3, "L-B": 3, "L-C": 3}, "expect": "1"}))

A(compute("CIRCLE-AREA-FROM-DIAM", "circle_area_from_diameter", "geometry",
    [("L-D", F)], F,
    ["Return the area of a circle given its diameter.",
     ">>> circle_area_from_diameter(4.0)", "12.5664"],
    "3.14159265 * (L-D / 2) ** 2", {"inputs": {"L-D": 4}, "expect": "12.5664"}))

A(compute("SEMIPERIMETER", "semiperimeter", "geometry",
    [("L-A", F), ("L-B", F), ("L-C", F)], F,
    ["Return half the perimeter of a triangle.",
     ">>> semiperimeter(3.0, 4.0, 5.0)", "6.0"],
    "(L-A + L-B + L-C) / 2",
    {"inputs": {"L-A": 3, "L-B": 4, "L-C": 5}, "expect": "6"}))

A(compute("POTENTIAL-ENERGY", "potential_energy", "physics",
    [("L-MASS", F), ("L-HEIGHT", F)], F,
    ["Return gravitational potential energy m*g*h with g = 9.81.",
     ">>> potential_energy(2.0, 5.0)", "98.1"],
    "L-MASS * 9.81 * L-HEIGHT",
    {"inputs": {"L-MASS": 2, "L-HEIGHT": 5}, "expect": "98.1"}))

A(compute("ACCELERATION", "acceleration", "physics",
    [("L-V2", F), ("L-V1", F), ("L-TIME", F)], F,
    ["Return acceleration = (v2 - v1) / time.",
     ">>> acceleration(20.0, 0.0, 4.0)", "5.0"],
    "(L-V2 - L-V1) / L-TIME",
    {"inputs": {"L-V2": 20, "L-V1": 0, "L-TIME": 4}, "expect": "5"}))

A(compute("FAHRENHEIT-TO-KELVIN", "fahrenheit_to_kelvin", "temperature",
    [("L-F", F)], F,
    ["Convert Fahrenheit to Kelvin.", ">>> fahrenheit_to_kelvin(32.0)", "273.15"],
    "(L-F - 32) * 5 / 9 + 273.15", {"inputs": {"L-F": 32}, "expect": "273.15"}))

A(custom("WATER-FREEZES", "water_freezes", "physics", [("L-CELSIUS", I)], "PIC 9",
    ["Return 1 if water freezes at the given Celsius temperature, else 0.",
     ">>> water_freezes(-5)", "1"],
    """\
           IF L-CELSIUS <= 0
               MOVE 1 TO RESULT
           ELSE
               MOVE 0 TO RESULT
           END-IF""",
    {"inputs": {"L-CELSIUS": -5}, "expect": "1"}))


# ╔══════════════════════════════════════════════════════════════════════════╗
# ║ BIT (altre)                                                               ║
# ╚══════════════════════════════════════════════════════════════════════════╝

A(compute("HIGH-NIBBLE", "high_nibble", "bits", [("L-N", "PIC 9(3)")], "PIC 9(2)",
    ["Return the high nibble of a byte (value 0-255).", ">>> high_nibble(200)", "12"],
    "FUNCTION MOD(L-N / 16, 16)", {"inputs": {"L-N": 200}, "expect": "12"}))

A(compute("LOW-NIBBLE", "low_nibble", "bits", [("L-N", "PIC 9(3)")], "PIC 9(2)",
    ["Return the low nibble of a byte (value 0-255).", ">>> low_nibble(200)", "8"],
    "FUNCTION MOD(L-N, 16)", {"inputs": {"L-N": 200}, "expect": "8"}))

A(custom("PARITY-BIT", "parity_bit", "bits", [("L-VALUE", "PIC 9(10)")], "PIC 9",
    ["Return the parity (1 if an odd number of bits are set, else 0).",
     ">>> parity_bit(7)", "1"],
    """\
           MOVE 0 TO RESULT
           MOVE L-VALUE TO WS-N
           PERFORM UNTIL WS-N = 0
               DIVIDE WS-N BY 2 GIVING WS-N REMAINDER WS-R
               IF WS-R = 1
                   ADD 1 TO RESULT
               END-IF
           END-PERFORM
           COMPUTE RESULT = FUNCTION MOD(RESULT, 2)""",
    {"inputs": {"L-VALUE": 7}, "expect": "1"},
    ws=["       01 WS-N   PIC 9(10).", "       01 WS-R   PIC 9."]))

A(custom("ZERO-BITS-IN-BYTE", "zero_bits_in_byte", "bits",
    [("L-VALUE", "PIC 9(3)")], "PIC 9(2)",
    ["Return how many of the 8 bits of a byte (0-255) are zero.",
     ">>> zero_bits_in_byte(7)", "5"],
    """\
           MOVE 0 TO WS-ONES
           MOVE L-VALUE TO WS-N
           PERFORM UNTIL WS-N = 0
               DIVIDE WS-N BY 2 GIVING WS-N REMAINDER WS-R
               IF WS-R = 1
                   ADD 1 TO WS-ONES
               END-IF
           END-PERFORM
           COMPUTE RESULT = 8 - WS-ONES""",
    {"inputs": {"L-VALUE": 7}, "expect": "5"},
    ws=["       01 WS-N    PIC 9(3).", "       01 WS-R    PIC 9.",
        "       01 WS-ONES PIC 9(2)."]))


# ╔══════════════════════════════════════════════════════════════════════════╗
# ║ STATISTICA (estesa)                                                       ║
# ╚══════════════════════════════════════════════════════════════════════════╝

A(custom("VARIANCE", "variance", "statistics",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI COMP-2"), ("L-COUNT", "PIC 9(4)")],
    F,
    ["Return the population variance of the first count values.",
     ">>> variance([2.0, 4.0, 6.0], 3)", "2.6667"],
    """\
           MOVE 0 TO WS-SUM
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               ADD L-VALUES(WS-I) TO WS-SUM
           END-PERFORM
           COMPUTE WS-MEAN = WS-SUM / L-COUNT
           MOVE 0 TO WS-SUM
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               COMPUTE WS-SUM = WS-SUM
                   + (L-VALUES(WS-I) - WS-MEAN) ** 2
           END-PERFORM
           COMPUTE RESULT = WS-SUM / L-COUNT""",
    {"inputs": {"L-VALUES": [2, 4, 6], "L-COUNT": 3}, "expect": "2.6667"},
    ws=["       01 WS-I    PIC 9(4).", "       01 WS-SUM  COMP-2.",
        "       01 WS-MEAN COMP-2."]))

A(custom("STD-DEV", "std_dev", "statistics",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI COMP-2"), ("L-COUNT", "PIC 9(4)")],
    F,
    ["Return the population standard deviation of the first count values.",
     ">>> std_dev([2.0, 4.0, 6.0], 3)", "1.633"],
    """\
           MOVE 0 TO WS-SUM
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               ADD L-VALUES(WS-I) TO WS-SUM
           END-PERFORM
           COMPUTE WS-MEAN = WS-SUM / L-COUNT
           MOVE 0 TO WS-SUM
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               COMPUTE WS-SUM = WS-SUM
                   + (L-VALUES(WS-I) - WS-MEAN) ** 2
           END-PERFORM
           COMPUTE RESULT = FUNCTION SQRT(WS-SUM / L-COUNT)""",
    {"inputs": {"L-VALUES": [2, 4, 6], "L-COUNT": 3}, "expect": "1.633"},
    ws=["       01 WS-I    PIC 9(4).", "       01 WS-SUM  COMP-2.",
        "       01 WS-MEAN COMP-2."]))

A(custom("MEDIAN-SORTED", "median_sorted", "statistics",
    [("L-VALUES", "OCCURS 20 TIMES INDEXED BY VI COMP-2"), ("L-COUNT", "PIC 9(4)")],
    F,
    ["Return the median of an already-sorted list of count values.",
     ">>> median_sorted([1.0, 2.0, 3.0, 4.0, 5.0], 5)", "3.0"],
    """\
           IF FUNCTION MOD(L-COUNT, 2) = 1
               COMPUTE WS-MID = (L-COUNT + 1) / 2
               MOVE L-VALUES(WS-MID) TO RESULT
           ELSE
               COMPUTE WS-MID = L-COUNT / 2
               COMPUTE RESULT =
                   (L-VALUES(WS-MID) + L-VALUES(WS-MID + 1)) / 2
           END-IF""",
    {"inputs": {"L-VALUES": [1, 2, 3, 4, 5], "L-COUNT": 5}, "expect": "3"},
    ws=["       01 WS-MID  PIC 9(4)."]))


# ╔══════════════════════════════════════════════════════════════════════════╗
# ║ BANCA / INVENTARIO / ALTRE                                                ║
# ╚══════════════════════════════════════════════════════════════════════════╝

A(compute("BALANCE-DEPOSIT", "balance_after_deposit", "banking",
    [("L-BALANCE", F), ("L-AMOUNT", F)], F,
    ["Return the balance after a deposit.",
     ">>> balance_after_deposit(100.0, 50.0)", "150.0"],
    "L-BALANCE + L-AMOUNT",
    {"inputs": {"L-BALANCE": 100, "L-AMOUNT": 50}, "expect": "150"}))

A(compute("BALANCE-WITHDRAW", "balance_after_withdrawal", "banking",
    [("L-BALANCE", F), ("L-AMOUNT", F)], F,
    ["Return the balance after a withdrawal.",
     ">>> balance_after_withdrawal(100.0, 30.0)", "70.0"],
    "L-BALANCE - L-AMOUNT",
    {"inputs": {"L-BALANCE": 100, "L-AMOUNT": 30}, "expect": "70"}))

A(custom("OVERDRAFT-FLAG", "overdraft_flag", "banking", [("L-BALANCE", I)], "PIC 9",
    ["Return 1 if a balance is negative (overdrawn), else 0.",
     ">>> overdraft_flag(-5)", "1"],
    """\
           IF L-BALANCE < 0
               MOVE 1 TO RESULT
           ELSE
               MOVE 0 TO RESULT
           END-IF""",
    {"inputs": {"L-BALANCE": -5}, "expect": "1"}))

A(compute("MONTHLY-INTEREST", "monthly_interest", "banking",
    [("L-PRINCIPAL", F), ("L-ANNUAL-RATE", F)], F,
    ["Return one month of interest from an annual rate (a fraction).",
     ">>> monthly_interest(1200.0, 0.12)", "12.0"],
    "L-PRINCIPAL * L-ANNUAL-RATE / 12",
    {"inputs": {"L-PRINCIPAL": 1200, "L-ANNUAL-RATE": 0.12}, "expect": "12"}))

A(compute("CENTS-TO-DOLLARS", "cents_to_dollars", "finance", [("L-CENTS", U)], F,
    ["Convert a whole number of cents to dollars.",
     ">>> cents_to_dollars(250)", "2.5"],
    "L-CENTS / 100", {"inputs": {"L-CENTS": 250}, "expect": "2.5"}))

A(compute("DOLLARS-TO-CENTS", "dollars_to_cents", "finance", [("L-DOLLARS", F)], U,
    ["Convert dollars to a whole number of cents.",
     ">>> dollars_to_cents(2.5)", "250"],
    "L-DOLLARS * 100", {"inputs": {"L-DOLLARS": 2.5}, "expect": "250"}))

A(compute("APR-TO-MONTHLY", "apr_to_monthly", "finance", [("L-APR", F)], F,
    ["Return the monthly rate from an annual percentage rate.",
     ">>> apr_to_monthly(12.0)", "1.0"],
    "L-APR / 12", {"inputs": {"L-APR": 12}, "expect": "1"}))

A(compute("DAYS-OF-STOCK", "days_of_stock", "inventory",
    [("L-ONHAND", U), ("L-DAILY", U)], U,
    ["Return how many whole days current stock will last.",
     ">>> days_of_stock(100, 20)", "5"],
    "L-ONHAND / L-DAILY", {"inputs": {"L-ONHAND": 100, "L-DAILY": 20}, "expect": "5"}))

A(custom("NEEDS-REORDER", "needs_reorder", "inventory",
    [("L-ONHAND", I), ("L-MIN", I)], "PIC 9",
    ["Return 1 if on-hand stock is below the reorder point, else 0.",
     ">>> needs_reorder(3, 5)", "1"],
    """\
           IF L-ONHAND < L-MIN
               MOVE 1 TO RESULT
           ELSE
               MOVE 0 TO RESULT
           END-IF""",
    {"inputs": {"L-ONHAND": 3, "L-MIN": 5}, "expect": "1"}))

A(compute("PENTAGON-PERIMETER", "pentagon_perimeter", "geometry", [("L-SIDE", F)], F,
    ["Return the perimeter of a regular pentagon.",
     ">>> pentagon_perimeter(2.0)", "10.0"],
    "5 * L-SIDE", {"inputs": {"L-SIDE": 2}, "expect": "10"}))

A(compute("HEXAGON-PERIMETER", "hexagon_perimeter", "geometry", [("L-SIDE", F)], F,
    ["Return the perimeter of a regular hexagon.",
     ">>> hexagon_perimeter(2.0)", "12.0"],
    "6 * L-SIDE", {"inputs": {"L-SIDE": 2}, "expect": "12"}))

A(compute("NTH-ODD", "nth_odd", "math", [("L-N", U)], U,
    ["Return the n-th odd number.", ">>> nth_odd(5)", "9"],
    "2 * L-N - 1", {"inputs": {"L-N": 5}, "expect": "9"}))

A(compute("NTH-EVEN", "nth_even", "math", [("L-N", U)], U,
    ["Return the n-th even number.", ">>> nth_even(5)", "10"],
    "2 * L-N", {"inputs": {"L-N": 5}, "expect": "10"}))

A(compute("NTH-MULTIPLE", "nth_multiple", "math", [("L-K", U), ("L-N", U)], U,
    ["Return the n-th positive multiple of k.", ">>> nth_multiple(3, 4)", "12"],
    "L-K * L-N", {"inputs": {"L-K": 3, "L-N": 4}, "expect": "12"}))

A(compute("PERCENT-REMAINING", "percent_remaining", "math", [("L-PCT", F)], F,
    ["Return the complementary percentage (100 - pct).",
     ">>> percent_remaining(30.0)", "70.0"],
    "100 - L-PCT", {"inputs": {"L-PCT": 30}, "expect": "70"}))

A(compute("RATIO", "ratio", "math", [("L-A", F), ("L-B", F)], F,
    ["Return the ratio a / b.", ">>> ratio(3.0, 4.0)", "0.75"],
    "L-A / L-B", {"inputs": {"L-A": 3, "L-B": 4}, "expect": "0.75"}))

A(compute("TONNES-TO-KG", "tonnes_to_kg", "units", [("L-TONNES", F)], F,
    ["Convert metric tonnes to kilograms.", ">>> tonnes_to_kg(2.0)", "2000.0"],
    "L-TONNES * 1000", {"inputs": {"L-TONNES": 2}, "expect": "2000"}))

A(compute("KG-TO-TONNES", "kg_to_tonnes", "units", [("L-KG", F)], F,
    ["Convert kilograms to metric tonnes.", ">>> kg_to_tonnes(2000.0)", "2.0"],
    "L-KG / 1000", {"inputs": {"L-KG": 2000}, "expect": "2"}))

A(compute("GALLONS-TO-LITERS", "gallons_to_liters", "units", [("L-GAL", F)], F,
    ["Convert US gallons to litres.", ">>> gallons_to_liters(1.0)", "3.78541"],
    "L-GAL * 3.78541", {"inputs": {"L-GAL": 1}, "expect": "3.78541"}))

A(compute("LITERS-TO-GALLONS", "liters_to_gallons", "units", [("L-LITERS", F)], F,
    ["Convert litres to US gallons.", ">>> liters_to_gallons(3.78541)", "1.0"],
    "L-LITERS / 3.78541", {"inputs": {"L-LITERS": 3.78541}, "expect": "1"}))

A(compute("TOTAL-MINUTES", "total_minutes", "units",
    [("L-HOURS", U), ("L-MINS", U)], U,
    ["Return the total minutes from hours and minutes.",
     ">>> total_minutes(2, 30)", "150"],
    "L-HOURS * 60 + L-MINS",
    {"inputs": {"L-HOURS": 2, "L-MINS": 30}, "expect": "150"}))

A(compute("SQM-TO-HECTARES", "sqm_to_hectares", "units", [("L-SQM", F)], F,
    ["Convert square metres to hectares.", ">>> sqm_to_hectares(20000.0)", "2.0"],
    "L-SQM / 10000", {"inputs": {"L-SQM": 20000}, "expect": "2"}))
