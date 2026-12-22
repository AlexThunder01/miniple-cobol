# Final test V3 draft: hard tasks

For each task, check that the description is clear, that the expected results follow from it, and that it does not repeat a task you know.

## FT3-EVEN-SPLIT

dynamic programming, trained kind of logic

The first COUNT entries (1..12) are weights in 1..99. Put every weight into one of two boxes so that the total weights of the boxes are as close as possible. A box may stay empty. Return the smallest possible difference between the two totals.

| Inputs | Expected |
|---|---|
| `DATA=[7], COUNT=1` | `7` |
| `DATA=[5, 5], COUNT=2` | `0` |
| `DATA=[8, 7, 6, 5, 4], COUNT=5` | `0` |
| `DATA=[90, 10, 11, 12], COUNT=4` | `57` |
| `DATA=[1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1], COUNT=11` | `1` |
| `DATA=[16, 13, 10, 75, 40, 57, 82, 23, 82], COUNT=7` | `3` |
| `DATA=[33, 95, 58, 92, 7], COUNT=3` | `4` |
| `DATA=[57, 19, 88, 23], COUNT=3` | `12` |
| `DATA=[40, 82, 97, 46, 39, 4, 72, 30], COUNT=8` | `2` |
| `DATA=[68, 71, 16, 86, 69, 66, 46, 36], COUNT=6` | `30` |
| `DATA=[92, 86, 55, 88, 93, 90, 90], COUNT=5` | `44` |
| `DATA=[37, 8, 81, 58, 29, 50, 62, 94, 30], COUNT=7` | `5` |

```cobol
       01 WS-I PIC 99.
       01 WS-S PIC 9(4).
       01 WS-P PIC 9(4).
       01 WS-TOTAL PIC 9(4).
       01 WS-GAP PIC 9(4).
       01 WS-R-TABLE.
           05 WS-R PIC 9 OCCURS 1189 TIMES.

       PROCEDURE DIVISION USING LINKED-ITEMS.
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
           GOBACK.

       END PROGRAM FT3-EVEN-SPLIT.
```

Closest known tasks:

- STAT-WMEAN003 (training v3.3): Use the first L-COUNT entries (0..10). Return 100 times the weighted mean of L-VALUES with weights L-WEIGHTS, truncated toward zero. Return zero for total weight zero.
- ABS-DIFF (corpus): Return the absolute difference of two integers.
- FNL-PAIRED-KEYS (final test v2): In the first COUNT characters, pair an 'A' only with a later 'B'. Each position may be used once; all other characters are ignored. Return the largest possible number of pairs. COUNT is 0..24.

## FT3-WORD-EDITS

dynamic programming, trained kind of logic

FIRST and SECOND each hold one word of 1 to 8 letters, followed by spaces. Turn the first word into the second one. Inserting a letter costs 2, deleting a letter costs 2, and replacing a letter with another one costs 3. Return the lowest total cost.

| Inputs | Expected |
|---|---|
| `FIRST="same", SECOND="same"` | `0` |
| `FIRST="a", SECOND="b"` | `3` |
| `FIRST="cart", SECOND="car"` | `2` |
| `FIRST="abcdefgh", SECOND="z"` | `17` |
| `FIRST="abcd", SECOND="bcde"` | `4` |
| `FIRST="adcbebac", SECOND="ecacac"` | `12` |
| `FIRST="bcccecee", SECOND="cebd"` | `14` |
| `FIRST="eddaa", SECOND="dcbbac"` | `12` |
| `FIRST="bacec", SECOND="bbebdab"` | `14` |
| `FIRST="beadecd", SECOND="ebc"` | `11` |
| `FIRST="ebdecbb", SECOND="aaecbc"` | `11` |
| `FIRST="bdcdb", SECOND="edbeb"` | `9` |

```cobol
       01 WS-I PIC 99.
       01 WS-J PIC 99.
       01 WS-N PIC 99.
       01 WS-M PIC 99.
       01 WS-UP PIC 99.
       01 WS-DIAG PIC 99.
       01 WS-V-TABLE.
           05 WS-V PIC 99 OCCURS 9 TIMES.

       PROCEDURE DIVISION USING LINKED-ITEMS.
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
           GOBACK.

       END PROGRAM FT3-WORD-EDITS.
```

Closest known tasks:

- ACRONYM (corpus): Extract first letter of each word.
- WORD-CAP-4 (corpus): Capitalize first letter of each word (var=4).
- WORD-CAP-3 (corpus): Capitalize first letter of each word (var=3).

## FT3-DAY-READINGS

dynamic programming, trained kind of logic

The first COUNT characters of TEXT (1..12) are digits. They are a list of days of the month written without separators. Every day is a number from 1 through 31 without a leading zero. Return in how many ways the digits can be split into such days. Return zero if it is impossible.

| Inputs | Expected |
|---|---|
| `TEXT="0", COUNT=1` | `0` |
| `TEXT="31", COUNT=2` | `2` |
| `TEXT="32", COUNT=2` | `1` |
| `TEXT="1001", COUNT=4` | `0` |
| `TEXT="111111111111", COUNT=12` | `233` |
| `TEXT="2730", COUNT=4` | `2` |
| `TEXT="225310411125", COUNT=10` | `9` |
| `TEXT="212111113", COUNT=7` | `21` |
| `TEXT="53252322", COUNT=8` | `8` |
| `TEXT="1221120330", COUNT=7` | `8` |
| `TEXT="113303051211", COUNT=9` | `3` |
| `TEXT="423232112312", COUNT=12` | `84` |

```cobol
       01 WS-I PIC 99.
       01 WS-PAIR PIC 99.
       01 WS-D PIC 9.
       01 WS-A PIC 9(4).
       01 WS-B PIC 9(4).
       01 WS-C PIC 9(4).

       PROCEDURE DIVISION USING LINKED-ITEMS.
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
           GOBACK.

       END PROGRAM FT3-DAY-READINGS.
```

Closest known tasks:

- FT3-LONG-ADD (this test): FIRST and SECOND each hold a whole number of 1 to 24 digits, written from the first position without leading zeros and followed by spaces. Return the exact sum as text, starting at the first position and without leading zeros.
- COUNT-DIGITS-STR-1 (corpus): Count how many characters are digits.
- DAYS-IN-MONTH (corpus): Return the number of days in a given month of a given year.

## FT3-REST-DAY-TRADES

dynamic programming, trained kind of logic

The first COUNT entries (1..12) are the prices of one item on consecutive days. You can own at most one item. You buy it on one day and sell it on a later day. After a sale on day D, the next purchase is allowed on day D + REST + 1 at the earliest. Return the largest total profit, or zero if no trade makes a profit. REST is zero or more.

| Inputs | Expected |
|---|---|
| `DATA=[5], COUNT=1, REST=1` | `0` |
| `DATA=[9, 4, 2], COUNT=3, REST=0` | `0` |
| `DATA=[1, 5, 2, 8], COUNT=4, REST=0` | `10` |
| `DATA=[1, 5, 2, 8], COUNT=4, REST=1` | `7` |
| `DATA=[1, 5, 2, 8, 1, 9], COUNT=6, REST=2` | `12` |
| `DATA=[3, 38, 53, 23, 8, 4, 54, 60], COUNT=8, REST=3` | `91` |
| `DATA=[57, 26, 28, 20, 48, 34, 47, 33, 53, 17, 48, 52], COUNT=11, REST=3` | `59` |
| `DATA=[11, 26, 14, 46, 12, 49, 43, 16, 2, 9, 43, 17], COUNT=12, REST=2` | `93` |
| `DATA=[14, 25, 3, 35, 3, 43, 33, 29], COUNT=7, REST=1` | `51` |
| `DATA=[36, 56, 3, 38, 19, 37, 54, 39, 48, 44], COUNT=9, REST=2` | `55` |
| `DATA=[40, 51, 51, 3, 16, 49, 35, 54, 27, 22], COUNT=10, REST=1` | `62` |
| `DATA=[57, 17, 19, 8, 17, 47, 15, 47, 43, 23], COUNT=9, REST=3` | `39` |

```cobol
       01 WS-I PIC 99.
       01 WS-J PIC 99.
       01 WS-K PIC S9(3).
       01 WS-B-TABLE.
           05 WS-B PIC S9(8) OCCURS 12 TIMES.
       01 WS-GAIN PIC S9(8).

       PROCEDURE DIVISION USING LINKED-ITEMS.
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
           GOBACK.

       END PROGRAM FT3-REST-DAY-TRADES.
```

Closest known tasks:

- HA-PROFIT-01 (training v2): DP-like: max profit from single buy-sell transaction.
- FT3-WARMER-WAIT (this test): The first COUNT entries (0..12) are the temperatures of consecutive days. For each day, find the next later day that is strictly warmer. Store in RESULT at the position of the day by how many degrees that later day is warmer. Store zero if no later day is warmer. Leave the unused entries of RESULT at zero.
- PROFIT (corpus): Return profit = revenue - cost.

## FT3-LARGEST-PATCH

grid traversal, trained kind of logic

CELLS holds a grid with 3 rows and 4 columns, row by row. Its values are in 1..9. A patch is a group of cells with the same value in which every cell can be reached from every other one by steps between cells that share a side. Find the patch with the most cells and, on a tie, the one with the larger value. Return 100 times its number of cells plus its value.

| Inputs | Expected |
|---|---|
| `CELLS=[7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7]` | `1207` |
| `CELLS=[1, 2, 3, 4, 5, 6, 7, 8, 9, 1, 2, 3]` | `109` |
| `CELLS=[1, 1, 1, 1, 2, 2, 2, 1, 1, 1, 1, 1]` | `901` |
| `CELLS=[3, 5, 5, 3, 3, 5, 1, 3, 3, 1, 1, 3]` | `305` |
| `CELLS=[3, 1, 2, 3, 1, 2, 1, 2, 4, 2, 3, 2]` | `202` |
| `CELLS=[2, 3, 3, 1, 2, 1, 2, 1, 1, 2, 3, 2]` | `203` |
| `CELLS=[2, 2, 1, 3, 1, 4, 2, 2, 1, 3, 4, 4]` | `204` |
| `CELLS=[2, 3, 2, 2, 4, 1, 3, 2, 2, 1, 2, 3]` | `302` |
| `CELLS=[1, 1, 1, 1, 1, 2, 2, 2, 4, 1, 2, 1]` | `501` |
| `CELLS=[2, 2, 4, 1, 3, 3, 1, 3, 3, 1, 1, 3]` | `303` |
| `CELLS=[2, 3, 1, 4, 1, 1, 1, 2, 2, 1, 1, 3]` | `601` |
| `CELLS=[1, 4, 1, 1, 1, 4, 2, 3, 3, 1, 3, 3]` | `303` |

```cobol
       01 WS-I PIC 99.
       01 WS-P PIC 99.
       01 WS-Q PIC 99.
       01 WS-K PIC 99.
       01 WS-G-TABLE.
           05 WS-G PIC 99 OCCURS 12 TIMES.
       01 WS-N-TABLE.
           05 WS-N PIC 99 OCCURS 12 TIMES.
       01 WS-SCORE PIC 9(5).

       PROCEDURE DIVISION USING LINKED-ITEMS.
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
           GOBACK.

       END PROGRAM FT3-LARGEST-PATCH.
```

Closest known tasks:

- FT3-PEAK-CELLS (this test): CELLS holds a grid with 3 rows and 4 columns, row by row. A cell is a peak if it is strictly greater than every cell that shares a side with it. Return the sum of the values of all peaks, or zero if there are none.
- V3-2054 (training v3.3): The first HEIGHT times WIDTH cells form a row-major rectangular grid. Dimensions are positive with product at most 12. Qualify cells in cells with even row-plus-column parity whose value is at or above EDGE. The qualifying value is the cell's signed value. Return the number of qualifying values.
- V3-2053 (training v3.3): The first HEIGHT times WIDTH cells form a row-major rectangular grid. Dimensions are positive with product at most 12. Qualify cells in cells with even row-plus-column parity whose value is above EDGE. The qualifying value is the cell's signed value. Return the number of qualifying values.

## FT3-MAGNITUDE-ORDER

sorting and selection, trained kind of logic

Sort the first COUNT values (0..12) by absolute value, smallest first. If two values have the same absolute value, the negative one comes first. Return the sorted values and leave the unused entries of RESULT at zero.

| Inputs | Expected |
|---|---|
| `DATA=[5, 1], COUNT=0` | `[]` |
| `DATA=[5, -5], COUNT=2` | `[-5, 5]` |
| `DATA=[-3, 3, -3, 2], COUNT=4` | `[2, -3, -3, 3]` |
| `DATA=[1, 2, 3], COUNT=3` | `[1, 2, 3]` |
| `DATA=[-12, -12, -15, -5, 14, -1, -3, -6, 14, -10, 7, 6], COUNT=11` | `[-1, -3, -5, -6, 7, -10, -12, -12, 14, 14, -15]` |
| `DATA=[5, 9, -5, -8, 14, -8, -8], COUNT=6` | `[-5, 5, -8, -8, 9, 14]` |
| `DATA=[13, -10, 6, 13, 12, 14, 8], COUNT=5` | `[6, -10, 12, 13, 13]` |
| `DATA=[0, 2, -12, -11, -1, -3], COUNT=6` | `[0, -1, 2, -3, -11, -12]` |
| `DATA=[1, -6, 1, -13, -15, 2, 3, 0, -4, -1], COUNT=9` | `[0, 1, 1, 2, 3, -4, -6, -13, -15]` |
| `DATA=[-2, 1, 15, -13, 7, -12, -5, 14, -14], COUNT=7` | `[1, -2, -5, 7, -12, -13, 15]` |
| `DATA=[-2, -4, 8, -14], COUNT=4` | `[-2, -4, 8, -14]` |
| `DATA=[6, -15, 1, 2, -4, 9, -8, 5, -7, 14, 11], COUNT=10` | `[1, 2, -4, 5, 6, -7, -8, 9, 14, -15]` |

```cobol
       01 WS-I PIC 99.
       01 WS-J PIC 99.
       01 WS-K PIC 99.
       01 WS-SWAP PIC S9(9).
       01 WS-A PIC S9(9).
       01 WS-B PIC S9(9).

       PROCEDURE DIVISION USING LINKED-ITEMS.
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 12
               MOVE 0 TO RESULT(WS-I)
           END-PERFORM
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               MOVE L-DATA(WS-I) TO RESULT(WS-I)
           END-PERFORM
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I >= L-COUNT
               COMPUTE WS-K = WS-I + 1
               PERFORM VARYING WS-J FROM WS-K BY 1 UNTIL WS-J > L-COUNT
                   COMPUTE WS-A = FUNCTION ABS(RESULT(WS-I))
                   COMPUTE WS-B = FUNCTION ABS(RESULT(WS-J))
                   IF WS-B < WS-A
                       OR (WS-B = WS-A AND RESULT(WS-J) < RESULT(WS-I))
                       MOVE RESULT(WS-I) TO WS-SWAP
                       MOVE RESULT(WS-J) TO RESULT(WS-I)
                       MOVE WS-SWAP TO RESULT(WS-J)
                   END-IF
               END-PERFORM
           END-PERFORM
           GOBACK.

       END PROGRAM FT3-MAGNITUDE-ORDER.
```

Closest known tasks:

- ABS-SUM (corpus): Return the sum of absolute values of the first count entries.
- FT3-NEXT-ORDER (this test): List all different orders of the first COUNT values (1..8) from smallest to largest. Compare two orders by the first position where they differ. Return the order that comes directly after the given one. After the last order comes the first. Values can repeat. Leave the unused entries of RESULT at zero.
- SUM-ABS (corpus): Return the sum of absolute values of the first count values.

## FT3-RATE-LIMITER

stack or queue, trained kind of logic

Requests arrive at the first COUNT times (0..12), in seconds and in nondecreasing order. Accept a request at time T only if fewer than QUOTA earlier requests were accepted at times greater than T minus SPAN. Rejected requests never count. QUOTA and SPAN are positive. Return the number of accepted requests.

| Inputs | Expected |
|---|---|
| `DATA=[3], COUNT=0, SPAN=5, QUOTA=1` | `0` |
| `DATA=[3, 7, 8], COUNT=3, SPAN=5, QUOTA=1` | `2` |
| `DATA=[1, 1, 1], COUNT=3, SPAN=9, QUOTA=2` | `2` |
| `DATA=[0, 4, 5, 9, 10], COUNT=5, SPAN=5, QUOTA=1` | `3` |
| `DATA=[5, 5, 5, 5, 9, 11, 13, 13, 14], COUNT=9, SPAN=13, QUOTA=3` | `3` |
| `DATA=[3, 5, 9, 13, 16, 17, 20, 25, 28, 31, 34], COUNT=11, SPAN=11, QUOTA=4` | `11` |
| `DATA=[2, 3, 5, 10, 14, 18, 22], COUNT=7, SPAN=6, QUOTA=2` | `6` |
| `DATA=[0, 0, 3, 7, 13, 17, 19, 23, 25, 26, 31], COUNT=11, SPAN=6, QUOTA=4` | `11` |
| `DATA=[2, 3, 9, 13, 17, 17, 23, 28, 34, 38], COUNT=10, SPAN=8, QUOTA=3` | `10` |
| `DATA=[1, 7, 11, 15, 16, 21, 25, 27, 32, 32, 38, 44], COUNT=12, SPAN=10, QUOTA=3` | `10` |
| `DATA=[3, 3, 5, 5, 6, 8, 11, 13, 15, 20, 23, 29], COUNT=12, SPAN=15, QUOTA=4` | `7` |
| `DATA=[1, 5, 7, 10, 10, 12, 17, 21, 25], COUNT=9, SPAN=10, QUOTA=4` | `8` |

```cobol
       01 WS-I PIC 99.
       01 WS-HEAD PIC 99.
       01 WS-T-TABLE.
           05 WS-T PIC S9(6) OCCURS 12 TIMES.

       PROCEDURE DIVISION USING LINKED-ITEMS.
           MOVE 0 TO RESULT
           MOVE 1 TO WS-HEAD
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               PERFORM VARYING WS-HEAD FROM WS-HEAD BY 1
                   UNTIL WS-HEAD > RESULT
                   IF WS-T(WS-HEAD) > L-DATA(WS-I) - L-SPAN
                       EXIT PERFORM
                   END-IF
               END-PERFORM
               IF RESULT - WS-HEAD + 1 < L-QUOTA
                   ADD 1 TO RESULT
                   MOVE L-DATA(WS-I) TO WS-T(RESULT)
               END-IF
           END-PERFORM
           GOBACK.

       END PROGRAM FT3-RATE-LIMITER.
```

Closest known tasks:

- FNL-QUEUE-DEADLINE (final test v2): One server starts idle at time zero. Read the first COUNT requests in the given order, with nondecreasing nonnegative arrivals. Service takes DUR units for every accepted request. At arrival, reject a request if its earliest possible service start is more than WAIT units later. Rejecting a request occupies no time. Return the number rejected. DUR is positive and COUNT is 0..12.
- V3-1658 (training v3.3): Four bins start with START units each (0 <= START <= CAP). Apply the first SIZE requests (0..12) from the parallel FROM, TO and UNITS tables. Bin IDs are 1..4 and quantities are in 0..99. Each move goes from TO to FROM. A self-move transfers zero. For each request, transfer the largest feasible even amount, or zero when fewer than two can be moved. Count requests that transfer a positive amount strictly smaller than requested.
- V3-1657 (training v3.3): Four bins start with START units each (0 <= START <= CAP). Apply the first SIZE requests (0..12) from the parallel FROM, TO and UNITS tables. Bin IDs are 1..4 and quantities are in 0..99. Each move goes from FROM to TO. A self-move transfers zero. For each request, transfer the largest feasible even amount, or zero when fewer than two can be moved. Count requests that transfer a positive amount strictly smaller than requested.

## FT3-SHORTEST-JOB

greedy allocation, trained kind of logic

Job I arrives at time ARRIVALS(I) and needs LENGTHS(I) minutes, for the first COUNT jobs (0..12). Jobs can be listed in any order of arrival. One machine starts at time zero and finishes each job it starts. When it is free, it takes the job with the smallest length among those that have arrived, and the one with the lower position on a tie. If none is waiting, it idles until the next arrival. Return the sum over all jobs of the start time minus the arrival time.

| Inputs | Expected |
|---|---|
| `ARRIVALS=[4], LENGTHS=[3], COUNT=0` | `0` |
| `ARRIVALS=[4], LENGTHS=[3], COUNT=1` | `0` |
| `ARRIVALS=[0, 1, 2], LENGTHS=[9, 5, 2], COUNT=3` | `17` |
| `ARRIVALS=[9, 0], LENGTHS=[4, 12], COUNT=2` | `3` |
| `ARRIVALS=[3, 3, 20], LENGTHS=[5, 5, 1], COUNT=3` | `5` |
| `ARRIVALS=[20, 18, 27, 22, 18], LENGTHS=[3, 15, 14, 1, 9], COUNT=5` | `44` |
| `ARRIVALS=[7, 26, 3, 11, 4, 30, 2, 17, 29, 30], LENGTHS=[4, 12, 13, 9, 14, 11, 12, 1, 14, 1], COUNT=10` | `199` |
| `ARRIVALS=[14, 20, 18, 7, 14, 17, 3, 14], LENGTHS=[11, 7, 9, 1, 12, 3, 6, 14], COUNT=8` | `107` |
| `ARRIVALS=[14, 16, 26, 23, 14, 16, 5, 23, 22], LENGTHS=[11, 12, 5, 3, 7, 10, 11, 7, 13], COUNT=9` | `158` |
| `ARRIVALS=[13, 14, 3], LENGTHS=[6, 12, 3], COUNT=3` | `5` |
| `ARRIVALS=[20, 23, 0, 1, 10, 15], LENGTHS=[15, 7, 8, 8, 14, 7], COUNT=6` | `52` |
| `ARRIVALS=[4, 0, 17, 3], LENGTHS=[15, 14, 1, 10], COUNT=4` | `39` |

```cobol
       01 WS-I PIC 99.
       01 WS-J PIC 99.
       01 WS-B PIC 99.
       01 WS-CLOCK PIC 9(7).
       01 WS-NXT PIC 9(7).
       01 WS-DONE-TABLE.
           05 WS-DONE PIC 9 OCCURS 12 TIMES.

       PROCEDURE DIVISION USING LINKED-ITEMS.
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
           GOBACK.

       END PROGRAM FT3-SHORTEST-JOB.
```

Closest known tasks:

- FT3-TIME-SLICES (this test): The first COUNT entries (1..12) are the seconds of work that jobs 1, 2 and so on need. All jobs wait in a queue in this order at time zero. The computer takes the job at the front and works on it for SLICE seconds, or less if the job finishes earlier. An unfinished job then goes to the back of the queue. Return the time at which job WHO finishes. All inputs are positive and WHO is in 1..COUNT.
- FNL-QUEUE-DEADLINE (final test v2): One server starts idle at time zero. Read the first COUNT requests in the given order, with nondecreasing nonnegative arrivals. Service takes DUR units for every accepted request. At arrival, reject a request if its earliest possible service start is more than WAIT units later. Rejecting a request occupies no time. Return the number rejected. DUR is positive and COUNT is 0..12.
- FT3-PROJECT-END (this test): A project has COUNT tasks (1..12), numbered from 1. Task I takes DAYS(I) days. It can start only when tasks NEEDS-A(I) and NEEDS-B(I) are both finished, and a zero there means no such task. A needed task can have a higher number, but tasks never wait for each other in a circle. Any number of tasks can run at the same time. Return the smallest number of days that finishes the project.

## FT3-TIME-SLICES

stack or queue, trained kind of logic

The first COUNT entries (1..12) are the seconds of work that jobs 1, 2 and so on need. All jobs wait in a queue in this order at time zero. The computer takes the job at the front and works on it for SLICE seconds, or less if the job finishes earlier. An unfinished job then goes to the back of the queue. Return the time at which job WHO finishes. All inputs are positive and WHO is in 1..COUNT.

| Inputs | Expected |
|---|---|
| `DATA=[7], COUNT=1, SLICE=3, WHO=1` | `7` |
| `DATA=[4, 4], COUNT=2, SLICE=4, WHO=1` | `4` |
| `DATA=[5, 2, 9], COUNT=3, SLICE=3, WHO=1` | `10` |
| `DATA=[5, 2, 9], COUNT=3, SLICE=3, WHO=3` | `16` |
| `DATA=[22, 30, 16, 27, 10, 14], COUNT=5, SLICE=3, WHO=1` | `90` |
| `DATA=[18, 16, 7, 28, 13], COUNT=5, SLICE=6, WHO=2` | `65` |
| `DATA=[11, 17, 1, 28, 22, 8], COUNT=5, SLICE=5, WHO=2` | `59` |
| `DATA=[24, 11, 24, 12, 22, 13, 28, 14, 29, 26], COUNT=9, SLICE=4, WHO=3` | `158` |
| `DATA=[14, 9, 12, 27, 30, 23, 15, 26, 4, 14], COUNT=10, SLICE=8, WHO=3` | `87` |
| `DATA=[1, 1, 4, 28, 26, 8, 7, 23, 2, 9, 21], COUNT=9, SLICE=3, WHO=1` | `1` |
| `DATA=[27, 5, 15, 2, 20, 26, 22, 16], COUNT=8, SLICE=6, WHO=2` | `11` |
| `DATA=[1, 5, 26, 5, 17, 18, 17, 3, 10, 30, 20], COUNT=11, SLICE=4, WHO=2` | `41` |

```cobol
       01 WS-I PIC 99.
       01 WS-CLOCK PIC 9(8).
       01 WS-LEFT-NOW-TABLE.
           05 WS-LEFT-NOW PIC 9(6) OCCURS 12 TIMES.

       PROCEDURE DIVISION USING LINKED-ITEMS.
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
           GOBACK.

       END PROGRAM FT3-TIME-SLICES.
```

Closest known tasks:

- FT3-SHORTEST-JOB (this test): Job I arrives at time ARRIVALS(I) and needs LENGTHS(I) minutes, for the first COUNT jobs (0..12). Jobs can be listed in any order of arrival. One machine starts at time zero and finishes each job it starts. When it is free, it takes the job with the smallest length among those that have arrived, and the one with the lower position on a tie. If none is waiting, it idles until the next arrival. Return the sum over all jobs of the start time minus the arrival time.
- POWER-PHYS (corpus): Return power = work / time.
- HMS-TO-SEC (corpus): Convert hours, minutes, seconds to total seconds.

## FT3-WARMER-WAIT

stack or queue, trained kind of logic

The first COUNT entries (0..12) are the temperatures of consecutive days. For each day, find the next later day that is strictly warmer. Store in RESULT at the position of the day by how many degrees that later day is warmer. Store zero if no later day is warmer. Leave the unused entries of RESULT at zero.

| Inputs | Expected |
|---|---|
| `DATA=[5, 9], COUNT=0` | `[]` |
| `DATA=[5, 9], COUNT=2` | `[4, 0]` |
| `DATA=[9, 5, 5, 7], COUNT=4` | `[0, 2, 2, 0]` |
| `DATA=[3, 1, 2, 4], COUNT=4` | `[1, 1, 2, 0]` |
| `DATA=[13, 18, 34, 28, 31, -5, 31, 9, 7, 32, 28, 24], COUNT=12` | `[5, 16, 0, 3, 1, 36, 1, 23, 25, 0, 0, 0]` |
| `DATA=[-2, 32, 34, -4, 0, -4, 3, 11, 33, 35], COUNT=10` | `[34, 2, 1, 4, 3, 7, 8, 22, 2, 0]` |
| `DATA=[-9, 14, 17, -8, 29, 15, -10], COUNT=7` | `[23, 3, 12, 37, 0, 0, 0]` |
| `DATA=[4, 28, 9, -7, 8, 24, 30, -4, 22, 14, 22], COUNT=11` | `[24, 2, 15, 15, 16, 6, 0, 26, 0, 8, 0]` |
| `DATA=[-7, 25, -3, -8, -2, 14], COUNT=4` | `[32, 0, 0, 0]` |
| `DATA=[35, 18, 26, -8, 33, 26, -5, 34, -10, 15, 5], COUNT=9` | `[0, 8, 7, 41, 1, 8, 39, 0, 0]` |
| `DATA=[13, -5, 11, 25, 1, -7, 34], COUNT=5` | `[12, 16, 14, 0, 0]` |
| `DATA=[8, 18, 4, 30, -2, 8, 12, -8], COUNT=7` | `[10, 12, 26, 0, 10, 4, 0]` |

```cobol
       01 WS-I PIC 99.
       01 WS-K PIC 99.
       01 WS-TOP PIC 99.
       01 WS-ST-TABLE.
           05 WS-ST PIC 99 OCCURS 12 TIMES.

       PROCEDURE DIVISION USING LINKED-ITEMS.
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
           GOBACK.

       END PROGRAM FT3-WARMER-WAIT.
```

Closest known tasks:

- REC2-DEDUP-016 (training v3.3): Read the first L-COUNT records (0..20). Store distinct keys in L-OUT-KEYS in first appearance order. Return the maximum value for each key in that order. Zero-fill remaining RESULT entries.
- COUNT-EXCEEDING (corpus): Return how many of the first count values are strictly above 10.
- FT3-REST-DAY-TRADES (this test): The first COUNT entries (1..12) are the prices of one item on consecutive days. You can own at most one item. You buy it on one day and sell it on a later day. After a sale on day D, the next purchase is allowed on day D + REST + 1 at the earliest. Return the largest total profit, or zero if no trade makes a profit. REST is zero or more.

## FT3-WIDEST-BANNER

nested loops, trained kind of logic

The first COUNT entries (0..12) are the heights of boards that stand side by side, each one metre wide. A rectangular banner is hung on two or more neighbouring boards. It cannot be higher than the lowest board behind it. Return the largest possible area of the banner, or zero if there are fewer than two boards.

| Inputs | Expected |
|---|---|
| `DATA=[9, 9], COUNT=1` | `0` |
| `DATA=[9, 4], COUNT=2` | `8` |
| `DATA=[30, 1, 1, 30], COUNT=4` | `4` |
| `DATA=[2, 1, 5, 6, 2, 3], COUNT=6` | `10` |
| `DATA=[3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3], COUNT=12` | `36` |
| `DATA=[28, 22, 23, 15, 27], COUNT=5` | `75` |
| `DATA=[2, 18, 8, 20, 29, 9], COUNT=5` | `40` |
| `DATA=[10, 3, 2, 7], COUNT=4` | `8` |
| `DATA=[13, 24, 29, 28, 28, 20, 20, 2, 25], COUNT=7` | `120` |
| `DATA=[23, 5, 25, 1, 7, 16, 27, 12, 25], COUNT=7` | `32` |
| `DATA=[30, 29, 26, 1, 27, 19, 28, 2, 5, 21, 13], COUNT=10` | `78` |
| `DATA=[17, 4, 27, 17], COUNT=4` | `34` |

```cobol
       01 WS-I PIC 99.
       01 WS-J PIC 99.
       01 WS-LOW PIC 9(7).
       01 WS-AREA PIC 9(7).

       PROCEDURE DIVISION USING LINKED-ITEMS.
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
           GOBACK.

       END PROGRAM FT3-WIDEST-BANNER.
```

Closest known tasks:

- FNL-SUPPORT-SPANS (final test v2): Among the first COUNT heights, count pairs of positions i<j whose heights are equal and strictly positive. Every position strictly between them must have a smaller height. Adjacent positions of equal positive height qualify. COUNT is 0..12.
- V3-1358 (training v3.3): Select a subsequence of the first SIZE values, keeping the original order but allowing skips. SIZE is 0..12, GAP is 0..99 and all values and weights are in -99..99. For consecutive selected entries, each next value must be strictly more than GAP higher. The score is the number of selected entries. For each position return the highest score of a nonempty subsequence ending there. Pad the table with zero.
- SQUARE-AREA (corpus): Return the area of a square.

## FT3-SHORT-LINES

greedy allocation, trained kind of logic

A shop has LANES checkout lanes (1..5), all empty. The first COUNT entries (0..12) are the minutes that arriving customers need, in order. Each customer joins the lane with the smallest total of minutes so far, and the lowest-numbered one on a tie. Nobody leaves until all customers have joined. Return 1000 times the largest lane total plus the smallest lane total.

| Inputs | Expected |
|---|---|
| `DATA=[5], COUNT=0, LANES=3` | `0` |
| `DATA=[5, 6], COUNT=2, LANES=1` | `11011` |
| `DATA=[5, 6], COUNT=2, LANES=3` | `6000` |
| `DATA=[4, 4, 9, 1], COUNT=4, LANES=2` | `13005` |
| `DATA=[13, 22, 19, 25, 19, 15, 11, 22, 2, 14, 13, 4], COUNT=10, LANES=2` | `84078` |
| `DATA=[11, 9, 12, 22, 6, 18, 19], COUNT=6, LANES=3` | `31017` |
| `DATA=[19, 8, 1, 17, 15, 1, 14, 1, 8, 23, 3, 16], COUNT=12, LANES=4` | `40023` |
| `DATA=[20, 23, 7, 8, 22, 11, 16], COUNT=6, LANES=4` | `29019` |
| `DATA=[20, 23, 15, 13, 11, 19, 9, 17, 21, 14], COUNT=8, LANES=4` | `40024` |
| `DATA=[16, 25, 25, 13, 10, 8, 24, 2, 8], COUNT=9, LANES=4` | `47025` |
| `DATA=[7, 17, 24, 6, 14, 16, 1, 20, 21, 25], COUNT=8, LANES=4` | `38020` |
| `DATA=[19, 7, 10, 21, 12, 20, 1, 10, 25], COUNT=7, LANES=3` | `39023` |

```cobol
       01 WS-I PIC 99.
       01 WS-J PIC 99.
       01 WS-B PIC 99.
       01 WS-T-TABLE.
           05 WS-T PIC 9(6) OCCURS 5 TIMES.
       01 WS-HI PIC 9(6).
       01 WS-LO PIC 9(6).

       PROCEDURE DIVISION USING LINKED-ITEMS.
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
           GOBACK.

       END PROGRAM FT3-SHORT-LINES.
```

Closest known tasks:

- TOTAL-MINUTES (corpus): Return the total minutes from hours and minutes.
- DEC-QTY-013 (training v2): Total: 9 × 11.11.
- DEC-QTY-004 (training v2): Total: 8 × 12.5.

## FT3-BIGGEST-LABEL

sorting and selection, trained kind of logic

Write the first COUNT numbers (1..8), each in 1..999, directly after each other without leading zeros or separators. Choose their order so that the resulting number is as large as possible. Return its digits as text. For example, 3 and 30 give 330.

| Inputs | Expected |
|---|---|
| `DATA=[70], COUNT=1` | `"70"` |
| `DATA=[3, 30], COUNT=2` | `"330"` |
| `DATA=[12, 121], COUNT=2` | `"12121"` |
| `DATA=[9, 91, 919], COUNT=3` | `"991991"` |
| `DATA=[5, 5, 55], COUNT=3` | `"5555"` |
| `DATA=[100, 10], COUNT=2` | `"10100"` |
| `DATA=[818, 9, 100, 9], COUNT=4` | `"99818100"` |
| `DATA=[1, 10, 571, 473, 59, 54], COUNT=6` | `"5957154473110"` |
| `DATA=[636, 3, 446, 64, 6], COUNT=5` | `"6646364463"` |
| `DATA=[614, 365, 771, 96], COUNT=4` | `"96771614365"` |
| `DATA=[4, 1], COUNT=2` | `"41"` |
| `DATA=[74, 51, 4, 730], COUNT=4` | `"74730514"` |

```cobol
       01 WS-I PIC 99.
       01 WS-J PIC 99.
       01 WS-K PIC 99.
       01 WS-P PIC 99.
       01 WS-T-TABLE.
           05 WS-T PIC 9(3) OCCURS 8 TIMES.
       01 WS-X PIC 9(6).
       01 WS-Y PIC 9(6).
       01 WS-SX PIC 9(4).
       01 WS-SY PIC 9(4).
       01 WS-SWAP PIC 9(3).
       01 WS-E PIC ZZ9.

       PROCEDURE DIVISION USING LINKED-ITEMS.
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
           GOBACK.

       END PROGRAM FT3-BIGGEST-LABEL.
```

Closest known tasks:

- FT3-THOUSANDS-TEXT (this test): Write the whole number VALUE with a comma between groups of three digits, counted from the right. Put a minus sign directly before a negative number and write no other signs, leading zeros or leading spaces.
- FT3-LONG-ADD (this test): FIRST and SECOND each hold a whole number of 1 to 24 digits, written from the first position without leading zeros and followed by spaces. Return the exact sum as text, starting at the first position and without leading zeros.
- FT3-DAY-READINGS (this test): The first COUNT characters of TEXT (1..12) are digits. They are a list of days of the month written without separators. Every day is a number from 1 through 31 without a leading zero. Return in how many ways the digits can be split into such days. Return zero if it is impossible.

## FT3-TEAM-BLOCKS

binary search, trained kind of logic

The first COUNT entries (1..12) are positive amounts of work in a fixed order. Cut the row into at most TEAMS blocks of neighbouring entries, one block for each team. TEAMS is in 1..COUNT. Return the smallest possible total of the block with the most work.

| Inputs | Expected |
|---|---|
| `DATA=[8], COUNT=1, TEAMS=1` | `8` |
| `DATA=[7, 2, 5, 10, 8], COUNT=5, TEAMS=2` | `18` |
| `DATA=[1, 2, 3], COUNT=3, TEAMS=1` | `6` |
| `DATA=[4, 4, 4], COUNT=3, TEAMS=3` | `4` |
| `DATA=[6, 19, 2, 7], COUNT=4, TEAMS=4` | `19` |
| `DATA=[32, 31, 11, 17, 36, 31, 39], COUNT=5, TEAMS=2` | `64` |
| `DATA=[36, 1, 22, 30, 14, 38], COUNT=5, TEAMS=2` | `59` |
| `DATA=[38, 24, 7, 15, 24, 6, 32, 40, 25], COUNT=8, TEAMS=4` | `62` |
| `DATA=[20, 28, 3, 34, 40, 26, 1, 21, 24], COUNT=9, TEAMS=4` | `66` |
| `DATA=[28, 34, 24, 13, 5, 24], COUNT=5, TEAMS=2` | `62` |
| `DATA=[21, 29, 21, 35, 22, 24], COUNT=5, TEAMS=2` | `71` |
| `DATA=[13, 27, 40, 21, 4, 35, 39, 39], COUNT=8, TEAMS=4` | `74` |

```cobol
       01 WS-I PIC 99.
       01 WS-BLOCKS PIC 99.
       01 WS-LOW PIC 9(7).
       01 WS-HIGH PIC 9(7).
       01 WS-MID PIC 9(7).
       01 WS-S PIC 9(7).

       PROCEDURE DIVISION USING LINKED-ITEMS.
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
           GOBACK.

       END PROGRAM FT3-TEAM-BLOCKS.
```

Closest known tasks:

- FNL-LEDGER-CHUNKS (final test v2): Read COUNT blocks of four characters, where COUNT is 0..6. Every block contains '+' or '-' followed by three digits. Return the signed sum of the block amounts. Ignore characters after the specified blocks and return zero if there are none.
- WORK (corpus): Return work = force * distance.
- POWER-PHYS (corpus): Return power = work / time.

## FT3-LINE-WRAP

greedy allocation, trained kind of logic

TEXT holds one or more words of letters. Single spaces separate the words, the first word starts in the first position, and spaces fill the rest. Print the words in order on lines of at most WIDTH characters. Put a word on the current line if it fits after one separating space, and start a new line otherwise. No word is longer than WIDTH. Return 100 times the number of lines plus the length of the last line.

| Inputs | Expected |
|---|---|
| `TEXT="word", WIDTH=4` | `104` |
| `TEXT="ab cd", WIDTH=5` | `105` |
| `TEXT="ab cd", WIDTH=4` | `202` |
| `TEXT="a b c d e f", WIDTH=3` | `303` |
| `TEXT="abcde fghij klmno pqrst uvwxy zabcd efgh", WIDTH=40` | `140` |
| `TEXT="eecddd accccc ddb dede oooc c abbao c", WIDTH=15` | `307` |
| `TEXT="dabbbca bc aooaddc aec oebdo", WIDTH=10` | `309` |
| `TEXT="cb deobd edaddoa aboebb coaeee cde", WIDTH=15` | `310` |
| `TEXT="oaaee adaeee adee cebo", WIDTH=18` | `204` |
| `TEXT="bcd c abacb cbo bb da abbdac", WIDTH=10` | `406` |
| `TEXT="ao occa cd cd oea bb bc ecdbbeb e", WIDTH=18` | `215` |
| `TEXT="baocoo ebb doedoeb becdob aad dcc ce", WIDTH=17` | `310` |

```cobol
       01 WS-I PIC 99.
       01 WS-LINES-NOW PIC 99.
       01 WS-USED PIC 99.
       01 WS-LEN PIC 99.
       01 WS-C PIC X.

       PROCEDURE DIVISION USING LINKED-ITEMS.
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
           GOBACK.

       END PROGRAM FT3-LINE-WRAP.
```

Closest known tasks:

- COUNT-WORDS (corpus): Count words separated by spaces.
- V-WORD-COUNT (corpus): Count space-separated words.
- HA-WBREK-01 (training v2): String: count valid space-separated words (words > 1 char).

## FT3-VARIETY-WINDOW

window aggregation, trained kind of logic

Find the shortest run of neighbouring values among the first COUNT values (0..12) that contains at least KINDS different values. Return its length, or zero if there is no such run. KINDS is positive.

| Inputs | Expected |
|---|---|
| `DATA=[4], COUNT=0, KINDS=1` | `0` |
| `DATA=[4], COUNT=1, KINDS=1` | `1` |
| `DATA=[4, 4, 4], COUNT=3, KINDS=2` | `0` |
| `DATA=[1, 1, 2, 2, 3], COUNT=5, KINDS=3` | `4` |
| `DATA=[1, 2, 1, 3, 4], COUNT=5, KINDS=4` | `4` |
| `DATA=[2, 6, 4, 2, 1, 3, 1, 4, 4], COUNT=9, KINDS=2` | `2` |
| `DATA=[1, 2, 1, 4, 3, 3, 1, 5, 2, 4, 5, 6], COUNT=12, KINDS=2` | `2` |
| `DATA=[1, 1, 3, 2, 2, 6], COUNT=6, KINDS=4` | `5` |
| `DATA=[1, 2, 3, 1, 3, 4, 4, 5], COUNT=8, KINDS=4` | `5` |
| `DATA=[2, 3, 3, 3, 5, 1, 3, 4, 5], COUNT=9, KINDS=5` | `8` |
| `DATA=[1, 2, 3, 3, 3, 5, 6], COUNT=7, KINDS=4` | `6` |
| `DATA=[3, 5, 4, 3, 4, 4, 4, 5, 6, 6], COUNT=10, KINDS=4` | `6` |

```cobol
       01 WS-I PIC 99.
       01 WS-J PIC 99.
       01 WS-K PIC 99.
       01 WS-KINDS-NOW PIC 99.
       01 WS-LEN PIC 99.
       01 WS-FRESH PIC 9.

       PROCEDURE DIVISION USING LINKED-ITEMS.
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
           GOBACK.

       END PROGRAM FT3-VARIETY-WINDOW.
```

Closest known tasks:

- SUM-POSITIVES (corpus): Return the sum of the strictly positive values among the first count values.
- SUM-EVENS (corpus): Return the sum of the even values among the first count values.
- SUM-EVEN (corpus): Return the sum of the even values among the first count entries.

## FT3-SHARED-CHUNK

dynamic programming, trained kind of logic

FIRST and SECOND each hold a word of letters, followed by spaces. Find the longest piece of neighbouring letters that occurs in both words. Return that piece. If several pieces have this length, return the one that starts earliest in FIRST. The words share at least one letter.

| Inputs | Expected |
|---|---|
| `FIRST="abc", SECOND="xbz"` | `"b"` |
| `FIRST="banana", SECOND="ananas"` | `"anana"` |
| `FIRST="abxcd", SECOND="cdyab"` | `"ab"` |
| `FIRST="cobol", SECOND="cobol"` | `"cobol"` |
| `FIRST="aaaaaaaaaabc", SECOND="xbcx"` | `"bc"` |
| `FIRST="dcddccdb", SECOND="acabacdc"` | `"dc"` |
| `FIRST="cadcccbdd", SECOND="addccbbcdab"` | `"dcc"` |
| `FIRST="bbdcdbadbac", SECOND="cbcddbb"` | `"bb"` |
| `FIRST="ddbdacbcdc", SECOND="dddcabcca"` | `"dd"` |
| `FIRST="aadddbcbcaba", SECOND="cbcdaa"` | `"cbc"` |
| `FIRST="cdaabcad", SECOND="bdbaabbaaacc"` | `"aab"` |
| `FIRST="aabdbbcabaa", SECOND="cbbacacdbcb"` | `"db"` |

```cobol
       01 WS-I PIC 99.
       01 WS-J PIC 99.
       01 WS-BEST PIC 99.
       01 WS-LAST-POS PIC 99.
       01 WS-P PIC 99.
       01 WS-V-TABLE.
           05 WS-V PIC 99 OCCURS 13 TIMES.

       PROCEDURE DIVISION USING LINKED-ITEMS.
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
           GOBACK.

       END PROGRAM FT3-SHARED-CHUNK.
```

Closest known tasks:

- COUNT-WORDS (corpus): Count words separated by spaces.
- FT3-LINE-WRAP (this test): TEXT holds one or more words of letters. Single spaces separate the words, the first word starts in the first position, and spaces fill the rest. Print the words in order on lines of at most WIDTH characters. Put a word on the current line if it fits after one separating space, and start a new line otherwise. No word is longer than WIDTH. Return 100 times the number of lines plus the length of the last line.
- FT3-WORD-EDITS (this test): FIRST and SECOND each hold one word of 1 to 8 letters, followed by spaces. Turn the first word into the second one. Inserting a letter costs 2, deleting a letter costs 2, and replacing a letter with another one costs 3. Return the lowest total cost.

## FT3-TRIPLE-TARGET

two pointers, trained kind of logic

The first COUNT values (0..12) are in nondecreasing order. Return how many groups of three different positions have values whose sum is strictly less than TARGET. The order inside a group does not matter, and equal values at different positions are different entries.

| Inputs | Expected |
|---|---|
| `DATA=[1, 2], COUNT=2, TARGET=90` | `0` |
| `DATA=[1, 2, 3], COUNT=3, TARGET=6` | `0` |
| `DATA=[1, 2, 3], COUNT=3, TARGET=7` | `1` |
| `DATA=[2, 2, 2, 2, 2], COUNT=5, TARGET=7` | `10` |
| `DATA=[-4, -1, 0, 3], COUNT=4, TARGET=0` | `3` |
| `DATA=[-18, -4, 6, 21, 29], COUNT=5, TARGET=50` | `9` |
| `DATA=[-15, -11, -11, -6, -2, 2, 14, 16, 33, 35, 37, 39], COUNT=12, TARGET=2` | `37` |
| `DATA=[-19, -10, -9, 7, 11, 12, 18, 24, 25, 31, 37, 40], COUNT=12, TARGET=49` | `128` |
| `DATA=[-7, 3, 7, 12, 14, 17, 18, 19, 21, 29, 33, 37], COUNT=12, TARGET=50` | `103` |
| `DATA=[-18, -1, -1, 27, 35], COUNT=5, TARGET=30` | `6` |
| `DATA=[-10, -1, 3, 10, 15, 15, 25, 28, 29, 33], COUNT=10, TARGET=39` | `47` |
| `DATA=[-18, -14, -9, 0, 5, 6, 7, 12, 16], COUNT=9, TARGET=27` | `77` |

```cobol
       01 WS-I PIC 99.
       01 WS-J PIC 99.
       01 WS-K PIC 99.

       PROCEDURE DIVISION USING LINKED-ITEMS.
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
           GOBACK.

       END PROGRAM FT3-TRIPLE-TARGET.
```

Closest known tasks:

- COUNT-EQUAL-TO (corpus): Return how many of the first count values equal target.
- COUNT-EXCEEDING (corpus): Return how many of the first count values are strictly above 10.
- COUNT-ZERO (corpus): Return how many of the first count values equal zero.

## FT3-POSTFIX-VALUE

expression evaluation, new kind of logic

The first COUNT characters of TEXT (1..23) are a valid expression in which every operator follows its two operands. Each operand is a single digit or the value of an earlier part, and the operators are +, - and *. For example, 72-3* means (7 - 2) * 3. Return the value of the expression. All values fit in RESULT.

| Inputs | Expected |
|---|---|
| `TEXT="8", COUNT=1` | `8` |
| `TEXT="29-", COUNT=3` | `-7` |
| `TEXT="72-3*", COUNT=5` | `15` |
| `TEXT="9123*-+", COUNT=7` | `4` |
| `TEXT="56*4", COUNT=3` | `30` |
| `TEXT="95-0*4+", COUNT=7` | `4` |
| `TEXT="222*++", COUNT=5` | `6` |
| `TEXT="6378*-1++", COUNT=9` | `-46` |
| `TEXT="11*937+3+*9*+7-", COUNT=13` | `1054` |
| `TEXT="83*5*3-+", COUNT=7` | `117` |
| `TEXT="38*793*-91-+-7-", COUNT=13` | `36` |
| `TEXT="887**79--", COUNT=9` | `450` |

```cobol
       01 WS-I PIC 99.
       01 WS-TOP PIC 99.
       01 WS-D PIC 9.
       01 WS-S-TABLE.
           05 WS-S PIC S9(9) OCCURS 12 TIMES.
       01 WS-C PIC X.

       PROCEDURE DIVISION USING LINKED-ITEMS.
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
           GOBACK.

       END PROGRAM FT3-POSTFIX-VALUE.
```

Closest known tasks:

- FT3-INFIX-VALUE (this test): The first COUNT characters of TEXT (1..17) are single digits with one of the operators +, - and * between each pair of neighbouring digits. Return the value of this expression. Multiply before you add or subtract, and otherwise work from left to right.
- FT3-DIGIT-COMPLEMENT (this test): Copy TEXT to RESULT, but replace every decimal digit with the digit that must be added to it to make 9. For example, 2 becomes 7. All other characters stay the same.
- COUNT-DIGITS-STR (corpus): Count the decimal-digit characters in text.

## FT3-INFIX-VALUE

expression evaluation, new kind of logic

The first COUNT characters of TEXT (1..17) are single digits with one of the operators +, - and * between each pair of neighbouring digits. Return the value of this expression. Multiply before you add or subtract, and otherwise work from left to right.

| Inputs | Expected |
|---|---|
| `TEXT="6", COUNT=1` | `6` |
| `TEXT="2-9", COUNT=3` | `-7` |
| `TEXT="2+3*4", COUNT=5` | `14` |
| `TEXT="9-2*3-1", COUNT=7` | `2` |
| `TEXT="4*5*2-7*8", COUNT=9` | `-16` |
| `TEXT="8-3+2", COUNT=5` | `7` |
| `TEXT="1-2*0+2-", COUNT=5` | `1` |
| `TEXT="0-7*0+3*0*1*4*0-", COUNT=13` | `0` |
| `TEXT="7-2-0+8*4+8*6+0*", COUNT=13` | `85` |
| `TEXT="4-0-4-1+8", COUNT=7` | `-1` |
| `TEXT="1*2-6-", COUNT=5` | `-4` |
| `TEXT="0+4+1-6*3*2+3*5+9+0-", COUNT=17` | `-7` |

```cobol
       01 WS-I PIC 99.
       01 WS-D PIC 9.
       01 WS-TERM PIC S9(10).
       01 WS-OP PIC X.

       PROCEDURE DIVISION USING LINKED-ITEMS.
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
           GOBACK.

       END PROGRAM FT3-INFIX-VALUE.
```

Closest known tasks:

- FT3-POSTFIX-VALUE (this test): The first COUNT characters of TEXT (1..23) are a valid expression in which every operator follows its two operands. Each operand is a single digit or the value of an earlier part, and the operators are +, - and *. For example, 72-3* means (7 - 2) * 3. Return the value of the expression. All values fit in RESULT.
- DIGIT-SUM-1 (corpus): Return the sum of digits of n.
- DIGIT-COUNT-1 (corpus): Return the number of digits in n.

## FT3-FRIEND-GROUPS

connected groups, new kind of logic

There are PEOPLE people (1..12), numbered from 1. For each I in 1..COUNT, persons FIRSTS(I) and SECONDS(I) are friends. COUNT is in 0..12. Two people belong to the same group if a chain of friendships connects them, and a person without friends is a group of one. Return 100 times the number of groups plus the size of the largest group.

| Inputs | Expected |
|---|---|
| `FIRSTS=[1], SECONDS=[2], COUNT=0, PEOPLE=4` | `401` |
| `FIRSTS=[1], SECONDS=[2], COUNT=1, PEOPLE=2` | `102` |
| `FIRSTS=[1, 3, 2], SECONDS=[2, 4, 3], COUNT=3, PEOPLE=5` | `204` |
| `FIRSTS=[1, 2], SECONDS=[2, 1], COUNT=2, PEOPLE=3` | `202` |
| `FIRSTS=[6, 7, 11, 7, 4, 10], SECONDS=[9, 10, 4, 3, 1, 4], COUNT=6, PEOPLE=12` | `606` |
| `FIRSTS=[5, 8, 9, 5, 5, 3], SECONDS=[6, 9, 6, 1, 2, 1], COUNT=6, PEOPLE=9` | `307` |
| `FIRSTS=[2, 7, 6, 4, 2, 1, 6, 5], SECONDS=[1, 5, 8, 2, 1, 4, 8, 2], COUNT=8, PEOPLE=8` | `305` |
| `FIRSTS=[5, 4, 1, 1, 4, 1, 2, 5, 5], SECONDS=[1, 2, 6, 6, 3, 6, 6, 4, 2], COUNT=9, PEOPLE=6` | `106` |
| `FIRSTS=[6, 7], SECONDS=[3, 6], COUNT=2, PEOPLE=7` | `503` |
| `FIRSTS=[5, 6], SECONDS=[3, 3], COUNT=2, PEOPLE=7` | `503` |
| `FIRSTS=[2, 10, 4, 4, 6, 7, 7, 7, 1], SECONDS=[9, 2, 2, 8, 9, 2, 6, 5, 8], COUNT=9, PEOPLE=11` | `309` |
| `FIRSTS=[4, 6, 5, 4, 6], SECONDS=[3, 4, 1, 5, 1], COUNT=5, PEOPLE=6` | `205` |

```cobol
       01 WS-I PIC 99.
       01 WS-J PIC 99.
       01 WS-A PIC 99.
       01 WS-B PIC 99.
       01 WS-G-TABLE.
           05 WS-G PIC 99 OCCURS 12 TIMES.
       01 WS-N-TABLE.
           05 WS-N PIC 99 OCCURS 12 TIMES.
       01 WS-BIG PIC 99.

       PROCEDURE DIVISION USING LINKED-ITEMS.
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
           GOBACK.

       END PROGRAM FT3-FRIEND-GROUPS.
```

Closest known tasks:

- FT3-SPLIT-BILL (this test): PEOPLE friends share a bill of TOTAL cents as evenly as possible. The cents left over after an equal split are paid one each by the first friends in order. Return the cents paid by friend number WHO, where WHO is in 1..PEOPLE.
- FT3-EXTREME-GAP (this test): From the first COUNT values (1..12), add the TOP largest entries and subtract the TOP smallest entries. Equal values count as separate entries, and an entry can belong to both groups. TOP is in 1..COUNT. Return the result.
- FT3-CANOE-PAIRS (this test): The first COUNT entries (0..12) are the weights of people, in nondecreasing order. Each canoe carries one or two people with a total weight of at most LIMIT. Nobody weighs more than LIMIT. Return the smallest number of canoes that carries everyone.

## FT3-CHEAPEST-ROUTE

shortest path, new kind of logic

Towns are numbered 1..12. For each I in 1..COUNT, a one-way road leads from town STARTS(I) to town ENDS(I) and costs TOLLS(I), which is positive. COUNT is in 0..12. Travel from town 1 to town GOAL along these roads. Return the lowest total cost, or -1 if GOAL cannot be reached. The cost is zero if GOAL is 1.

| Inputs | Expected |
|---|---|
| `STARTS=[1], ENDS=[2], TOLLS=[5], COUNT=0, GOAL=2` | `-1` |
| `STARTS=[1], ENDS=[2], TOLLS=[5], COUNT=1, GOAL=1` | `0` |
| `STARTS=[1, 2, 1], ENDS=[2, 3, 3], TOLLS=[4, 5, 10], COUNT=3, GOAL=3` | `9` |
| `STARTS=[2], ENDS=[1], TOLLS=[5], COUNT=1, GOAL=2` | `-1` |
| `STARTS=[3, 2, 1], ENDS=[4, 3, 2], TOLLS=[1, 2, 3], COUNT=3, GOAL=4` | `6` |
| `STARTS=[2, 1, 6, 5, 1, 3, 1, 6, 1, 4], ENDS=[1, 2, 1, 4, 5, 5, 6, 1, 5, 3], TOLLS=[27, 8, 23, 13, 11, 20, 40, 25, 7, 30], COUNT=10, GOAL=6` | `40` |
| `STARTS=[6, 1, 6, 1, 6, 5, 6, 2], ENDS=[3, 4, 3, 6, 4, 6, 2, 6], TOLLS=[13, 4, 7, 11, 16, 33, 15, 14], COUNT=8, GOAL=6` | `11` |
| `STARTS=[6, 1, 6, 4, 4, 1, 6, 4, 4, 2, 1, 6], ENDS=[5, 4, 3, 5, 2, 4, 1, 1, 6, 1, 5, 4], TOLLS=[10, 1, 5, 37, 37, 32, 17, 37, 28, 36, 14, 11], COUNT=12, GOAL=5` | `14` |
| `STARTS=[4, 1, 1, 1, 6, 3, 5, 3, 2, 1, 5], ENDS=[1, 3, 5, 2, 2, 4, 6, 2, 4, 3, 3], TOLLS=[10, 7, 5, 38, 34, 20, 8, 22, 1, 36, 32], COUNT=11, GOAL=3` | `7` |
| `STARTS=[2, 1, 5, 2, 1, 3, 4, 6, 4], ENDS=[3, 6, 1, 1, 3, 5, 5, 2, 2], TOLLS=[38, 27, 35, 14, 23, 38, 34, 5, 12], COUNT=9, GOAL=3` | `23` |
| `STARTS=[3, 1, 6, 5, 6, 2, 6, 1, 6, 5, 6], ENDS=[4, 6, 3, 6, 5, 3, 1, 5, 1, 2, 1], TOLLS=[35, 32, 34, 17, 29, 35, 18, 9, 7, 10, 31], COUNT=11, GOAL=5` | `9` |
| `STARTS=[5, 4, 1, 4, 5, 2], ENDS=[6, 3, 5, 2, 4, 1], TOLLS=[15, 23, 21, 18, 30, 20], COUNT=6, GOAL=5` | `21` |

```cobol
       01 WS-I PIC 99.
       01 WS-R PIC 99.
       01 WS-A PIC 99.
       01 WS-B PIC 99.
       01 WS-D-TABLE.
           05 WS-D PIC 9(8) OCCURS 12 TIMES.
       01 WS-NEW-COST PIC 9(8).

       PROCEDURE DIVISION USING LINKED-ITEMS.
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
           GOBACK.

       END PROGRAM FT3-CHEAPEST-ROUTE.
```

Closest known tasks:

- FNL-DUAL-PRINTERS (final test v2): Two printers start at time zero. The first finishes a page every A minutes and the second every B minutes. Both intervals are positive. Return the first integer minute at which their total finished pages reach GOAL. A goal of zero is reached at time zero.
- FT3-SALES-BONUS (this test): A seller sold SOLD items against a goal of GOAL. Below the goal the bonus is zero. At the goal it is 100, plus 10 for every full group of 5 items above the goal. If STREAK is at least 3, the bonus is doubled. Return the bonus.
- FT3-WORD-EDITS (this test): FIRST and SECOND each hold one word of 1 to 8 letters, followed by spaces. Turn the first word into the second one. Inserting a letter costs 2, deleting a letter costs 2, and replacing a letter with another one costs 3. Return the lowest total cost.

## FT3-PROJECT-END

dependency ordering, new kind of logic

A project has COUNT tasks (1..12), numbered from 1. Task I takes DAYS(I) days. It can start only when tasks NEEDS-A(I) and NEEDS-B(I) are both finished, and a zero there means no such task. A needed task can have a higher number, but tasks never wait for each other in a circle. Any number of tasks can run at the same time. Return the smallest number of days that finishes the project.

| Inputs | Expected |
|---|---|
| `DAYS=[5], NEEDS-A=[0], NEEDS-B=[0], COUNT=1` | `5` |
| `DAYS=[5, 7], NEEDS-A=[0, 0], NEEDS-B=[0, 0], COUNT=2` | `7` |
| `DAYS=[5, 7, 2], NEEDS-A=[3, 1, 0], NEEDS-B=[0, 0, 0], COUNT=3` | `14` |
| `DAYS=[4, 9, 1], NEEDS-A=[0, 0, 1], NEEDS-B=[0, 0, 2], COUNT=3` | `10` |
| `DAYS=[7, 10, 5, 12, 17, 12], NEEDS-A=[5, 0, 4, 5, 0, 0], NEEDS-B=[3, 3, 5, 0, 0, 2], COUNT=6` | `56` |
| `DAYS=[7, 9, 12, 7, 7, 9, 13, 10, 14, 11, 20], NEEDS-A=[5, 0, 11, 2, 0, 5, 4, 0, 1, 11, 8], NEEDS-B=[0, 9, 11, 10, 0, 5, 3, 0, 6, 2, 8], COUNT=11` | `70` |
| `DAYS=[4, 2, 10, 6, 14, 16, 6, 12], NEEDS-A=[0, 5, 5, 0, 8, 8, 3, 4], NEEDS-B=[8, 7, 0, 0, 1, 8, 5, 0], COUNT=8` | `54` |
| `DAYS=[15, 10, 1, 19, 3, 7, 17, 11, 17, 13], NEEDS-A=[5, 8, 8, 0, 8, 0, 0, 6, 4, 7], NEEDS-B=[5, 0, 8, 0, 2, 0, 0, 6, 0, 0], COUNT=10` | `46` |
| `DAYS=[5, 3, 10, 13], NEEDS-A=[0, 0, 0, 3], NEEDS-B=[3, 0, 0, 3], COUNT=4` | `23` |
| `DAYS=[10, 2, 20, 1, 17, 11, 19, 6, 20, 20], NEEDS-A=[10, 10, 5, 8, 4, 9, 0, 0, 0, 0], NEEDS-B=[2, 8, 6, 2, 1, 4, 6, 10, 4, 0], COUNT=10` | `80` |
| `DAYS=[11, 11, 17, 19], NEEDS-A=[3, 1, 0, 3], NEEDS-B=[0, 3, 0, 3], COUNT=4` | `39` |
| `DAYS=[14, 10, 3, 5, 16, 9, 2, 12], NEEDS-A=[0, 0, 6, 1, 3, 0, 0, 2], NEEDS-B=[7, 0, 0, 3, 4, 0, 0, 2], COUNT=8` | `37` |

```cobol
       01 WS-I PIC 99.
       01 WS-R PIC 99.
       01 WS-A PIC 99.
       01 WS-B PIC 99.
       01 WS-F-TABLE.
           05 WS-F PIC 9(8) OCCURS 12 TIMES.
       01 WS-S PIC 9(8).

       PROCEDURE DIVISION USING LINKED-ITEMS.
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
           GOBACK.

       END PROGRAM FT3-PROJECT-END.
```

Closest known tasks:

- DAYS-IN-MONTH (corpus): Return the number of days in a given month of a given year.
- FT3-SHORTEST-JOB (this test): Job I arrives at time ARRIVALS(I) and needs LENGTHS(I) minutes, for the first COUNT jobs (0..12). Jobs can be listed in any order of arrival. One machine starts at time zero and finishes each job it starts. When it is free, it takes the job with the smallest length among those that have arrived, and the one with the lower position on a tie. If none is waiting, it idles until the next arrival. Return the sum over all jobs of the start time minus the arrival time.
- FT3-DAY-READINGS (this test): The first COUNT characters of TEXT (1..12) are digits. They are a list of days of the month written without separators. Every day is a number from 1 through 31 without a leading zero. Return in how many ways the digits can be split into such days. Return zero if it is impossible.

## FT3-RECENT-PAGES

caching, new kind of logic

A memory with SLOTS places (1..6) starts empty. Read the first COUNT page numbers (0..12) in order. If a page is in the memory, it is a hit. Otherwise it is a miss and the page is stored. If the memory is full, the new page replaces the page whose latest use, as a hit or a miss, is longest ago. Return the number of misses.

| Inputs | Expected |
|---|---|
| `DATA=[5], COUNT=0, SLOTS=2` | `0` |
| `DATA=[5, 5, 5], COUNT=3, SLOTS=1` | `1` |
| `DATA=[1, 2, 1, 3, 1, 2], COUNT=6, SLOTS=2` | `4` |
| `DATA=[1, 2, 3, 1, 2, 3], COUNT=6, SLOTS=2` | `6` |
| `DATA=[0, 0, 7, 0], COUNT=4, SLOTS=3` | `2` |
| `DATA=[3, 6, 2, 5, 1, 1, 4, 6, 3, 1, 6], COUNT=11, SLOTS=3` | `9` |
| `DATA=[5, 2, 4, 3, 5, 1, 6, 2, 2], COUNT=9, SLOTS=4` | `7` |
| `DATA=[4, 3, 3, 2, 4, 3, 3, 4, 4, 1], COUNT=9, SLOTS=3` | `3` |
| `DATA=[6, 4, 2, 3, 5, 4, 6, 2, 4, 5, 1, 3], COUNT=10, SLOTS=2` | `10` |
| `DATA=[4, 2, 4, 2, 3, 4, 4, 1, 4, 1, 2], COUNT=11, SLOTS=2` | `6` |
| `DATA=[1, 5, 5, 4, 6, 1, 3, 3, 6, 2, 2, 6], COUNT=10, SLOTS=2` | `8` |
| `DATA=[1, 1, 2, 4, 4, 3, 1, 3, 1, 4], COUNT=8, SLOTS=2` | `5` |

```cobol
       01 WS-I PIC 99.
       01 WS-J PIC 99.
       01 WS-FOUND PIC 99.
       01 WS-OLD PIC 99.
       01 WS-P-TABLE.
           05 WS-P PIC S9(6) OCCURS 6 TIMES.
       01 WS-U-TABLE.
           05 WS-U PIC 99 OCCURS 6 TIMES.

       PROCEDURE DIVISION USING LINKED-ITEMS.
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
           GOBACK.

       END PROGRAM FT3-RECENT-PAGES.
```

Closest known tasks:

- FT3-PAGE-FILL (this test): TOTAL records are printed on pages of SIZE records each. Return the number of records on page PAGE, counted from 1. Return zero if there is no such page. SIZE and PAGE are positive.
- FNL-DUAL-PRINTERS (final test v2): Two printers start at time zero. The first finishes a page every A minutes and the second every B minutes. Both intervals are positive. Return the first integer minute at which their total finished pages reach GOAL. A goal of zero is reached at time zero.
- SUM-EVEN-UPTO (corpus): Return the sum of the even numbers from 1 to n.

## FT3-TENPIN-TOTAL

game scoring, new kind of logic

ROLLS holds the pins knocked down by each roll of a complete bowling game with 5 frames, in order, and then zeros. A frame is one roll that knocks down 10 pins (a strike), or else two rolls. A strike scores 10 plus the pins of the next two rolls. Two rolls that knock down 10 pins together (a spare) score 10 plus the pins of the next roll. Any other frame scores its own pins. Extra rolls after a strike or spare in frame 5 only count toward the score of that frame. Return the total score.

| Inputs | Expected |
|---|---|
| `ROLLS=[0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]` | `0` |
| `ROLLS=[10, 10, 10, 10, 10, 10, 10, 0, 0, 0, 0, 0]` | `150` |
| `ROLLS=[5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 0]` | `75` |
| `ROLLS=[3, 4, 3, 4, 3, 4, 3, 4, 3, 4, 0, 0]` | `35` |
| `ROLLS=[0, 10, 4, 0, 10, 10, 1, 2, 0, 0, 0, 0]` | `55` |
| `ROLLS=[4, 6, 10, 7, 3, 0, 10, 10, 1, 3, 0, 0]` | `84` |
| `ROLLS=[8, 2, 6, 4, 3, 7, 10, 1, 9, 1, 0, 0]` | `80` |
| `ROLLS=[1, 9, 6, 3, 10, 8, 2, 8, 2, 2, 0, 0]` | `75` |
| `ROLLS=[8, 0, 10, 10, 6, 2, 10, 9, 0, 0, 0, 0]` | `79` |
| `ROLLS=[2, 3, 10, 5, 1, 10, 9, 1, 7, 0, 0, 0]` | `64` |
| `ROLLS=[6, 4, 7, 3, 10, 10, 9, 1, 0, 0, 0, 0]` | `96` |
| `ROLLS=[4, 6, 8, 2, 5, 2, 10, 10, 7, 2, 0, 0]` | `86` |

```cobol
       01 WS-I PIC 99.
       01 WS-P PIC 99.
       01 WS-PINS PIC 99.

       PROCEDURE DIVISION USING LINKED-ITEMS.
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
           GOBACK.

       END PROGRAM FT3-TENPIN-TOTAL.
```

Closest known tasks:

- FNL-FRAME-LENGTH (final test v2): Scan the first COUNT characters. 'S' starts a frame or restarts an open frame. 'E' closes an open frame. Between S and E each 'D' adds one to the payload length. Count closed frames with exactly TARGET payload characters. Ignore E and D outside a frame and ignore an unfinished frame. Input uses S, E and D.
- FNL-FRAME-BUDGET (final test v2): Construct consecutive square frames of side lengths 1 through k. A frame of side length s consumes exactly 8*s units of stock plus OVERHEAD units. Return the greatest k whose cumulative cost fits within STOCK. Return zero if the first frame cannot be built. STOCK and OVERHEAD are in 0..999999.
- FT3-RALLY-GAMES (this test): The first COUNT characters of TEXT (0..24) are A or B and name the winner of each point. A player wins a game with at least 5 points and a lead of at least 2 points, and then both scores return to zero. Return 1000 times the games won by A, plus 100 times the games won by B, plus 10 times A's points in the unfinished game, plus B's points in it. Both scores in the unfinished game are below 10.

## FT3-LONG-ADD

long arithmetic, new kind of logic

FIRST and SECOND each hold a whole number of 1 to 24 digits, written from the first position without leading zeros and followed by spaces. Return the exact sum as text, starting at the first position and without leading zeros.

| Inputs | Expected |
|---|---|
| `FIRST="0", SECOND="0"` | `"0"` |
| `FIRST="95", SECOND="5"` | `"100"` |
| `FIRST="999999999999999999999999", SECOND="1"` | `"1000000000000000000000000"` |
| `FIRST="7", SECOND="123456789012345678901234"` | `"123456789012345678901241"` |
| `FIRST="999999999999999999999999", SECOND="999999999999999999999999"` | `"1999999999999999999999998"` |
| `FIRST="52622876279431663726539", SECOND="508859717849453625855"` | `"53131735997281117352394"` |
| `FIRST="695304057957534363867", SECOND="679966779"` | `"695304057958214330646"` |
| `FIRST="9115970664180930", SECOND="1862221711912622"` | `"10978192376093552"` |
| `FIRST="42532259916", SECOND="75553621102477375587246"` | `"75553621102519907847162"` |
| `FIRST="398575445385", SECOND="35183451209859109288"` | `"35183451608434554673"` |
| `FIRST="3104298533931141113", SECOND="819265215306407505"` | `"3923563749237548618"` |
| `FIRST="2906681488842263283581", SECOND="3647239646942779694"` | `"2910328728489206063275"` |

```cobol
       01 WS-N PIC 99.
       01 WS-M PIC 99.
       01 WS-P PIC 99.
       01 WS-S PIC 99.
       01 WS-D PIC 9.
       01 WS-LINE-OUT PIC X(25).

       PROCEDURE DIVISION USING LINKED-ITEMS.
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
           GOBACK.

       END PROGRAM FT3-LONG-ADD.
```

Closest known tasks:

- LTRIM (corpus): Remove leading spaces.
- FT3-DIGIT-ROUNDS (this test): Start with NUMBER, written without leading zeros. In each round, replace the number with the product of its decimal digits. Stop when it has a single digit. Return the number of rounds. A number that starts with one digit needs zero rounds.
- TRIM-ALL (corpus): Remove leading and trailing spaces.

## FT3-PEG-FEEDBACK

code breaking, new kind of logic

SECRET and GUESS each hold six letters. First count the positions with equal letters. Then set these positions aside and match the letters that remain in GUESS with equal letters that remain in SECRET. Each letter can be used in only one match. Return 10 times the number of equal positions plus the number of the other matches.

| Inputs | Expected |
|---|---|
| `SECRET="ABCDEF", GUESS="GHIJKL"` | `0` |
| `SECRET="ABCABC", GUESS="ABCABC"` | `60` |
| `SECRET="AABBCC", GUESS="CCAABB"` | `6` |
| `SECRET="AAAAAB", GUESS="BAAAAA"` | `42` |
| `SECRET="ABCDEF", GUESS="AAAAAA"` | `10` |
| `SECRET="CEABBA", GUESS="EEDBBA"` | `40` |
| `SECRET="BFBFFA", GUESS="CAFBAE"` | `3` |
| `SECRET="AAAAAB", GUESS="ACFCBD"` | `11` |
| `SECRET="BDCCAB", GUESS="FACABA"` | `12` |
| `SECRET="BACBBB", GUESS="CBCCBA"` | `22` |
| `SECRET="BBBACA", GUESS="BDAACB"` | `32` |
| `SECRET="DCBCCB", GUESS="BAEACD"` | `12` |

```cobol
       01 WS-I PIC 99.
       01 WS-J PIC 99.
       01 WS-A PIC X(6).
       01 WS-B PIC X(6).

       PROCEDURE DIVISION USING LINKED-ITEMS.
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
           GOBACK.

       END PROGRAM FT3-PEG-FEEDBACK.
```

Closest known tasks:

- FT3-PAIR-COLLAPSE (this test): Take the first COUNT characters of TEXT (1..24), all lowercase letters. While two neighbouring characters are equal, remove both of them, which can bring other equal characters together. Return the letters that remain, in order. At least one letter always remains.
- V33-0005 (training v3.3): Ignore trailing spaces of L-TEXT. Match uppercase letters. Copy only matches in input order. Pad RESULT on the right with spaces. For input fields ('Ab3# yB9'), return 'AB'.
- V33-0009 (training v3.3): Ignore trailing spaces of L-TEXT. Match lowercase letters. Copy only matches in input order. Pad RESULT on the right with spaces. For input fields ('Ab3# yB9'), return 'by'.

## FT3-NEXT-ORDER

permutations, new kind of logic

List all different orders of the first COUNT values (1..8) from smallest to largest. Compare two orders by the first position where they differ. Return the order that comes directly after the given one. After the last order comes the first. Values can repeat. Leave the unused entries of RESULT at zero.

| Inputs | Expected |
|---|---|
| `DATA=[6], COUNT=1` | `[6]` |
| `DATA=[3, 2, 1], COUNT=3` | `[1, 2, 3]` |
| `DATA=[1, 3, 2], COUNT=3` | `[2, 1, 3]` |
| `DATA=[2, 2, 5], COUNT=3` | `[2, 5, 2]` |
| `DATA=[1, 5, 4, 3, 2], COUNT=5` | `[2, 1, 3, 4, 5]` |
| `DATA=[3, 4, 5, 4, 1], COUNT=5` | `[3, 5, 1, 4, 4]` |
| `DATA=[2, 8, 7, 6, 5, 4, 3, 1], COUNT=8` | `[3, 1, 2, 4, 5, 6, 7, 8]` |
| `DATA=[4, 2, 2, 5, 5], COUNT=4` | `[4, 2, 5, 2]` |
| `DATA=[3, 4, 4, 3, 1, 4, 1, 1], COUNT=6` | `[3, 4, 4, 3, 4, 1]` |
| `DATA=[4, 1, 4, 2], COUNT=4` | `[4, 2, 1, 4]` |
| `DATA=[4, 2, 1, 3, 2, 2, 4, 4], COUNT=6` | `[4, 2, 2, 1, 2, 3]` |
| `DATA=[1, 4, 5, 2, 2, 3], COUNT=4` | `[1, 5, 2, 4]` |

```cobol
       01 WS-I PIC 99.
       01 WS-J PIC 99.
       01 WS-P PIC 99.
       01 WS-SWAP PIC S9(9).

       PROCEDURE DIVISION USING LINKED-ITEMS.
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
           GOBACK.

       END PROGRAM FT3-NEXT-ORDER.
```

Closest known tasks:

- FT3-MAGNITUDE-ORDER (this test): Sort the first COUNT values (0..12) by absolute value, smallest first. If two values have the same absolute value, the negative one comes first. Return the sorted values and leave the unused entries of RESULT at zero.
- ARRAY-MIN (corpus): Return the smallest of the first count values.
- ARRAY-MAX (corpus): Return the largest of the first count values.

## FT3-LIFE-GRID

cellular automata, new kind of logic

CELLS holds a grid with 3 rows and 4 columns of zeros and ones, row by row. The neighbours of a cell are the up to eight cells that touch it by a side or a corner. In each round all cells change at the same time. A cell becomes 1 if exactly three neighbours were 1, or if it was 1 and exactly two neighbours were 1. Otherwise it becomes 0. Return the grid after ROUNDS rounds (0..9).

| Inputs | Expected |
|---|---|
| `CELLS=[0, 1, 1, 0, 0, 1, 1, 0, 0, 1, 1, 0], ROUNDS=0` | `[0, 1, 1, 0, 0, 1, 1, 0, 0, 1, 1, 0]` |
| `CELLS=[1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1], ROUNDS=1` | `[1, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 1]` |
| `CELLS=[0, 0, 0, 0, 1, 1, 1, 0, 0, 0, 0, 0], ROUNDS=1` | `[0, 1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0]` |
| `CELLS=[0, 1, 1, 0, 0, 1, 1, 0, 0, 0, 0, 0], ROUNDS=9` | `[0, 1, 1, 0, 0, 1, 1, 0, 0, 0, 0, 0]` |
| `CELLS=[0, 0, 1, 0, 1, 1, 1, 1, 0, 0, 1, 0], ROUNDS=2` | `[0, 0, 1, 1, 0, 0, 0, 0, 0, 0, 1, 1]` |
| `CELLS=[0, 0, 0, 0, 0, 1, 1, 1, 1, 0, 0, 1], ROUNDS=1` | `[0, 0, 1, 0, 0, 1, 1, 1, 0, 1, 0, 1]` |
| `CELLS=[0, 0, 1, 0, 1, 0, 1, 1, 1, 0, 1, 1], ROUNDS=3` | `[0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]` |
| `CELLS=[0, 0, 0, 0, 0, 1, 0, 0, 1, 1, 1, 1], ROUNDS=2` | `[0, 0, 0, 0, 1, 0, 1, 0, 1, 0, 1, 0]` |
| `CELLS=[0, 0, 1, 0, 0, 1, 0, 0, 1, 1, 1, 1], ROUNDS=3` | `[0, 0, 0, 0, 1, 0, 1, 0, 1, 0, 1, 0]` |
| `CELLS=[1, 0, 1, 1, 1, 0, 0, 0, 0, 1, 1, 0], ROUNDS=2` | `[0, 0, 0, 0, 1, 1, 1, 0, 0, 0, 0, 0]` |
| `CELLS=[1, 1, 0, 0, 1, 0, 0, 1, 0, 0, 0, 0], ROUNDS=3` | `[1, 1, 0, 0, 1, 1, 0, 0, 0, 0, 0, 0]` |
| `CELLS=[0, 1, 0, 0, 0, 0, 1, 0, 1, 0, 1, 0], ROUNDS=1` | `[0, 0, 0, 0, 0, 0, 1, 0, 0, 1, 0, 0]` |

```cobol
       01 WS-I PIC 99.
       01 WS-K PIC 99.
       01 WS-R PIC 99.
       01 WS-C PIC 99.
       01 WS-P PIC 99.
       01 WS-Q PIC 99.
       01 WS-S PIC 99.
       01 WS-B-TABLE.
           05 WS-B PIC 9 OCCURS 30 TIMES.

       PROCEDURE DIVISION USING LINKED-ITEMS.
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
           GOBACK.

       END PROGRAM FT3-LIFE-GRID.
```

Closest known tasks:

- FT3-XOR-ROW (this test): The first COUNT cells (1..12) are 0 or 1. In each round all cells change at the same time. A cell becomes 1 if exactly one of its left and right neighbours was 1, and 0 otherwise. Neighbours outside the row count as 0. Return the row after ROUNDS rounds (0..20) and leave the unused entries of RESULT at zero.
- FT3-PEAK-CELLS (this test): CELLS holds a grid with 3 rows and 4 columns, row by row. A cell is a peak if it is strictly greater than every cell that shares a side with it. Return the sum of the values of all peaks, or zero if there are none.
- FT3-LARGEST-PATCH (this test): CELLS holds a grid with 3 rows and 4 columns, row by row. Its values are in 1..9. A patch is a group of cells with the same value in which every cell can be reached from every other one by steps between cells that share a side. Find the patch with the most cells and, on a tie, the one with the larger value. Return 100 times its number of cells plus its value.

## FT3-XOR-ROW

cellular automata, new kind of logic

The first COUNT cells (1..12) are 0 or 1. In each round all cells change at the same time. A cell becomes 1 if exactly one of its left and right neighbours was 1, and 0 otherwise. Neighbours outside the row count as 0. Return the row after ROUNDS rounds (0..20) and leave the unused entries of RESULT at zero.

| Inputs | Expected |
|---|---|
| `DATA=[1], COUNT=1, ROUNDS=1` | `[0]` |
| `DATA=[1, 0, 1], COUNT=3, ROUNDS=0` | `[1, 0, 1]` |
| `DATA=[0, 1, 0], COUNT=3, ROUNDS=1` | `[1, 0, 1]` |
| `DATA=[1, 1, 1, 1], COUNT=4, ROUNDS=1` | `[1, 0, 0, 1]` |
| `DATA=[0, 1, 1, 0, 0, 1, 1, 0, 1, 0, 1, 1], COUNT=12, ROUNDS=1` | `[1, 1, 1, 1, 1, 1, 1, 0, 0, 0, 1, 1]` |
| `DATA=[1, 0, 0, 0, 0, 1, 0, 0, 1], COUNT=8, ROUNDS=1` | `[0, 1, 0, 0, 1, 0, 1, 0]` |
| `DATA=[0, 1, 0, 1, 1, 1, 0], COUNT=6, ROUNDS=8` | `[1, 0, 1, 0, 0, 1]` |
| `DATA=[0, 1, 0, 0, 0, 1, 0, 0, 0, 1, 1, 0], COUNT=12, ROUNDS=9` | `[0, 1, 0, 1, 1, 1, 0, 1, 0, 0, 0, 0]` |
| `DATA=[1, 1, 1, 0, 0, 0, 1], COUNT=6, ROUNDS=2` | `[0, 0, 1, 1, 1, 0]` |
| `DATA=[1, 1, 1, 0, 0, 0, 1, 0, 1], COUNT=7, ROUNDS=5` | `[1, 1, 1, 0, 1, 1, 1]` |
| `DATA=[0, 1, 0, 1, 1, 1, 1, 1, 1, 1], COUNT=9, ROUNDS=3` | `[1, 1, 1, 0, 0, 1, 1, 0, 1]` |
| `DATA=[0, 1, 1, 0, 0, 1, 0], COUNT=7, ROUNDS=5` | `[0, 1, 0, 0, 0, 1, 0]` |

```cobol
       01 WS-I PIC 99.
       01 WS-K PIC 99.
       01 WS-OLD-TABLE.
           05 WS-OLD PIC 9 OCCURS 14 TIMES.

       PROCEDURE DIVISION USING LINKED-ITEMS.
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 12
               MOVE 0 TO RESULT(WS-I)
               IF WS-I <= L-COUNT
                   MOVE L-DATA(WS-I) TO RESULT(WS-I)
               END-IF
           END-PERFORM
           PERFORM VARYING WS-K FROM 1 BY 1 UNTIL WS-K > L-ROUNDS
               MOVE 0 TO WS-OLD(1) WS-OLD(L-COUNT + 2)
               PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
                   MOVE RESULT(WS-I) TO WS-OLD(WS-I + 1)
               END-PERFORM
               PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
                   IF WS-OLD(WS-I) = WS-OLD(WS-I + 2)
                       MOVE 0 TO RESULT(WS-I)
                   ELSE
                       MOVE 1 TO RESULT(WS-I)
                   END-IF
               END-PERFORM
           END-PERFORM
           GOBACK.

       END PROGRAM FT3-XOR-ROW.
```

Closest known tasks:

- FT3-LIFE-GRID (this test): CELLS holds a grid with 3 rows and 4 columns of zeros and ones, row by row. The neighbours of a cell are the up to eight cells that touch it by a side or a corner. In each round all cells change at the same time. A cell becomes 1 if exactly three neighbours were 1, or if it was 1 and exactly two neighbours were 1. Otherwise it becomes 0. Return the grid after ROUNDS rounds (0..9).
- FNL-RING-PEAKS (final test v2): Count the indices whose value is strictly greater than both immediate neighbours in a circle. The first and last of the first L-COUNT values are neighbours. Return zero when L-COUNT is less than 3. Equal neighbours prevent a strict peak.
- FT3-DIGIT-ROUNDS (this test): Start with NUMBER, written without leading zeros. In each round, replace the number with the product of its decimal digits. Stop when it has a single digit. Return the number of rounds. A number that starts with one digit needs zero rounds.
