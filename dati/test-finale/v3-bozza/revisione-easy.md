# Final test V3 draft: easy tasks

For each task, check that the description is clear, that the expected results follow from it, and that it does not repeat a task you know.

## FT3-BREAK-MINUTES

conditional, trained kind of logic

A shift runs from START to FINISH, given in minutes after midnight (0..1439), with FINISH at least START. Return the paid minutes. A shift longer than 360 minutes loses 30 unpaid minutes. A shift longer than 540 minutes loses 45 minutes instead.

| Inputs | Expected |
|---|---|
| `START=0, FINISH=360` | `360` |
| `START=0, FINISH=361` | `331` |
| `START=60, FINISH=600` | `510` |
| `START=60, FINISH=601` | `496` |
| `START=5, FINISH=5` | `0` |
| `START=276, FINISH=780` | `474` |
| `START=422, FINISH=920` | `468` |
| `START=339, FINISH=545` | `206` |
| `START=634, FINISH=823` | `189` |
| `START=81, FINISH=157` | `76` |
| `START=601, FINISH=1255` | `609` |
| `START=223, FINISH=381` | `158` |

```cobol
       PROCEDURE DIVISION USING LINKED-ITEMS.
           COMPUTE RESULT = L-FINISH - L-START
           EVALUATE TRUE
               WHEN RESULT > 540
                   SUBTRACT 45 FROM RESULT
               WHEN RESULT > 360
                   SUBTRACT 30 FROM RESULT
           END-EVALUATE
           GOBACK.

       END PROGRAM FT3-BREAK-MINUTES.
```

Closest known tasks:

- FT3-CLOCK-LABEL (this test): A clock shows MINUTES minutes after midnight (0..1439). Move it by SHIFT minutes, which can be negative, wrapping at midnight. Return the new time as HH:MM on a 24-hour clock with two digits in both parts.
- TOTAL-MINUTES (corpus): Return the total minutes from hours and minutes.
- MIN-TO-SEC (corpus): Convert minutes to seconds.

## FT3-PARKING-BLOCKS

conditional, trained kind of logic

The first 15 minutes of parking are free. After that, every started block of 20 minutes costs RATE. Return the cost of parking for MINUTES. MINUTES is in 0..999.

| Inputs | Expected |
|---|---|
| `MINUTES=15, RATE=4` | `0` |
| `MINUTES=16, RATE=4` | `4` |
| `MINUTES=35, RATE=5` | `5` |
| `MINUTES=36, RATE=5` | `10` |
| `MINUTES=999, RATE=99` | `4950` |
| `MINUTES=113, RATE=18` | `90` |
| `MINUTES=257, RATE=17` | `221` |
| `MINUTES=279, RATE=4` | `56` |
| `MINUTES=244, RATE=23` | `276` |
| `MINUTES=25, RATE=3` | `3` |
| `MINUTES=342, RATE=28` | `476` |
| `MINUTES=333, RATE=6` | `96` |

```cobol
       01 WS-BLOCKS PIC 9(4).

       PROCEDURE DIVISION USING LINKED-ITEMS.
           MOVE 0 TO RESULT
           IF L-MINUTES > 15
               COMPUTE WS-BLOCKS = (L-MINUTES + 4) / 20
               COMPUTE RESULT = WS-BLOCKS * L-RATE
           END-IF
           GOBACK.

       END PROGRAM FT3-PARKING-BLOCKS.
```

Closest known tasks:

- TOTAL-MINUTES (corpus): Return the total minutes from hours and minutes.
- MIN-TO-SEC (corpus): Convert minutes to seconds.
- HOURS-TO-MIN (corpus): Convert hours to minutes.

## FT3-SNAKE-SEAT

conditional, trained kind of logic

Seats are numbered from 1 with WIDTH seats in each row. Rows are also numbered from 1. Odd rows are numbered from left to right and even rows from right to left. Return the column of seat SEAT, counted from 1 at the left.

| Inputs | Expected |
|---|---|
| `SEAT=6, WIDTH=6` | `6` |
| `SEAT=7, WIDTH=6` | `6` |
| `SEAT=12, WIDTH=6` | `1` |
| `SEAT=13, WIDTH=7` | `2` |
| `SEAT=5, WIDTH=1` | `1` |
| `SEAT=25, WIDTH=13` | `2` |
| `SEAT=12, WIDTH=4` | `4` |
| `SEAT=185, WIDTH=6` | `5` |
| `SEAT=131, WIDTH=18` | `14` |
| `SEAT=185, WIDTH=12` | `8` |
| `SEAT=77, WIDTH=5` | `4` |
| `SEAT=159, WIDTH=11` | `5` |

```cobol
       01 WS-N PIC 9(3).
       01 WS-ROW-NO PIC 9(3).
       01 WS-OFFSET PIC 9(3).

       PROCEDURE DIVISION USING LINKED-ITEMS.
           COMPUTE WS-N = L-SEAT - 1
           DIVIDE WS-N BY L-WIDTH GIVING WS-ROW-NO REMAINDER WS-OFFSET
           IF FUNCTION MOD(WS-ROW-NO, 2) = 0
               COMPUTE RESULT = WS-OFFSET + 1
           ELSE
               COMPUTE RESULT = L-WIDTH - WS-OFFSET
           END-IF
           GOBACK.

       END PROGRAM FT3-SNAKE-SEAT.
```

Closest known tasks:

- FT3-PEAK-CELLS (this test): CELLS holds a grid with 3 rows and 4 columns, row by row. A cell is a peak if it is strictly greater than every cell that shares a side with it. Return the sum of the values of all peaks, or zero if there are none.
- FT3-BOUNCE-SUM (this test): CELLS holds a grid with 3 rows and 4 columns, row by row. A ball starts on the top left cell and moves diagonally, one row down and one column to the right at each step. When the next step would leave the grid at the top or bottom, the ball first reverses its row direction. When it would leave at the left or right, it first reverses its column direction. Both can happen at once. Return the sum of the values of the first COUNT cells the ball stands on, including the start. Count a cell again each time the ball comes back to it. COUNT is in 0..40.
- FT3-LARGEST-PATCH (this test): CELLS holds a grid with 3 rows and 4 columns, row by row. Its values are in 1..9. A patch is a group of cells with the same value in which every cell can be reached from every other one by steps between cells that share a side. Find the patch with the most cells and, on a tie, the one with the larger value. Return 100 times its number of cells plus its value.

## FT3-COMFORT-GAP

conditional, trained kind of logic

The comfort band runs from TARGET minus BAND through TARGET plus BAND. Return the smallest change in degrees that brings TEMP inside the band. Cooling is a negative change. Return zero if TEMP is already inside.

| Inputs | Expected |
|---|---|
| `TEMP=18, TARGET=20, BAND=2` | `0` |
| `TEMP=17, TARGET=20, BAND=2` | `1` |
| `TEMP=22, TARGET=20, BAND=2` | `0` |
| `TEMP=24, TARGET=20, BAND=2` | `-2` |
| `TEMP=-5, TARGET=-9, BAND=0` | `-4` |
| `TEMP=19, TARGET=20, BAND=2` | `0` |
| `TEMP=15, TARGET=10, BAND=0` | `-5` |
| `TEMP=39, TARGET=7, BAND=4` | `-28` |
| `TEMP=-15, TARGET=25, BAND=0` | `40` |
| `TEMP=33, TARGET=15, BAND=0` | `-18` |
| `TEMP=10, TARGET=19, BAND=3` | `6` |
| `TEMP=-13, TARGET=27, BAND=4` | `36` |

```cobol
       PROCEDURE DIVISION USING LINKED-ITEMS.
           EVALUATE TRUE
               WHEN L-TEMP < L-TARGET - L-BAND
                   COMPUTE RESULT = L-TARGET - L-BAND - L-TEMP
               WHEN L-TEMP > L-TARGET + L-BAND
                   COMPUTE RESULT = L-TARGET + L-BAND - L-TEMP
               WHEN OTHER
                   MOVE 0 TO RESULT
           END-EVALUATE
           GOBACK.

       END PROGRAM FT3-COMFORT-GAP.
```

Closest known tasks:

- DEC-CHANGE-012 (training v2): Change: 99.99 - 75.0.
- DEC-CHANGE-016 (training v2): Change: 90.0 - 60.0.
- DEC-CHANGE-007 (training v2): Change: 80.0 - 45.5.

## FT3-CUBES-IN-BOX

straight-line, trained kind of logic

A box measures LONG by WIDE by HIGH. Return how many whole cubes with side EDGE fit inside it when every cube is aligned with the box. All measures are positive integers.

| Inputs | Expected |
|---|---|
| `LONG=5, WIDE=9, HIGH=9, EDGE=6` | `0` |
| `LONG=6, WIDE=6, HIGH=6, EDGE=6` | `1` |
| `LONG=11, WIDE=11, HIGH=11, EDGE=4` | `8` |
| `LONG=999, WIDE=999, HIGH=999, EDGE=1` | `997002999` |
| `LONG=47, WIDE=45, HIGH=53, EDGE=7` | `252` |
| `LONG=78, WIDE=40, HIGH=37, EDGE=2` | `14040` |
| `LONG=53, WIDE=66, HIGH=20, EDGE=6` | `264` |
| `LONG=68, WIDE=62, HIGH=60, EDGE=7` | `576` |
| `LONG=51, WIDE=88, HIGH=80, EDGE=7` | `924` |
| `LONG=64, WIDE=63, HIGH=85, EDGE=8` | `560` |
| `LONG=89, WIDE=73, HIGH=44, EDGE=2` | `34848` |
| `LONG=85, WIDE=74, HIGH=68, EDGE=2` | `52836` |

```cobol
       01 WS-A PIC 9(3).
       01 WS-B PIC 9(3).
       01 WS-C PIC 9(3).

       PROCEDURE DIVISION USING LINKED-ITEMS.
           DIVIDE L-LONG BY L-EDGE GIVING WS-A
           DIVIDE L-WIDE BY L-EDGE GIVING WS-B
           DIVIDE L-HIGH BY L-EDGE GIVING WS-C
           COMPUTE RESULT = WS-A * WS-B * WS-C
           GOBACK.

       END PROGRAM FT3-CUBES-IN-BOX.
```

Closest known tasks:

- CUBE (corpus): Return the cube of an integer.
- COUNT-POSITIVE (corpus): Return how many of the first count values are strictly positive.
- COUNT-ZEROS (corpus): Return how many of the first count values are zero.

## FT3-SPLIT-BILL

conditional, trained kind of logic

PEOPLE friends share a bill of TOTAL cents as evenly as possible. The cents left over after an equal split are paid one each by the first friends in order. Return the cents paid by friend number WHO, where WHO is in 1..PEOPLE.

| Inputs | Expected |
|---|---|
| `TOTAL=0, PEOPLE=3, WHO=1` | `0` |
| `TOTAL=100, PEOPLE=3, WHO=1` | `34` |
| `TOTAL=101, PEOPLE=3, WHO=2` | `34` |
| `TOTAL=101, PEOPLE=3, WHO=3` | `33` |
| `TOTAL=7, PEOPLE=1, WHO=1` | `7` |
| `TOTAL=2, PEOPLE=9, WHO=2` | `1` |
| `TOTAL=2639, PEOPLE=10, WHO=2` | `264` |
| `TOTAL=6638, PEOPLE=10, WHO=2` | `664` |
| `TOTAL=19523, PEOPLE=11, WHO=8` | `1775` |
| `TOTAL=12267, PEOPLE=8, WHO=2` | `1534` |
| `TOTAL=6597, PEOPLE=11, WHO=10` | `599` |
| `TOTAL=13315, PEOPLE=4, WHO=3` | `3329` |

```cobol
       01 WS-EXTRA PIC 99.

       PROCEDURE DIVISION USING LINKED-ITEMS.
           DIVIDE L-TOTAL BY L-PEOPLE GIVING RESULT REMAINDER WS-EXTRA
           IF L-WHO <= WS-EXTRA
               ADD 1 TO RESULT
           END-IF
           GOBACK.

       END PROGRAM FT3-SPLIT-BILL.
```

Closest known tasks:

- FT3-FRIEND-GROUPS (this test): There are PEOPLE people (1..12), numbered from 1. For each I in 1..COUNT, persons FIRSTS(I) and SECONDS(I) are friends. COUNT is in 0..12. Two people belong to the same group if a chain of friendships connects them, and a person without friends is a group of one. Return 100 times the number of groups plus the size of the largest group.
- FT3-CANOE-PAIRS (this test): The first COUNT entries (0..12) are the weights of people, in nondecreasing order. Each canoe carries one or two people with a total weight of at most LIMIT. Nobody weighs more than LIMIT. Return the smallest number of canoes that carries everyone.
- ALTERNATING-SUM (corpus): Return v1 - v2 + v3 - v4 ... over the first count values.

## FT3-LIFT-SECONDS

conditional, trained kind of logic

A lift waits at floor HERE. It travels to floor PICKUP, then to floor DEST. Each floor travelled takes 3 seconds. The stop at PICKUP adds 8 seconds and the stop at DEST adds 5. Return the total time in seconds. If PICKUP equals DEST, the call is cancelled and the answer is zero. Floors below ground are negative.

| Inputs | Expected |
|---|---|
| `HERE=4, PICKUP=7, DEST=7` | `0` |
| `HERE=0, PICKUP=0, DEST=1` | `16` |
| `HERE=-2, PICKUP=5, DEST=-1` | `52` |
| `HERE=9, PICKUP=2, DEST=0` | `40` |
| `HERE=8, PICKUP=20, DEST=-1` | `112` |
| `HERE=9, PICKUP=2, DEST=20` | `88` |
| `HERE=15, PICKUP=11, DEST=6` | `40` |
| `HERE=-2, PICKUP=-3, DEST=8` | `49` |
| `HERE=6, PICKUP=12, DEST=13` | `34` |
| `HERE=4, PICKUP=14, DEST=-2` | `91` |
| `HERE=14, PICKUP=1, DEST=0` | `55` |
| `HERE=12, PICKUP=4, DEST=20` | `85` |

```cobol
       PROCEDURE DIVISION USING LINKED-ITEMS.
           MOVE 0 TO RESULT
           IF L-PICKUP NOT = L-DEST
               COMPUTE RESULT = 13
                   + 3 * FUNCTION ABS(L-HERE - L-PICKUP)
                   + 3 * FUNCTION ABS(L-PICKUP - L-DEST)
           END-IF
           GOBACK.

       END PROGRAM FT3-LIFT-SECONDS.
```

Closest known tasks:

- HMS-TO-SEC (corpus): Convert hours, minutes, seconds to total seconds.
- MIN-TO-SEC (corpus): Convert minutes to seconds.
- SECONDS-TO-DAYS (corpus): Convert a whole number of seconds to days (integer).

## FT3-LIBRARY-FINE

conditional, trained kind of logic

A book is returned DAYS days late. If MEMBER is 1 the first 3 late days are free. If MEMBER is 0 every late day counts. Each counted day costs 25 cents, but the fine never exceeds PRICE, the price of the book in cents. Return the fine.

| Inputs | Expected |
|---|---|
| `DAYS=3, MEMBER=1, PRICE=900` | `0` |
| `DAYS=4, MEMBER=1, PRICE=900` | `25` |
| `DAYS=3, MEMBER=0, PRICE=900` | `75` |
| `DAYS=40, MEMBER=0, PRICE=1000` | `1000` |
| `DAYS=40, MEMBER=1, PRICE=924` | `924` |
| `DAYS=52, MEMBER=0, PRICE=1508` | `1300` |
| `DAYS=75, MEMBER=0, PRICE=1505` | `1505` |
| `DAYS=32, MEMBER=0, PRICE=1369` | `800` |
| `DAYS=31, MEMBER=1, PRICE=670` | `670` |
| `DAYS=42, MEMBER=1, PRICE=1341` | `975` |
| `DAYS=59, MEMBER=1, PRICE=1439` | `1400` |
| `DAYS=6, MEMBER=1, PRICE=632` | `75` |

```cobol
       01 WS-COUNTED PIC S9(3).

       PROCEDURE DIVISION USING LINKED-ITEMS.
           MOVE L-DAYS TO WS-COUNTED
           IF L-MEMBER = 1
               COMPUTE WS-COUNTED = FUNCTION MAX(0, L-DAYS - 3)
           END-IF
           COMPUTE RESULT = FUNCTION MIN(L-PRICE, WS-COUNTED * 25)
           GOBACK.

       END PROGRAM FT3-LIBRARY-FINE.
```

Closest known tasks:

- DAYS-TO-HOURS (corpus): Convert days to hours.
- DAYS-IN-MONTH (corpus): Return the number of days in a given month of a given year.
- WEEKS-TO-DAYS (corpus): Convert weeks to days.

## FT3-CLOCK-HANDS

conditional, trained kind of logic

An analogue clock shows HOUR (0..23) and MINUTE (0..59). The hour hand moves continuously between the hours. Return twice the smaller angle between the two hands, in degrees, so the answer is always a whole number.

| Inputs | Expected |
|---|---|
| `HOUR=12, MINUTE=0` | `0` |
| `HOUR=6, MINUTE=0` | `360` |
| `HOUR=0, MINUTE=59` | `71` |
| `HOUR=15, MINUTE=0` | `180` |
| `HOUR=21, MINUTE=1` | `191` |
| `HOUR=10, MINUTE=11` | `241` |
| `HOUR=3, MINUTE=19` | `29` |
| `HOUR=8, MINUTE=34` | `106` |
| `HOUR=0, MINUTE=42` | `258` |
| `HOUR=6, MINUTE=54` | `234` |
| `HOUR=16, MINUTE=26` | `46` |
| `HOUR=16, MINUTE=43` | `233` |

```cobol
       01 WS-GAP PIC S9(4).

       PROCEDURE DIVISION USING LINKED-ITEMS.
           COMPUTE WS-GAP = 60 * FUNCTION MOD(L-HOUR, 12)
               - 11 * L-MINUTE
           COMPUTE WS-GAP = FUNCTION ABS(WS-GAP)
           IF WS-GAP > 360
               COMPUTE WS-GAP = 720 - WS-GAP
           END-IF
           MOVE WS-GAP TO RESULT
           GOBACK.

       END PROGRAM FT3-CLOCK-HANDS.
```

Closest known tasks:

- FT3-TWELVE-HOUR (this test): Convert a time given as HOUR (0..23) and MINUTE (0..59) to a 12-hour clock. Return the hour without a leading zero, a colon, two digits for the minutes, one space and AM or PM. Midnight is 12:00 AM and noon is 12:00 PM.
- FT3-CLOCK-LABEL (this test): A clock shows MINUTES minutes after midnight (0..1439). Move it by SHIFT minutes, which can be negative, wrapping at midnight. Return the new time as HH:MM on a 24-hour clock with two digits in both parts.
- FT3-ANGLE-PACK (this test): SECONDS is an angle in seconds of arc, in 0..999999. Split it into degrees, minutes and seconds, with 60 minutes in a degree and 60 seconds in a minute. Return one number whose last two digits are the seconds, the two digits before them the minutes, and the leading digits the degrees.

## FT3-PRICE-NINE

straight-line, trained kind of logic

A shop only uses prices that end in the digit 9. Return the smallest such price that is at least PRICE. PRICE is in 0..99999.

| Inputs | Expected |
|---|---|
| `PRICE=0` | `9` |
| `PRICE=9` | `9` |
| `PRICE=10` | `19` |
| `PRICE=119` | `119` |
| `PRICE=99999` | `99999` |
| `PRICE=1514` | `1519` |
| `PRICE=4030` | `4039` |
| `PRICE=109` | `109` |
| `PRICE=3894` | `3899` |
| `PRICE=1742` | `1749` |
| `PRICE=1634` | `1639` |
| `PRICE=4323` | `4329` |

```cobol
       01 WS-TENS PIC 9(5).

       PROCEDURE DIVISION USING LINKED-ITEMS.
           DIVIDE L-PRICE BY 10 GIVING WS-TENS
           COMPUTE RESULT = WS-TENS * 10 + 9
           GOBACK.

       END PROGRAM FT3-PRICE-NINE.
```

Closest known tasks:

- MIN-DIGIT-1 (corpus): Return the smallest digit in n.
- MIN-DIGIT (corpus): Return the smallest decimal digit of n.
- UNIT-PRICE (corpus): Return the price of a single unit from a total and a quantity.

## FT3-QUADRANT-CODE

conditional, trained kind of logic

Return the quadrant of the point X, Y. Quadrant 1 has both coordinates positive, and the numbering continues counterclockwise through 4. Return zero if the point lies on an axis.

| Inputs | Expected |
|---|---|
| `X=0, Y=5` | `0` |
| `X=-5, Y=0` | `0` |
| `X=1, Y=1` | `1` |
| `X=-1, Y=1` | `2` |
| `X=-1, Y=-1` | `3` |
| `X=1, Y=-1` | `4` |
| `X=-1, Y=26` | `2` |
| `X=47, Y=-31` | `4` |
| `X=18, Y=22` | `1` |
| `X=-28, Y=-47` | `3` |
| `X=-47, Y=-4` | `3` |
| `X=30, Y=-15` | `4` |

```cobol
       PROCEDURE DIVISION USING LINKED-ITEMS.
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
           GOBACK.

       END PROGRAM FT3-QUADRANT-CODE.
```

Closest known tasks:

- DISTANCE-3D (corpus): Return the distance of a 3D point from the origin.
- NEEDS-REORDER (corpus): Return 1 if on-hand stock is below the reorder point, else 0.
- FT3-TURN-TO-BEARING (this test): A boat has heading HEADING and must turn to bearing TARGET. Both are whole degrees in 0..359. Return the smallest turn in degrees. A clockwise turn, toward higher bearings, is positive and a counterclockwise turn is negative. Return 180 for a half turn.

## FT3-PAGE-FILL

conditional, trained kind of logic

TOTAL records are printed on pages of SIZE records each. Return the number of records on page PAGE, counted from 1. Return zero if there is no such page. SIZE and PAGE are positive.

| Inputs | Expected |
|---|---|
| `TOTAL=20, SIZE=10, PAGE=2` | `10` |
| `TOTAL=20, SIZE=10, PAGE=3` | `0` |
| `TOTAL=21, SIZE=10, PAGE=3` | `1` |
| `TOTAL=0, SIZE=5, PAGE=1` | `0` |
| `TOTAL=99, SIZE=25, PAGE=1` | `25` |
| `TOTAL=67, SIZE=17, PAGE=4` | `16` |
| `TOTAL=209, SIZE=15, PAGE=13` | `15` |
| `TOTAL=286, SIZE=36, PAGE=7` | `36` |
| `TOTAL=142, SIZE=16, PAGE=9` | `14` |
| `TOTAL=82, SIZE=37, PAGE=3` | `8` |
| `TOTAL=291, SIZE=8, PAGE=37` | `3` |
| `TOTAL=215, SIZE=22, PAGE=10` | `17` |

```cobol
       01 WS-LEFT-OVER PIC S9(6).

       PROCEDURE DIVISION USING LINKED-ITEMS.
           COMPUTE WS-LEFT-OVER = L-TOTAL - (L-PAGE - 1) * L-SIZE
           EVALUATE TRUE
               WHEN WS-LEFT-OVER <= 0
                   MOVE 0 TO RESULT
               WHEN WS-LEFT-OVER > L-SIZE
                   MOVE L-SIZE TO RESULT
               WHEN OTHER
                   MOVE WS-LEFT-OVER TO RESULT
           END-EVALUATE
           GOBACK.

       END PROGRAM FT3-PAGE-FILL.
```

Closest known tasks:

- FT3-RECENT-PAGES (this test): A memory with SLOTS places (1..6) starts empty. Read the first COUNT page numbers (0..12) in order. If a page is in the memory, it is a hit. Otherwise it is a miss and the page is stored. If the memory is full, the new page replaces the page whose latest use, as a hit or a miss, is longest ago. Return the number of misses.
- FNL-DUAL-PRINTERS (final test v2): Two printers start at time zero. The first finishes a page every A minutes and the second every B minutes. Both intervals are positive. Return the first integer minute at which their total finished pages reach GOAL. A goal of zero is reached at time zero.
- DEC-QTY-013 (training v2): Total: 9 × 11.11.

## FT3-DIAL-TURN

straight-line, trained kind of logic

A dial has SIZE positions numbered from 0 through SIZE minus 1. It points at position AT. Turn it by CLICKS positions. Positive clicks go to higher numbers and negative clicks to lower ones, and the dial wraps around in both directions. Return its new position.

| Inputs | Expected |
|---|---|
| `SIZE=10, AT=9, CLICKS=1` | `0` |
| `SIZE=10, AT=0, CLICKS=-1` | `9` |
| `SIZE=12, AT=5, CLICKS=24` | `5` |
| `SIZE=12, AT=5, CLICKS=-29` | `0` |
| `SIZE=1, AT=0, CLICKS=7` | `0` |
| `SIZE=58, AT=29, CLICKS=-263` | `56` |
| `SIZE=10, AT=1, CLICKS=206` | `7` |
| `SIZE=60, AT=20, CLICKS=52` | `12` |
| `SIZE=50, AT=36, CLICKS=25` | `11` |
| `SIZE=51, AT=22, CLICKS=-35` | `38` |
| `SIZE=12, AT=2, CLICKS=-63` | `11` |
| `SIZE=25, AT=3, CLICKS=-2` | `1` |

```cobol
       PROCEDURE DIVISION USING LINKED-ITEMS.
           COMPUTE RESULT = FUNCTION MOD(L-AT + L-CLICKS, L-SIZE)
           GOBACK.

       END PROGRAM FT3-DIAL-TURN.
```

Closest known tasks:

- FT3-TURN-TO-BEARING (this test): A boat has heading HEADING and must turn to bearing TARGET. Both are whole degrees in 0..359. Return the smallest turn in degrees. A clockwise turn, toward higher bearings, is positive and a counterclockwise turn is negative. Return 180 for a half turn.
- CTR-VOWEL (corpus): Insert '*' around each vowel.
- SUM-EVEN-UPTO (corpus): Return the sum of the even numbers from 1 to n.

## FT3-COUPON-CHOICE

conditional, trained kind of logic

A customer can use one of two coupons on PRICE, in cents. The first takes CUT cents off, but the price never drops below zero. The second takes PERCENT percent off, with that discount rounded down to a whole cent. Return the lower final price.

| Inputs | Expected |
|---|---|
| `PRICE=300, CUT=500, PERCENT=10` | `0` |
| `PRICE=999, CUT=0, PERCENT=15` | `850` |
| `PRICE=999, CUT=149, PERCENT=15` | `850` |
| `PRICE=2000, CUT=300, PERCENT=15` | `1700` |
| `PRICE=0, CUT=0, PERCENT=50` | `0` |
| `PRICE=1295, CUT=334, PERCENT=12` | `961` |
| `PRICE=4238, CUT=926, PERCENT=31` | `2925` |
| `PRICE=2978, CUT=703, PERCENT=25` | `2234` |
| `PRICE=4906, CUT=1009, PERCENT=0` | `3897` |
| `PRICE=7471, CUT=2055, PERCENT=17` | `5416` |
| `PRICE=6933, CUT=299, PERCENT=4` | `6634` |
| `PRICE=1443, CUT=81, PERCENT=21` | `1140` |

```cobol
       01 WS-FIRST-WAY PIC S9(6).
       01 WS-SECOND-WAY PIC S9(6).

       PROCEDURE DIVISION USING LINKED-ITEMS.
           COMPUTE WS-FIRST-WAY = FUNCTION MAX(0, L-PRICE - L-CUT)
           COMPUTE WS-SECOND-WAY = L-PRICE * L-PERCENT / 100
           COMPUTE WS-SECOND-WAY = L-PRICE - WS-SECOND-WAY
           IF WS-FIRST-WAY < WS-SECOND-WAY
               MOVE WS-FIRST-WAY TO RESULT
           ELSE
               MOVE WS-SECOND-WAY TO RESULT
           END-IF
           GOBACK.

       END PROGRAM FT3-COUPON-CHOICE.
```

Closest known tasks:

- MATRIX-IS-DIAGONAL (corpus): Return 1 if all off-diagonal cells of an n x n matrix are zero.
- DEC-PCT-001 (training v2): Apply percentage discount to price.
- FNL-HYSTERESIS (final test v2): An alarm starts off. A reading at or above L-HIGH turns it on, and a reading at or below L-LOW turns it off. Intermediate readings preserve the state. Count off-to-on transitions among the first L-COUNT readings (0 to 12). L-LOW is strictly lower than L-HIGH.

## FT3-KEEL-MARGIN

conditional, trained kind of logic

A harbour is CHART decimetres deep on the chart. The tide adds the signed amount TIDE. A ship needs DRAFT decimetres of water. The clearance is the real depth minus DRAFT. Return the clearance minus MARGIN if the clearance is at least MARGIN. Otherwise return -1 if the clearance is zero or more, and -2 if it is negative.

| Inputs | Expected |
|---|---|
| `CHART=80, TIDE=5, DRAFT=75, MARGIN=10` | `0` |
| `CHART=80, TIDE=4, DRAFT=75, MARGIN=10` | `-1` |
| `CHART=80, TIDE=-5, DRAFT=75, MARGIN=10` | `-1` |
| `CHART=80, TIDE=-6, DRAFT=75, MARGIN=10` | `-2` |
| `CHART=118, TIDE=18, DRAFT=63, MARGIN=8` | `65` |
| `CHART=107, TIDE=0, DRAFT=46, MARGIN=3` | `58` |
| `CHART=124, TIDE=12, DRAFT=42, MARGIN=19` | `75` |
| `CHART=67, TIDE=8, DRAFT=79, MARGIN=9` | `-2` |
| `CHART=127, TIDE=14, DRAFT=31, MARGIN=6` | `104` |
| `CHART=109, TIDE=13, DRAFT=53, MARGIN=3` | `66` |
| `CHART=98, TIDE=11, DRAFT=64, MARGIN=12` | `33` |
| `CHART=116, TIDE=-16, DRAFT=35, MARGIN=16` | `49` |

```cobol
       01 WS-CLEAR PIC S9(4).

       PROCEDURE DIVISION USING LINKED-ITEMS.
           COMPUTE WS-CLEAR = L-CHART + L-TIDE - L-DRAFT
           EVALUATE TRUE
               WHEN WS-CLEAR >= L-MARGIN
                   COMPUTE RESULT = WS-CLEAR - L-MARGIN
               WHEN WS-CLEAR >= 0
                   MOVE -1 TO RESULT
               WHEN OTHER
                   MOVE -2 TO RESULT
           END-EVALUATE
           GOBACK.

       END PROGRAM FT3-KEEL-MARGIN.
```

Closest known tasks:

- PROFIT-MARGIN (corpus): Return the profit margin as a percentage of revenue.
- ARRAY-SUM-FLOAT (corpus): Return the sum of the first count real values.
- ARRAY-MAX-FLOAT (corpus): Return the largest of the first count real values.

## FT3-PLATE-SWAP

straight-line, trained kind of logic

A licence plate has three letters, a hyphen and four digits, such as ABC-1234. Return the four digits, then a hyphen, then the three letters in reverse order.

| Inputs | Expected |
|---|---|
| `PLATE="AAB-0000"` | `"0000-BAA"` |
| `PLATE="YYW-7369"` | `"7369-WYY"` |
| `PLATE="YXK-4925"` | `"4925-KXY"` |
| `PLATE="VHC-2111"` | `"2111-CHV"` |
| `PLATE="BEW-5593"` | `"5593-WEB"` |
| `PLATE="VWE-4244"` | `"4244-EWV"` |
| `PLATE="ZDS-5707"` | `"5707-SDZ"` |
| `PLATE="SSB-6912"` | `"6912-BSS"` |
| `PLATE="KAD-6802"` | `"6802-DAK"` |
| `PLATE="BEN-6504"` | `"6504-NEB"` |
| `PLATE="EUK-5058"` | `"5058-KUE"` |
| `PLATE="AXJ-0382"` | `"0382-JXA"` |

```cobol
       PROCEDURE DIVISION USING LINKED-ITEMS.
           MOVE L-PLATE(5:4) TO RESULT(1:4)
           MOVE "-" TO RESULT(5:1)
           MOVE L-PLATE(3:1) TO RESULT(6:1)
           MOVE L-PLATE(2:1) TO RESULT(7:1)
           MOVE L-PLATE(1:1) TO RESULT(8:1)
           GOBACK.

       END PROGRAM FT3-PLATE-SWAP.
```

Closest known tasks:

- MAX-THREE (corpus): Return the largest of three integers.
- FNL-PAIRED-SYMBOL-ID (final test v2): Return 1 if TEXT has the structure AADD-AA. Each A is an uppercase ASCII letter and each D a decimal digit. After the hyphen, the two letters must repeat the starting pair in reverse order. Only the seven supplied characters are examined.
- DIGIT-SUM-1 (corpus): Return the sum of digits of n.

## FT3-SHORT-REFERENCE

straight-line, trained kind of logic

An account code has ten characters. Return a short reference made of the character #, the last four characters of the code, a slash and the first two characters of the code.

| Inputs | Expected |
|---|---|
| `ACCOUNT="676MX605AP"` | `"#05AP/67"` |
| `ACCOUNT="2MXCB02B7G"` | `"#2B7G/2M"` |
| `ACCOUNT="B1841H8AG3"` | `"#8AG3/B1"` |
| `ACCOUNT="XG2BEMDNPA"` | `"#DNPA/XG"` |
| `ACCOUNT="K17HA9A8A9"` | `"#A8A9/K1"` |
| `ACCOUNT="646TURUB1E"` | `"#UB1E/64"` |
| `ACCOUNT="NRTT0A8831"` | `"#8831/NR"` |
| `ACCOUNT="G45X29CN2C"` | `"#CN2C/G4"` |
| `ACCOUNT="4A93GD7K28"` | `"#7K28/4A"` |
| `ACCOUNT="16E7A5CT3F"` | `"#CT3F/16"` |
| `ACCOUNT="4UNG9TFK48"` | `"#FK48/4U"` |
| `ACCOUNT="646DB57EM4"` | `"#7EM4/64"` |

```cobol
       PROCEDURE DIVISION USING LINKED-ITEMS.
           MOVE "#" TO RESULT(1:1)
           MOVE L-ACCOUNT(7:4) TO RESULT(2:4)
           MOVE "/" TO RESULT(6:1)
           MOVE L-ACCOUNT(1:2) TO RESULT(7:2)
           GOBACK.

       END PROGRAM FT3-SHORT-REFERENCE.
```

Closest known tasks:

- CHAR-ORD (corpus): Return the ASCII code of a character.
- CHAR-FROM-CODE (corpus): Return the character with the given ASCII code.
- FIRST-N-CHARS (corpus): Return the first n characters of text.

## FT3-EXAM-RESULT

conditional, trained kind of logic

Return the outcome of an exam from MARK and ATTENDANCE, both in 0..100. A mark of at least 85 with attendance of at least 80 gives MERIT. Otherwise a mark of at least 60 with attendance of at least 70 gives PASS. Otherwise a mark of at least 40 gives RETAKE. Every other student gets FAIL.

| Inputs | Expected |
|---|---|
| `MARK=85, ATTENDANCE=80` | `"MERIT"` |
| `MARK=84, ATTENDANCE=80` | `"PASS"` |
| `MARK=85, ATTENDANCE=79` | `"PASS"` |
| `MARK=60, ATTENDANCE=70` | `"PASS"` |
| `MARK=59, ATTENDANCE=70` | `"RETAKE"` |
| `MARK=60, ATTENDANCE=69` | `"RETAKE"` |
| `MARK=40, ATTENDANCE=100` | `"RETAKE"` |
| `MARK=39, ATTENDANCE=100` | `"FAIL"` |
| `MARK=34, ATTENDANCE=100` | `"FAIL"` |
| `MARK=96, ATTENDANCE=92` | `"MERIT"` |
| `MARK=35, ATTENDANCE=50` | `"FAIL"` |
| `MARK=94, ATTENDANCE=90` | `"MERIT"` |

```cobol
       PROCEDURE DIVISION USING LINKED-ITEMS.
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
           GOBACK.

       END PROGRAM FT3-EXAM-RESULT.
```

Closest known tasks:

- PASS-FAIL (corpus): Return 1 if the score is a pass (>= 60), else 0.
- FT3-SMOOTHED-LEVEL (this test): A sensor gives the first COUNT readings (0..12), all zero or more. The level starts at the first reading. For every later reading, the new level is three times the old level plus the reading, divided by 4 and rounded down. Return the final level, or zero without readings.
- V32-0142 (training v3.3): Start at level zero. Read N events (0..12), each an integer from 0 to 99. TARGET and LIMIT are in 1..99, with LIMIT at least 2. If the event is at least LIMIT, add the event plus 2. Otherwise subtract the event and floor at zero. Stop immediately after the first event leaving the level at least TARGET, or after N events. Return the number of executed events.

## FT3-TRIP-FUEL

straight-line, trained kind of logic

A car drives KM kilometres and uses LITRES litres of fuel for every 100 kilometres. Fuel costs PRICE per litre. Return the cost of the trip. Round only the final cost, to the nearest cent, with half a cent rounded up.

| Inputs | Expected |
|---|---|
| `KM=0, LITRES=5.5, PRICE=1.8` | `"0.00"` |
| `KM=100, LITRES=5.0, PRICE=1.001` | `"5.01"` |
| `KM=1, LITRES=5.0, PRICE=1.9` | `"0.10"` |
| `KM=9999, LITRES=99.9, PRICE=9.999` | `"99880.02"` |
| `KM=751, LITRES=4.8, PRICE=1.429` | `"51.51"` |
| `KM=318, LITRES=10.0, PRICE=1.676` | `"53.30"` |
| `KM=875, LITRES=6.6, PRICE=1.344` | `"77.62"` |
| `KM=40, LITRES=4.6, PRICE=2.052` | `"3.78"` |
| `KM=671, LITRES=4.5, PRICE=1.434` | `"43.30"` |
| `KM=243, LITRES=5.0, PRICE=2.217` | `"26.94"` |
| `KM=31, LITRES=5.2, PRICE=2.258` | `"3.64"` |
| `KM=755, LITRES=10.0, PRICE=1.383` | `"104.42"` |

```cobol
       PROCEDURE DIVISION USING LINKED-ITEMS.
           COMPUTE RESULT ROUNDED = L-KM * L-LITRES * L-PRICE / 100
           GOBACK.

       END PROGRAM FT3-TRIP-FUEL.
```

Closest known tasks:

- FUEL-EFFICIENCY (corpus): Return distance travelled per unit of fuel.
- MS-TO-KMH (corpus): Convert metres per second to kilometres per hour.
- KMH-TO-MS (corpus): Convert kilometres per hour to metres per second.

## FT3-CURRENCY-DESK

conditional, trained kind of logic

Convert AMOUNT by multiplying it by RATE and round the product to the nearest cent, with half a cent rounded up. Then subtract a fee of 0.75. Return the money handed over, which is never below zero.

| Inputs | Expected |
|---|---|
| `AMOUNT=0.5, RATE=1.2` | `"0.00"` |
| `AMOUNT=0.75, RATE=1.0` | `"0.00"` |
| `AMOUNT=1.0, RATE=0.765` | `"0.02"` |
| `AMOUNT=10.0, RATE=1.0005` | `"9.26"` |
| `AMOUNT=191.68, RATE=1.156` | `"220.83"` |
| `AMOUNT=347.74, RATE=0.6292` | `"218.05"` |
| `AMOUNT=793.16, RATE=1.1379` | `"901.79"` |
| `AMOUNT=525.89, RATE=1.4333` | `"753.01"` |
| `AMOUNT=126.05, RATE=1.3679` | `"171.67"` |
| `AMOUNT=248.34, RATE=0.7014` | `"173.44"` |
| `AMOUNT=727.97, RATE=1.7584` | `"1279.31"` |
| `AMOUNT=150.94, RATE=1.5887` | `"239.05"` |

```cobol
       01 WS-CASH PIC S9(7)V99.

       PROCEDURE DIVISION USING LINKED-ITEMS.
           COMPUTE WS-CASH ROUNDED = L-AMOUNT * L-RATE
           SUBTRACT 0.75 FROM WS-CASH
           IF WS-CASH < 0
               MOVE 0 TO WS-CASH
           END-IF
           MOVE WS-CASH TO RESULT
           GOBACK.

       END PROGRAM FT3-CURRENCY-DESK.
```

Closest known tasks:

- V32-0199 (training v3.3): BASE and SECOND are amounts from 0.00 through 9999.99. COUNT is 0 through 99. RATE is basis points from 0 through 10000, with 10000 meaning 100 percent. To compute the charge, multiply BASE by COUNT and then by RATE. Round to the nearest cent, with half cents rounded upward. Return the rounded charge.
- V32-0167 (training v3.3): BASE and SECOND are amounts from 0.00 through 9999.99. COUNT is 0 through 99. RATE is basis points from 0 through 10000, with 10000 meaning 100 percent. To compute the charge, multiply the base amount by RATE. Round to the nearest cent, with half cents rounded upward. Return the rounded charge.
- V32-0200 (training v3.3): BASE and SECOND are amounts from 0.00 through 9999.99. COUNT is 0 through 99. RATE is basis points from 0 through 10000, with 10000 meaning 100 percent. To compute the charge, multiply BASE by COUNT and then by RATE. Round to the nearest cent, with ties going to the even cent. Return the rounded charge.

## FT3-NOTE-BREAKDOWN

straight-line, trained kind of logic

Pay AMOUNT with as few notes and coins as possible, using the values 50, 20, 5 and 1. Return how many of each value are used, in that order, in the four entries of RESULT. AMOUNT is in 0..9999.

| Inputs | Expected |
|---|---|
| `AMOUNT=0` | `[0, 0, 0, 0]` |
| `AMOUNT=49` | `[0, 2, 1, 4]` |
| `AMOUNT=50` | `[1, 0, 0, 0]` |
| `AMOUNT=74` | `[1, 1, 0, 4]` |
| `AMOUNT=9999` | `[199, 2, 1, 4]` |
| `AMOUNT=788` | `[15, 1, 3, 3]` |
| `AMOUNT=895` | `[17, 2, 1, 0]` |
| `AMOUNT=173` | `[3, 1, 0, 3]` |
| `AMOUNT=517` | `[10, 0, 3, 2]` |
| `AMOUNT=861` | `[17, 0, 2, 1]` |
| `AMOUNT=135` | `[2, 1, 3, 0]` |
| `AMOUNT=850` | `[17, 0, 0, 0]` |

```cobol
       01 WS-REST PIC 9(4).

       PROCEDURE DIVISION USING LINKED-ITEMS.
           DIVIDE L-AMOUNT BY 50 GIVING RESULT(1) REMAINDER WS-REST
           DIVIDE WS-REST BY 20 GIVING RESULT(2) REMAINDER WS-REST
           DIVIDE WS-REST BY 5 GIVING RESULT(3) REMAINDER RESULT(4)
           GOBACK.

       END PROGRAM FT3-NOTE-BREAKDOWN.
```

Closest known tasks:

- COUNT-ZEROS (corpus): Return how many of the first count values are zero.
- COUNT-EQUAL (corpus): Return how many of the first count values equal the first value.
- COUNT-EVEN (corpus): Return how many of the first count values are even.

## FT3-TURN-TO-BEARING

conditional, trained kind of logic

A boat has heading HEADING and must turn to bearing TARGET. Both are whole degrees in 0..359. Return the smallest turn in degrees. A clockwise turn, toward higher bearings, is positive and a counterclockwise turn is negative. Return 180 for a half turn.

| Inputs | Expected |
|---|---|
| `HEADING=10, TARGET=190` | `180` |
| `HEADING=190, TARGET=10` | `180` |
| `HEADING=10, TARGET=191` | `-179` |
| `HEADING=350, TARGET=10` | `20` |
| `HEADING=5, TARGET=355` | `-10` |
| `HEADING=7, TARGET=7` | `0` |
| `HEADING=5, TARGET=321` | `-44` |
| `HEADING=80, TARGET=177` | `97` |
| `HEADING=192, TARGET=148` | `-44` |
| `HEADING=207, TARGET=172` | `-35` |
| `HEADING=164, TARGET=70` | `-94` |
| `HEADING=317, TARGET=18` | `61` |

```cobol
       PROCEDURE DIVISION USING LINKED-ITEMS.
           COMPUTE RESULT = FUNCTION MOD(L-TARGET - L-HEADING, 360)
           IF RESULT > 180
               SUBTRACT 360 FROM RESULT
           END-IF
           GOBACK.

       END PROGRAM FT3-TURN-TO-BEARING.
```

Closest known tasks:

- RAD-TO-DEG (corpus): Convert radians to degrees.
- DEG-TO-RAD (corpus): Convert degrees to radians.
- FT3-DIAL-TURN (this test): A dial has SIZE positions numbered from 0 through SIZE minus 1. It points at position AT. Turn it by CLICKS positions. Positive clicks go to higher numbers and negative clicks to lower ones, and the dial wraps around in both directions. Return its new position.

## FT3-SALES-BONUS

conditional, trained kind of logic

A seller sold SOLD items against a goal of GOAL. Below the goal the bonus is zero. At the goal it is 100, plus 10 for every full group of 5 items above the goal. If STREAK is at least 3, the bonus is doubled. Return the bonus.

| Inputs | Expected |
|---|---|
| `SOLD=49, GOAL=50, STREAK=5` | `0` |
| `SOLD=50, GOAL=50, STREAK=2` | `100` |
| `SOLD=50, GOAL=50, STREAK=3` | `200` |
| `SOLD=54, GOAL=50, STREAK=0` | `100` |
| `SOLD=55, GOAL=50, STREAK=1` | `110` |
| `SOLD=46, GOAL=28, STREAK=5` | `260` |
| `SOLD=37, GOAL=33, STREAK=3` | `200` |
| `SOLD=81, GOAL=24, STREAK=4` | `420` |
| `SOLD=73, GOAL=33, STREAK=6` | `360` |
| `SOLD=82, GOAL=64, STREAK=5` | `260` |
| `SOLD=103, GOAL=44, STREAK=5` | `420` |
| `SOLD=141, GOAL=66, STREAK=1` | `250` |

```cobol
       01 WS-FIVES PIC 9(3).

       PROCEDURE DIVISION USING LINKED-ITEMS.
           MOVE 0 TO RESULT
           IF L-SOLD >= L-GOAL
               COMPUTE WS-FIVES = (L-SOLD - L-GOAL) / 5
               COMPUTE RESULT = 100 + 10 * WS-FIVES
               IF L-STREAK >= 3
                   COMPUTE RESULT = RESULT * 2
               END-IF
           END-IF
           GOBACK.

       END PROGRAM FT3-SALES-BONUS.
```

Closest known tasks:

- FNL-DUAL-PRINTERS (final test v2): Two printers start at time zero. The first finishes a page every A minutes and the second every B minutes. Both intervals are positive. Return the first integer minute at which their total finished pages reach GOAL. A goal of zero is reached at time zero.
- FT3-CHEAPEST-ROUTE (this test): Towns are numbered 1..12. For each I in 1..COUNT, a one-way road leads from town STARTS(I) to town ENDS(I) and costs TOLLS(I), which is positive. COUNT is in 0..12. Travel from town 1 to town GOAL along these roads. Return the lowest total cost, or -1 if GOAL cannot be reached. The cost is zero if GOAL is 1.
- DOUBLE-NUM (corpus): Return n doubled.

## FT3-TANK-AFTER

straight-line, trained kind of logic

A tank holds at most CAP litres and starts with LEVEL. Every minute INFLOW litres enter and OUTFLOW litres leave at constant rates. The tank can overflow or run dry, and after that it stays full or empty. Return its level after MINUTES minutes.

| Inputs | Expected |
|---|---|
| `CAP=100, LEVEL=40, INFLOW=9, OUTFLOW=3, MINUTES=10` | `100` |
| `CAP=100, LEVEL=40, INFLOW=9, OUTFLOW=3, MINUTES=11` | `100` |
| `CAP=100, LEVEL=40, INFLOW=1, OUTFLOW=5, MINUTES=11` | `0` |
| `CAP=80, LEVEL=33, INFLOW=7, OUTFLOW=7, MINUTES=60` | `33` |
| `CAP=278, LEVEL=127, INFLOW=6, OUTFLOW=4, MINUTES=30` | `187` |
| `CAP=881, LEVEL=703, INFLOW=5, OUTFLOW=0, MINUTES=26` | `833` |
| `CAP=730, LEVEL=658, INFLOW=12, OUTFLOW=2, MINUTES=25` | `730` |
| `CAP=474, LEVEL=200, INFLOW=1, OUTFLOW=11, MINUTES=16` | `40` |
| `CAP=798, LEVEL=413, INFLOW=9, OUTFLOW=7, MINUTES=39` | `491` |
| `CAP=683, LEVEL=514, INFLOW=9, OUTFLOW=1, MINUTES=19` | `666` |
| `CAP=801, LEVEL=797, INFLOW=0, OUTFLOW=10, MINUTES=31` | `487` |
| `CAP=760, LEVEL=594, INFLOW=6, OUTFLOW=14, MINUTES=24` | `402` |

```cobol
       PROCEDURE DIVISION USING LINKED-ITEMS.
           COMPUTE RESULT = FUNCTION MAX(0, FUNCTION MIN(L-CAP,
               L-LEVEL + (L-INFLOW - L-OUTFLOW) * L-MINUTES))
           GOBACK.

       END PROGRAM FT3-TANK-AFTER.
```

Closest known tasks:

- FT3-FUEL-ROUTE (this test): A truck starts with START litres in a tank of CAP litres. The first COUNT entries (0..12) are the litres needed for each leg. The truck stops for good before the first leg that needs more fuel than it has. After each finished leg it adds FILL litres, but the tank never holds more than CAP. Return 1000 times the number of finished legs plus the litres left at the end.
- ML-TO-L (corpus): Convert millilitres to litres.
- L-TO-ML (corpus): Convert litres to millilitres.

## FT3-CLOCK-LABEL

time text, new kind of logic

A clock shows MINUTES minutes after midnight (0..1439). Move it by SHIFT minutes, which can be negative, wrapping at midnight. Return the new time as HH:MM on a 24-hour clock with two digits in both parts.

| Inputs | Expected |
|---|---|
| `MINUTES=1439, SHIFT=1` | `"00:00"` |
| `MINUTES=0, SHIFT=-1` | `"23:59"` |
| `MINUTES=605, SHIFT=0` | `"10:05"` |
| `MINUTES=59, SHIFT=1` | `"01:00"` |
| `MINUTES=544, SHIFT=-949` | `"17:15"` |
| `MINUTES=1098, SHIFT=1107` | `"12:45"` |
| `MINUTES=516, SHIFT=39` | `"09:15"` |
| `MINUTES=1295, SHIFT=-511` | `"13:04"` |
| `MINUTES=710, SHIFT=-594` | `"01:56"` |
| `MINUTES=135, SHIFT=-1139` | `"07:16"` |
| `MINUTES=852, SHIFT=-328` | `"08:44"` |
| `MINUTES=37, SHIFT=354` | `"06:31"` |

```cobol
       01 WS-T PIC 9(4).
       01 WS-H PIC 99.
       01 WS-M PIC 99.

       PROCEDURE DIVISION USING LINKED-ITEMS.
           COMPUTE WS-T = FUNCTION MOD(L-MINUTES + L-SHIFT, 1440)
           DIVIDE WS-T BY 60 GIVING WS-H REMAINDER WS-M
           MOVE WS-H TO RESULT(1:2)
           MOVE ":" TO RESULT(3:1)
           MOVE WS-M TO RESULT(4:2)
           GOBACK.

       END PROGRAM FT3-CLOCK-LABEL.
```

Closest known tasks:

- FT3-TWELVE-HOUR (this test): Convert a time given as HOUR (0..23) and MINUTE (0..59) to a 12-hour clock. Return the hour without a leading zero, a colon, two digits for the minutes, one space and AM or PM. Midnight is 12:00 AM and noon is 12:00 PM.
- FT3-CLOCK-GAP (this test): FROM and UNTIL are times on a 24-hour clock, written as HH:MM. Return how many minutes pass from FROM until the clock next shows UNTIL. The gap can cross midnight. If both times are equal, a full day passes.
- FT3-BREAK-MINUTES (this test): A shift runs from START to FINISH, given in minutes after midnight (0..1439), with FINISH at least START. Return the paid minutes. A shift longer than 360 minutes loses 30 unpaid minutes. A shift longer than 540 minutes loses 45 minutes instead.

## FT3-TWELVE-HOUR

time text, new kind of logic

Convert a time given as HOUR (0..23) and MINUTE (0..59) to a 12-hour clock. Return the hour without a leading zero, a colon, two digits for the minutes, one space and AM or PM. Midnight is 12:00 AM and noon is 12:00 PM.

| Inputs | Expected |
|---|---|
| `HOUR=0, MINUTE=0` | `"12:00 AM"` |
| `HOUR=12, MINUTE=0` | `"12:00 PM"` |
| `HOUR=11, MINUTE=59` | `"11:59 AM"` |
| `HOUR=13, MINUTE=5` | `"1:05 PM"` |
| `HOUR=23, MINUTE=9` | `"11:09 PM"` |
| `HOUR=1, MINUTE=31` | `"1:31 AM"` |
| `HOUR=11, MINUTE=28` | `"11:28 AM"` |
| `HOUR=4, MINUTE=53` | `"4:53 AM"` |
| `HOUR=13, MINUTE=0` | `"1:00 PM"` |
| `HOUR=7, MINUTE=46` | `"7:46 AM"` |
| `HOUR=23, MINUTE=1` | `"11:01 PM"` |
| `HOUR=22, MINUTE=19` | `"10:19 PM"` |

```cobol
       01 WS-H PIC 99.
       01 WS-E PIC Z9.
       01 WS-M PIC 99.
       01 WS-HALF PIC X(2).

       PROCEDURE DIVISION USING LINKED-ITEMS.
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
           GOBACK.

       END PROGRAM FT3-TWELVE-HOUR.
```

Closest known tasks:

- FT3-CLOCK-LABEL (this test): A clock shows MINUTES minutes after midnight (0..1439). Move it by SHIFT minutes, which can be negative, wrapping at midnight. Return the new time as HH:MM on a 24-hour clock with two digits in both parts.
- FT3-CLOCK-HANDS (this test): An analogue clock shows HOUR (0..23) and MINUTE (0..59). The hour hand moves continuously between the hours. Return twice the smaller angle between the two hands, in degrees, so the answer is always a whole number.
- FT3-CLOCK-GAP (this test): FROM and UNTIL are times on a 24-hour clock, written as HH:MM. Return how many minutes pass from FROM until the clock next shows UNTIL. The gap can cross midnight. If both times are equal, a full day passes.

## FT3-WHOLE-FROM-PARTS

fractions, new kind of logic

Add the fractions A/B and C/D, whose denominators are positive. Return how many whole units the exact sum contains, ignoring the part of a unit that is left.

| Inputs | Expected |
|---|---|
| `A=1, B=2, C=1, D=2` | `1` |
| `A=1, B=3, C=2, D=3` | `1` |
| `A=1, B=2, C=1, D=3` | `0` |
| `A=5, B=6, C=7, D=6` | `2` |
| `A=999, B=1, C=999, D=1` | `1998` |
| `A=113, B=8, C=6, D=6` | `15` |
| `A=26, B=8, C=92, D=14` | `9` |
| `A=22, B=6, C=163, D=13` | `16` |
| `A=103, B=11, C=151, D=10` | `24` |
| `A=146, B=12, C=165, D=2` | `94` |
| `A=98, B=4, C=145, D=5` | `53` |
| `A=192, B=8, C=109, D=10` | `34` |

```cobol
       PROCEDURE DIVISION USING LINKED-ITEMS.
           COMPUTE RESULT = (L-A * L-D + L-C * L-B) / (L-B * L-D)
           GOBACK.

       END PROGRAM FT3-WHOLE-FROM-PARTS.
```

Closest known tasks:

- FT3-FRACTION-SUM (this test): Add the fractions A/B and C/D. The numerators can be negative and the denominators are positive. Return the sum in lowest terms, with the numerator in RESULT(1) and a positive denominator in RESULT(2). A sum of zero is 0/1.
- COUNT-POSITIVE (corpus): Return how many of the first count values are strictly positive.
- COUNT-ZEROS (corpus): Return how many of the first count values are zero.

## FT3-CODE-CHECK-DIGIT

check digits, new kind of logic

NUMBER has four digits, including leading zeros. Multiply the digits from left to right by 3, 7, 1 and 3 and add the products. Return the digit in 0..9 that must be added to that sum to reach a multiple of 10.

| Inputs | Expected |
|---|---|
| `NUMBER=0` | `0` |
| `NUMBER=9999` | `4` |
| `NUMBER=70` | `3` |
| `NUMBER=1000` | `7` |
| `NUMBER=2096` | `7` |
| `NUMBER=4860` | `6` |
| `NUMBER=9674` | `2` |
| `NUMBER=9947` | `5` |
| `NUMBER=6416` | `5` |
| `NUMBER=3601` | `6` |
| `NUMBER=5419` | `9` |
| `NUMBER=6690` | `1` |

```cobol
       01 WS-A PIC 9.
       01 WS-B PIC 9.
       01 WS-C PIC 9.
       01 WS-D PIC 9.
       01 WS-S PIC 9(3).

       PROCEDURE DIVISION USING LINKED-ITEMS.
           MOVE L-NUMBER(1:1) TO WS-A
           MOVE L-NUMBER(2:1) TO WS-B
           MOVE L-NUMBER(3:1) TO WS-C
           MOVE L-NUMBER(4:1) TO WS-D
           COMPUTE WS-S = 3 * WS-A + 7 * WS-B + WS-C + 3 * WS-D
           COMPUTE RESULT = 10 - FUNCTION MOD(WS-S, 10)
           IF RESULT = 10
               MOVE 0 TO RESULT
           END-IF
           GOBACK.

       END PROGRAM FT3-CODE-CHECK-DIGIT.
```

Closest known tasks:

- FT3-WEIGHTED-CHECK (this test): The first COUNT characters of TEXT (1..12) are digits. Starting from the last of these digits and moving left, multiply the digits by 2, 3, 4, 5, 6 and 7, then start again from 2. Add the products. Return the smallest number, zero or more, that must be added to reach a multiple of 11.
- DIGIT-COUNT-1 (corpus): Return the number of digits in n.
- DIGIT-SUM-1 (corpus): Return the sum of digits of n.

## FT3-PACKED-STOCK

packed codes, new kind of logic

CODE has eight digits. From left to right they hold a two-digit warehouse number, a two-digit shelf number and a four-digit quantity. Return the quantity minus the shelf number if the warehouse number is odd, and the quantity plus the shelf number if it is even.

| Inputs | Expected |
|---|---|
| `CODE=1990005` | `-94` |
| `CODE=2990005` | `104` |
| `CODE=10000000` | `0` |
| `CODE=11019999` | `9998` |
| `CODE=97421699` | `1657` |
| `CODE=53728268` | `8196` |
| `CODE=95735332` | `5259` |
| `CODE=43679258` | `9191` |
| `CODE=36317892` | `7923` |
| `CODE=68795177` | `5256` |
| `CODE=58145213` | `5227` |
| `CODE=41178956` | `8939` |

```cobol
       01 WS-HOUSE PIC 99.
       01 WS-SHELF PIC 99.
       01 WS-QTY PIC 9(4).

       PROCEDURE DIVISION USING LINKED-ITEMS.
           MOVE L-CODE(1:2) TO WS-HOUSE
           MOVE L-CODE(3:2) TO WS-SHELF
           MOVE L-CODE(5:4) TO WS-QTY
           IF FUNCTION MOD(WS-HOUSE, 2) = 1
               COMPUTE RESULT = WS-QTY - WS-SHELF
           ELSE
               COMPUTE RESULT = WS-QTY + WS-SHELF
           END-IF
           GOBACK.

       END PROGRAM FT3-PACKED-STOCK.
```

Closest known tasks:

- MAX-DIGIT-1 (corpus): Return the largest digit in n.
- MIN-DIGIT-1 (corpus): Return the smallest digit in n.
- LAST-DIGIT (corpus): Return the last decimal digit of n.

## FT3-ANGLE-PACK

packed codes, new kind of logic

SECONDS is an angle in seconds of arc, in 0..999999. Split it into degrees, minutes and seconds, with 60 minutes in a degree and 60 seconds in a minute. Return one number whose last two digits are the seconds, the two digits before them the minutes, and the leading digits the degrees.

| Inputs | Expected |
|---|---|
| `SECONDS=0` | `0` |
| `SECONDS=59` | `59` |
| `SECONDS=60` | `100` |
| `SECONDS=3599` | `5959` |
| `SECONDS=3600` | `10000` |
| `SECONDS=999999` | `2774639` |
| `SECONDS=604645` | `1675725` |
| `SECONDS=107327` | `294847` |
| `SECONDS=227492` | `631132` |
| `SECONDS=86434` | `240034` |
| `SECONDS=731070` | `2030430` |
| `SECONDS=584022` | `1621342` |

```cobol
       01 WS-DEG PIC 9(6).
       01 WS-M PIC 9(6).
       01 WS-S PIC 9(6).

       PROCEDURE DIVISION USING LINKED-ITEMS.
           DIVIDE L-SECONDS BY 60 GIVING WS-M REMAINDER WS-S
           DIVIDE WS-M BY 60 GIVING WS-DEG REMAINDER WS-M
           COMPUTE RESULT = WS-DEG * 10000 + WS-M * 100 + WS-S
           GOBACK.

       END PROGRAM FT3-ANGLE-PACK.
```

Closest known tasks:

- MIN-TO-SEC (corpus): Convert minutes to seconds.
- HMS-TO-SEC (corpus): Convert hours, minutes, seconds to total seconds.
- SECONDS-TO-DAYS (corpus): Convert a whole number of seconds to days (integer).
