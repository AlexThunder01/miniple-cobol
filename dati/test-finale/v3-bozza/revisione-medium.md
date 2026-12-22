# Final test V3 draft: medium tasks

For each task, check that the description is clear, that the expected results follow from it, and that it does not repeat a task you know.

## FT3-RECORD-JUMPS

single loop, trained kind of logic

Read the first COUNT scores (0..12) in order. The first score sets the record. A later score sets a new record only if it is at least GAP points above the current record. Return how many times a record is set, including the first. GAP is positive.

| Inputs | Expected |
|---|---|
| `DATA=[5], COUNT=0, GAP=1` | `0` |
| `DATA=[-7], COUNT=1, GAP=3` | `1` |
| `DATA=[1, 3, 4, 6], COUNT=4, GAP=2` | `3` |
| `DATA=[1, 3, 5, 7], COUNT=4, GAP=2` | `4` |
| `DATA=[4, 12, 5, 15, 10, 8, 24, 13, 25, 29], COUNT=8, GAP=1` | `4` |
| `DATA=[-9, -2, 13, 9, 21, 19, 11, 28], COUNT=8, GAP=5` | `5` |
| `DATA=[4, 12, 5, 16, 8, 11, 9, 15, 31], COUNT=8, GAP=6` | `2` |
| `DATA=[2, -3, 13, 4, 20, 21, 21, 22], COUNT=8, GAP=6` | `3` |
| `DATA=[-3, 9, 14, 4, 8, 22, 23, 12, 30, 18, 36, 39], COUNT=12, GAP=4` | `6` |
| `DATA=[6, -4, 12, 8, 13, 15, 27, 23], COUNT=6, GAP=5` | `2` |
| `DATA=[4, -3, 10, 16, 6, 22, 24], COUNT=7, GAP=1` | `5` |
| `DATA=[3, -3, 8, 17, 19, 17, 10, 21, 33], COUNT=9, GAP=1` | `6` |

```cobol
       01 WS-I PIC 99.
       01 WS-BEST PIC S9(6).

       PROCEDURE DIVISION USING LINKED-ITEMS.
           MOVE 0 TO RESULT
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               IF WS-I = 1 OR L-DATA(WS-I) >= WS-BEST + L-GAP
                   MOVE L-DATA(WS-I) TO WS-BEST
                   ADD 1 TO RESULT
               END-IF
           END-PERFORM
           GOBACK.

       END PROGRAM FT3-RECORD-JUMPS.
```

Closest known tasks:

- COUNT-POSITIVE (corpus): Return how many of the first count values are strictly positive.
- COUNT-ZEROS (corpus): Return how many of the first count values are zero.
- COUNT-EXCEEDING (corpus): Return how many of the first count values are strictly above 10.

## FT3-ZIGZAG-TOTAL

single loop, trained kind of logic

Read the first COUNT values (0..12) in order and skip every zero. Add the first value that is not zero, subtract the next one, add the one after it, and keep alternating. Return the total.

| Inputs | Expected |
|---|---|
| `DATA=[4, 9], COUNT=0` | `0` |
| `DATA=[0, 5, 0, 3], COUNT=4` | `2` |
| `DATA=[6, 0, 0, 2, 7], COUNT=5` | `11` |
| `DATA=[-3, -8], COUNT=2` | `5` |
| `DATA=[56, 66, -21, 57, 63, 29, 51, 42, 30, 0, 8, 6], COUNT=10` | `-15` |
| `DATA=[72, 56, 12, 16, 27, -6, 75], COUNT=7` | `120` |
| `DATA=[-18, -12, 0, -30, 25, -40, -39, 57], COUNT=8` | `-5` |
| `DATA=[66, 48, -30, 0, -17, 81, 0], COUNT=6` | `86` |
| `DATA=[-22, 23, -32, -60, 2, 0, 4, 0, 24, 0], COUNT=9` | `5` |
| `DATA=[52, 0, 22, -16], COUNT=2` | `52` |
| `DATA=[-15, -19, 0, 39, 24, 3, -57, -18, 7], COUNT=9` | `54` |
| `DATA=[30, 16], COUNT=2` | `14` |

```cobol
       01 WS-I PIC 99.
       01 WS-SIGN-NOW PIC S9.

       PROCEDURE DIVISION USING LINKED-ITEMS.
           MOVE 0 TO RESULT
           MOVE 1 TO WS-SIGN-NOW
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               IF L-DATA(WS-I) NOT = 0
                   COMPUTE RESULT = RESULT + WS-SIGN-NOW * L-DATA(WS-I)
                   COMPUTE WS-SIGN-NOW = 0 - WS-SIGN-NOW
               END-IF
           END-PERFORM
           GOBACK.

       END PROGRAM FT3-ZIGZAG-TOTAL.
```

Closest known tasks:

- LST-ALTSUM (corpus): Alternating sum.
- DEC-ADD-003 (development v2.1): Add 99.99 + 0.01.
- DEC-ADD-015 (development v2.1): Add 88.88 + 11.12.

## FT3-FALLING-STRETCH

single loop, trained kind of logic

Among the first COUNT values (0..12), find the longest stretch of neighbours in which every value is smaller than the one before it. A single value is a stretch of length one. Return the position of the first value of that stretch, counted from 1. Choose the earliest stretch on a tie. Return zero if COUNT is zero.

| Inputs | Expected |
|---|---|
| `DATA=[7], COUNT=0` | `0` |
| `DATA=[7], COUNT=1` | `1` |
| `DATA=[1, 2, 3], COUNT=3` | `1` |
| `DATA=[5, 5, 4, 4, 3], COUNT=5` | `2` |
| `DATA=[1, 9, 8, 2, 7, 5], COUNT=6` | `2` |
| `DATA=[6, 13, 13, 1, 3, 2, 14, 19, 2, 11, 14, 1], COUNT=12` | `3` |
| `DATA=[6, 15, 14, 16, 5, 0, 18], COUNT=6` | `4` |
| `DATA=[10, 13, 10, 17, 19, 13, 8, 1], COUNT=7` | `5` |
| `DATA=[11, 5, 19, 13, 4, 17, 16, 13, 19, 0, 7], COUNT=11` | `3` |
| `DATA=[18, 0, 20, 20, 14, 12, 2], COUNT=7` | `4` |
| `DATA=[2, 1, 3, 8, 17, 4, 0, 9, 11, 18, 18], COUNT=11` | `5` |
| `DATA=[14, 3, 18, 1, 10, 19, 14, 12], COUNT=8` | `6` |

```cobol
       01 WS-I PIC 99.
       01 WS-START-NOW PIC 99.
       01 WS-BEST PIC 99.
       01 WS-LEN PIC 99.

       PROCEDURE DIVISION USING LINKED-ITEMS.
           MOVE 0 TO RESULT WS-BEST
           MOVE 1 TO WS-START-NOW
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               IF WS-I > 1
                   IF L-DATA(WS-I) >= L-DATA(WS-I - 1)
                       MOVE WS-I TO WS-START-NOW
                   END-IF
               END-IF
               COMPUTE WS-LEN = WS-I - WS-START-NOW + 1
               IF WS-LEN > WS-BEST
                   MOVE WS-LEN TO WS-BEST
                   MOVE WS-START-NOW TO RESULT
               END-IF
           END-PERFORM
           GOBACK.

       END PROGRAM FT3-FALLING-STRETCH.
```

Closest known tasks:

- SUM-EVENS (corpus): Return the sum of the even values among the first count values.
- MAX-ABS (corpus): Return the largest absolute value among the first count entries.
- SUM-EVEN (corpus): Return the sum of the even values among the first count entries.

## FT3-DIGIT-ROUNDS

nested loops, trained kind of logic

Start with NUMBER, written without leading zeros. In each round, replace the number with the product of its decimal digits. Stop when it has a single digit. Return the number of rounds. A number that starts with one digit needs zero rounds.

| Inputs | Expected |
|---|---|
| `NUMBER=7` | `0` |
| `NUMBER=10` | `1` |
| `NUMBER=39` | `3` |
| `NUMBER=999` | `4` |
| `NUMBER=679` | `5` |
| `NUMBER=6788` | `6` |
| `NUMBER=68889` | `7` |
| `NUMBER=2283` | `4` |
| `NUMBER=99498` | `5` |
| `NUMBER=7699` | `2` |
| `NUMBER=692` | `2` |
| `NUMBER=73955` | `3` |

```cobol
       01 WS-N PIC 9(6).
       01 WS-P PIC 9(6).
       01 WS-REST PIC 9(6).
       01 WS-D PIC 9.

       PROCEDURE DIVISION USING LINKED-ITEMS.
           MOVE 0 TO RESULT
           MOVE L-NUMBER TO WS-N
           PERFORM UNTIL WS-N < 10
               MOVE 1 TO WS-P
               PERFORM UNTIL WS-N = 0
                   DIVIDE WS-N BY 10 GIVING WS-REST REMAINDER WS-D
                   COMPUTE WS-P = WS-P * WS-D
                   MOVE WS-REST TO WS-N
               END-PERFORM
               MOVE WS-P TO WS-N
               ADD 1 TO RESULT
           END-PERFORM
           GOBACK.

       END PROGRAM FT3-DIGIT-ROUNDS.
```

Closest known tasks:

- FIRST-DIGIT (corpus): Return the leading decimal digit of n.
- FT3-LONG-ADD (this test): FIRST and SECOND each hold a whole number of 1 to 24 digits, written from the first position without leading zeros and followed by spaces. Return the exact sum as text, starting at the first position and without leading zeros.
- LAST-DIGIT (corpus): Return the last decimal digit of n.

## FT3-SMOOTHED-LEVEL

single loop, trained kind of logic

A sensor gives the first COUNT readings (0..12), all zero or more. The level starts at the first reading. For every later reading, the new level is three times the old level plus the reading, divided by 4 and rounded down. Return the final level, or zero without readings.

| Inputs | Expected |
|---|---|
| `DATA=[50], COUNT=0` | `0` |
| `DATA=[50, 9], COUNT=1` | `50` |
| `DATA=[10, 13], COUNT=2` | `10` |
| `DATA=[10, 14], COUNT=2` | `11` |
| `DATA=[0, 3, 3], COUNT=3` | `0` |
| `DATA=[123, 318], COUNT=2` | `171` |
| `DATA=[226, 156, 308, 221, 342, 339, 67, 42, 308], COUNT=7` | `225` |
| `DATA=[377, 359, 23, 108, 192, 298, 217, 190, 91, 321, 248, 359], COUNT=12` | `262` |
| `DATA=[145, 94, 121, 373, 187, 47, 11, 251, 207, 31, 320, 17], COUNT=10` | `130` |
| `DATA=[351, 108, 307, 223, 323, 355, 130], COUNT=7` | `260` |
| `DATA=[332, 18, 281, 112, 262, 72], COUNT=6` | `192` |
| `DATA=[384, 64, 136, 248, 271], COUNT=4` | `258` |

```cobol
       01 WS-I PIC 99.
       01 WS-LEVEL PIC 9(7).

       PROCEDURE DIVISION USING LINKED-ITEMS.
           MOVE 0 TO WS-LEVEL
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               IF WS-I = 1
                   MOVE L-DATA(1) TO WS-LEVEL
               ELSE
                   COMPUTE WS-LEVEL = (3 * WS-LEVEL + L-DATA(WS-I)) / 4
               END-IF
           END-PERFORM
           MOVE WS-LEVEL TO RESULT
           GOBACK.

       END PROGRAM FT3-SMOOTHED-LEVEL.
```

Closest known tasks:

- PERCENT-CHANGE (corpus): Return the percentage change from old to new value.
- RECIPROCAL (corpus): Return 1 divided by n.
- V32-0097 (training v3.3): Start at level zero. Read N events (0..12), each an integer from 0 to 99. TARGET and LIMIT are in 1..99, with LIMIT at least 2. Add the event to the level and subtract 2 units, flooring at zero. Stop immediately after the first event leaving the level strictly above TARGET, or after N events. Return the final level, including the last executed event.

## FT3-NEAREST-SLOT

single loop, trained kind of logic

Return the position, counted from 1, of the entry among the first COUNT values that is closest to TARGET. If several entries are equally close, return the last of them. Return zero if COUNT is zero. COUNT is in 0..12.

| Inputs | Expected |
|---|---|
| `DATA=[4], COUNT=0, TARGET=4` | `0` |
| `DATA=[3, 5, 9], COUNT=3, TARGET=4` | `2` |
| `DATA=[5, 1, 5, 2], COUNT=4, TARGET=5` | `3` |
| `DATA=[-9], COUNT=1, TARGET=900` | `1` |
| `DATA=[-19, -6, 19, 25, -14, 8, 14, -20, -13, -10, -12, -1], COUNT=11, TARGET=-6` | `2` |
| `DATA=[-10, 6, 17, 27, -16, 15, 29, 19, 29, 9, 16, -21], COUNT=12, TARGET=10` | `10` |
| `DATA=[-12, 6, -9, 23, 14, 25, 24], COUNT=5, TARGET=-7` | `3` |
| `DATA=[7, -13, 23, 20, 21, -14, 10, 27, -16, -22, -4, -25], COUNT=12, TARGET=-6` | `11` |
| `DATA=[16, -8, -26, -29, 23, -18, -10, -3], COUNT=8, TARGET=0` | `8` |
| `DATA=[-18, 23, -29, -22, -2, -17, 1, 20, 28], COUNT=8, TARGET=14` | `8` |
| `DATA=[25, -25, -26, 8, 11, -18, -9, -8, 4, 7], COUNT=8, TARGET=7` | `4` |
| `DATA=[-26, 12, -16, -25, 1, -18, -4, 18, -5, 21], COUNT=9, TARGET=-19` | `6` |

```cobol
       01 WS-I PIC 99.
       01 WS-GAP PIC 9(7).
       01 WS-BEST PIC 9(7).

       PROCEDURE DIVISION USING LINKED-ITEMS.
           MOVE 0 TO RESULT
           MOVE 9999999 TO WS-BEST
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               COMPUTE WS-GAP = FUNCTION ABS(L-DATA(WS-I) - L-TARGET)
               IF WS-GAP <= WS-BEST
                   MOVE WS-GAP TO WS-BEST
                   MOVE WS-I TO RESULT
               END-IF
           END-PERFORM
           GOBACK.

       END PROGRAM FT3-NEAREST-SLOT.
```

Closest known tasks:

- SUM-EVEN (corpus): Return the sum of the even values among the first count entries.
- ARRAY-CONTAINS (corpus): Return 1 if target is among the first count values, else 0.
- SUM-ODD-VALUES (corpus): Return the sum of the odd values among the first count entries.

## FT3-DIGIT-COMPLEMENT

single loop, trained kind of logic

Copy TEXT to RESULT, but replace every decimal digit with the digit that must be added to it to make 9. For example, 2 becomes 7. All other characters stay the same.

| Inputs | Expected |
|---|---|
| `TEXT="no digits"` | `"no digits"` |
| `TEXT="0123456789"` | `"9876543210"` |
| `TEXT="a9-b0/c5"` | `"a0-b9/c4"` |
| `TEXT="12 more digits make it 4"` | `"87 more digits make it 5"` |
| `TEXT="Xa6Z64.Ka644a278K"` | `"Xa3Z35.Ka355a721K"` |
| `TEXT="XK08-Z94229K"` | `"XK91-Z05770K"` |
| `TEXT="X.642473ab0"` | `"X.357526ab9"` |
| `TEXT="X34ZKb8774a8K2b84-8"` | `"X65ZKb1225a1K7b15-1"` |
| `TEXT="XK12K96-0Z.0Z.K.69 K"` | `"XK87K03-9Z.9Z.K.30 K"` |
| `TEXT="X607425-Z-10"` | `"X392574-Z-89"` |
| `TEXT="XK8bZ83-aZ2-K9-2Z7b"` | `"XK1bZ16-aZ7-K0-7Z2b"` |
| `TEXT="X7 90519"` | `"X2 09480"` |

```cobol
       01 WS-I PIC 99.
       01 WS-D PIC 9.

       PROCEDURE DIVISION USING LINKED-ITEMS.
           MOVE L-TEXT TO RESULT
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 24
               IF L-TEXT(WS-I:1) >= "0" AND L-TEXT(WS-I:1) <= "9"
                   MOVE L-TEXT(WS-I:1) TO WS-D
                   COMPUTE WS-D = 9 - WS-D
                   MOVE WS-D TO RESULT(WS-I:1)
               END-IF
           END-PERFORM
           GOBACK.

       END PROGRAM FT3-DIGIT-COMPLEMENT.
```

Closest known tasks:

- COUNT-DIGITS-STR (corpus): Count the decimal-digit characters in text.
- LAST-DIGIT (corpus): Return the last decimal digit of n.
- MAX-DIGIT (corpus): Return the largest decimal digit of n.

## FT3-MIRROR-MATCHES

single loop, trained kind of logic

Look at the first COUNT characters of TEXT (0..24). Compare the first of them with the last, the second with the one before the last, and so on up to the middle. Return how many of these pairs hold equal characters. A middle character without a partner is not counted. Spaces are ordinary characters.

| Inputs | Expected |
|---|---|
| `TEXT="aa", COUNT=0` | `0` |
| `TEXT="a", COUNT=1` | `0` |
| `TEXT="abca", COUNT=4` | `1` |
| `TEXT="abcba", COUNT=5` | `2` |
| `TEXT="aabbaa", COUNT=5` | `1` |
| `TEXT="bbbbaaaabaabbabbabbaaab", COUNT=21` | `5` |
| `TEXT="aaaaabaaabaaabbb", COUNT=13` | `4` |
| `TEXT="bbabbbaabbbbaaabbabaabb", COUNT=22` | `6` |
| `TEXT="baaabaabaaaaabaaaaaaabab", COUNT=23` | `6` |
| `TEXT="bcbaccabbabcacbaccabac", COUNT=22` | `7` |
| `TEXT="acbacbccbcbcbca", COUNT=15` | `3` |
| `TEXT="abaababaaaaaaba", COUNT=13` | `4` |

```cobol
       01 WS-I PIC 99.
       01 WS-J PIC 99.
       01 WS-HALF PIC 99.

       PROCEDURE DIVISION USING LINKED-ITEMS.
           MOVE 0 TO RESULT
           DIVIDE L-COUNT BY 2 GIVING WS-HALF
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > WS-HALF
               COMPUTE WS-J = L-COUNT + 1 - WS-I
               IF L-TEXT(WS-I:1) = L-TEXT(WS-J:1)
                   ADD 1 TO RESULT
               END-IF
           END-PERFORM
           GOBACK.

       END PROGRAM FT3-MIRROR-MATCHES.
```

Closest known tasks:

- FNL-DIFF-FRAGMENTS (final test v2): Compare the first COUNT characters of LEFT and RIGHT, position by position. Count runs of consecutive mismatches. Equal characters end a run. Spaces are ordinary characters. COUNT is 0..24.
- COUNT-EQUAL (corpus): Return how many of the first count values equal the first value.
- COUNT-ZERO (corpus): Return how many of the first count values equal zero.

## FT3-SPACED-PAIR

nested loops, trained kind of logic

Consider every pair of positions among the first COUNT values (0..12) that are at least GAP places apart. Return the smallest absolute difference between the two values of such a pair. Return -1 if no pair is far enough apart. GAP is positive.

| Inputs | Expected |
|---|---|
| `DATA=[3], COUNT=1, GAP=1` | `-1` |
| `DATA=[3, 8], COUNT=2, GAP=1` | `5` |
| `DATA=[3, 8], COUNT=2, GAP=2` | `-1` |
| `DATA=[1, 2, 9, 5], COUNT=4, GAP=2` | `3` |
| `DATA=[5, 9, 5], COUNT=3, GAP=2` | `0` |
| `DATA=[-10, -83, -84, -8, 68, 90], COUNT=4, GAP=1` | `1` |
| `DATA=[-55, -63, 49, -19, -46, -19, 90], COUNT=5, GAP=2` | `9` |
| `DATA=[-52, 59, 74, -62, 74, -43, 5, -65, -81], COUNT=9, GAP=4` | `3` |
| `DATA=[25, 55, -83, -46, -62, 11, -89, 75, 77], COUNT=7, GAP=3` | `6` |
| `DATA=[56, 60, -23, 65, -89, -60, 86, -79, 62, -49], COUNT=8, GAP=4` | `26` |
| `DATA=[-35, 10, -2, 70, -51, 68, 68, 53], COUNT=8, GAP=1` | `0` |
| `DATA=[6, -87, -23, -59, 12], COUNT=4, GAP=1` | `28` |

```cobol
       01 WS-I PIC 999.
       01 WS-J PIC 999.
       01 WS-DIFF PIC 9(7).

       PROCEDURE DIVISION USING LINKED-ITEMS.
           MOVE -1 TO RESULT
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               COMPUTE WS-J = WS-I + L-GAP
               PERFORM UNTIL WS-J > L-COUNT
                   COMPUTE WS-DIFF =
                       FUNCTION ABS(L-DATA(WS-I) - L-DATA(WS-J))
                   IF RESULT = -1 OR WS-DIFF < RESULT
                       MOVE WS-DIFF TO RESULT
                   END-IF
                   ADD 1 TO WS-J
               END-PERFORM
           END-PERFORM
           GOBACK.

       END PROGRAM FT3-SPACED-PAIR.
```

Closest known tasks:

- SUM-POSITIVES (corpus): Return the sum of the strictly positive values among the first count values.
- SUM-EVENS (corpus): Return the sum of the even values among the first count values.
- MAX-ABS (corpus): Return the largest absolute value among the first count entries.

## FT3-CLEAR-VIEW

nested loops, trained kind of logic

The first COUNT entries (0..12) are the heights of houses in a row. A house has a clear view if every house after it is strictly lower. The last house always has a clear view. Return the sum of the heights of all houses with a clear view.

| Inputs | Expected |
|---|---|
| `DATA=[8], COUNT=0` | `0` |
| `DATA=[8], COUNT=1` | `8` |
| `DATA=[5, 5], COUNT=2` | `5` |
| `DATA=[9, 2, 6, 6, 1], COUNT=5` | `16` |
| `DATA=[4, 3, 2, 1], COUNT=4` | `10` |
| `DATA=[36, 30, 28, 6, 11], COUNT=3` | `94` |
| `DATA=[8, 34, 23, 15, 6, 30, 17, 14, 40], COUNT=9` | `40` |
| `DATA=[28, 20, 37, 26, 40, 1, 1, 13, 26, 6], COUNT=10` | `72` |
| `DATA=[15, 12, 15, 17, 30, 23, 22, 22], COUNT=8` | `75` |
| `DATA=[35, 10, 22, 26, 24, 29, 22, 2, 32, 32, 35, 12], COUNT=12` | `47` |
| `DATA=[22, 34, 12, 3, 37, 20, 31, 2], COUNT=6` | `57` |
| `DATA=[3, 40, 37, 12, 36], COUNT=5` | `113` |

```cobol
       01 WS-I PIC 99.
       01 WS-J PIC 99.
       01 WS-OPEN-VIEW PIC 9.

       PROCEDURE DIVISION USING LINKED-ITEMS.
           MOVE 0 TO RESULT
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               MOVE 1 TO WS-OPEN-VIEW
               COMPUTE WS-J = WS-I + 1
               PERFORM UNTIL WS-J > L-COUNT
                   IF L-DATA(WS-J) >= L-DATA(WS-I)
                       MOVE 0 TO WS-OPEN-VIEW
                   END-IF
                   ADD 1 TO WS-J
               END-PERFORM
               IF WS-OPEN-VIEW = 1
                   ADD L-DATA(WS-I) TO RESULT
               END-IF
           END-PERFORM
           GOBACK.

       END PROGRAM FT3-CLEAR-VIEW.
```

Closest known tasks:

- FNL-SUPPORT-SPANS (final test v2): Among the first COUNT heights, count pairs of positions i<j whose heights are equal and strictly positive. Every position strictly between them must have a smaller height. Adjacent positions of equal positive height qualify. COUNT is 0..12.
- ARRAY-LAST (corpus): Return the last of the count values.
- ARRAY-SUM (corpus): Return the sum of the first count values.

## FT3-LETTER-VARIETY

nested loops, trained kind of logic

Return how many different letters occur in the first COUNT characters of TEXT (0..24). Uppercase and lowercase forms of a letter are the same letter. Ignore every character that is not a letter from A to Z.

| Inputs | Expected |
|---|---|
| `TEXT="abc", COUNT=0` | `0` |
| `TEXT="aA", COUNT=2` | `1` |
| `TEXT="12 -", COUNT=4` | `0` |
| `TEXT="Zz Y", COUNT=4` | `2` |
| `TEXT="abcdefghijklmnopqrstuvwx", COUNT=24` | `24` |
| `TEXT="J3Aa3a", COUNT=6` | `2` |
| `TEXT="BaADd.fdgiHbEcg Ai3B", COUNT=20` | `9` |
| `TEXT="77i7Abf3af.aiHD3", COUNT=14` | `5` |
| `TEXT="Aif.JBifcc3gg", COUNT=12` | `7` |
| `TEXT="EcAD aHCe7H", COUNT=10` | `5` |
| `TEXT="Hf73Jaai-", COUNT=6` | `4` |
| `TEXT="a.-acDi 3bgA", COUNT=11` | `6` |

```cobol
       01 WS-I PIC 99.
       01 WS-J PIC 99.
       01 WS-ABC PIC X(26).
       01 WS-FOUND PIC 9.

       PROCEDURE DIVISION USING LINKED-ITEMS.
           MOVE "ABCDEFGHIJKLMNOPQRSTUVWXYZ" TO WS-ABC
           MOVE 0 TO RESULT
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 26
               MOVE 0 TO WS-FOUND
               PERFORM VARYING WS-J FROM 1 BY 1 UNTIL WS-J > L-COUNT
                   IF FUNCTION UPPER-CASE(L-TEXT(WS-J:1))
                       = WS-ABC(WS-I:1)
                       MOVE 1 TO WS-FOUND
                   END-IF
               END-PERFORM
               ADD WS-FOUND TO RESULT
           END-PERFORM
           GOBACK.

       END PROGRAM FT3-LETTER-VARIETY.
```

Closest known tasks:

- COUNT-CHAR-X (corpus): Count occurrences of the letter x (lowercase) in text.
- IS-UPPERCASE-CHAR (corpus): Return 1 if the character is an uppercase letter, else 0.
- IS-LETTER-CHAR (corpus): Return 1 if the character is a letter, else 0.

## FT3-ABOVE-AVERAGE

multiple loops, trained kind of logic

Return the sum of those values among the first COUNT entries (0..12) that are strictly greater than the exact average of these entries. Do not round the average. Return zero if COUNT is zero.

| Inputs | Expected |
|---|---|
| `DATA=[9], COUNT=0` | `0` |
| `DATA=[9], COUNT=1` | `0` |
| `DATA=[1, 2], COUNT=2` | `2` |
| `DATA=[3, 4, 4], COUNT=3` | `8` |
| `DATA=[-5, -2, -2, -4], COUNT=4` | `-4` |
| `DATA=[-19, 55, -19, 44, 17, -28, -26, 10, -8, 5, 6, 25], COUNT=11` | `137` |
| `DATA=[31, 6, 53, 18, 36, -27, -3, -26, 38], COUNT=9` | `176` |
| `DATA=[26, 4, -9, 57, -5, 7, -29, -19, 21, 16, -17, -29], COUNT=10` | `127` |
| `DATA=[30, -3, 16, 23, 39, 48, 11], COUNT=6` | `117` |
| `DATA=[-26, 45, -23, 38, 42, 9, -16, -19, 5, 1, 24], COUNT=9` | `134` |
| `DATA=[-10, -14, -18, -26, 5, -30, 27, 54, 52], COUNT=8` | `86` |
| `DATA=[-30, 0, 12, -23, 18, 43, 23, -6, 0, 41, 33], COUNT=10` | `137` |

```cobol
       01 WS-I PIC 99.
       01 WS-TOTAL PIC S9(8).

       PROCEDURE DIVISION USING LINKED-ITEMS.
           MOVE 0 TO RESULT WS-TOTAL
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               ADD L-DATA(WS-I) TO WS-TOTAL
           END-PERFORM
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               IF L-DATA(WS-I) * L-COUNT > WS-TOTAL
                   ADD L-DATA(WS-I) TO RESULT
               END-IF
           END-PERFORM
           GOBACK.

       END PROGRAM FT3-ABOVE-AVERAGE.
```

Closest known tasks:

- DEC-AVG-018 (training v2): Average of 99.99 and 100.01.
- DEC-AVG-007 (training v2): Average of 88.88 and 11.12.
- DEC-AVG-008 (training v2): Average of 77.77 and 22.23.

## FT3-BALANCE-POINT

multiple loops, trained kind of logic

Return the first position P among the first COUNT values (0..12) for which the sum of all values before P equals the sum of all values after P. The value at P belongs to neither side, and an empty side has sum zero. Return zero if there is no such position.

| Inputs | Expected |
|---|---|
| `DATA=[5], COUNT=0` | `0` |
| `DATA=[5], COUNT=1` | `1` |
| `DATA=[2, 2], COUNT=2` | `0` |
| `DATA=[1, 7, 3, 6, 5, 6], COUNT=6` | `4` |
| `DATA=[3, 9, 1, 2], COUNT=4` | `2` |
| `DATA=[-1, 0, 1, 0, 0, 2, 3, -3, -3, 1], COUNT=9` | `1` |
| `DATA=[-2, -1, 4, 3, -1, -2, 2, -1, -2, 2, 4], COUNT=10` | `9` |
| `DATA=[-2, 2, 0, 0, 2, -1, 4, -3, 1, 4, -1], COUNT=10` | `8` |
| `DATA=[0, 3, 2, 4, -2, 1], COUNT=6` | `3` |
| `DATA=[0, 2, 3, 0, 3, -1, -2, 3], COUNT=6` | `3` |
| `DATA=[-1, 1, 2, 2, 1, -2, 0, 2, -2, 4, 4, -1], COUNT=12` | `10` |
| `DATA=[2, -1, 3, -3, -1, -2, -2, 1, -1, -3, 1], COUNT=10` | `8` |

```cobol
       01 WS-I PIC 99.
       01 WS-RIGHT-SUM PIC S9(8).
       01 WS-LEFT-SUM PIC S9(8).

       PROCEDURE DIVISION USING LINKED-ITEMS.
           MOVE 0 TO RESULT WS-LEFT-SUM WS-RIGHT-SUM
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               ADD L-DATA(WS-I) TO WS-RIGHT-SUM
           END-PERFORM
           PERFORM VARYING WS-I FROM 1 BY 1
               UNTIL WS-I > L-COUNT OR RESULT > 0
               SUBTRACT L-DATA(WS-I) FROM WS-RIGHT-SUM
               IF WS-LEFT-SUM = WS-RIGHT-SUM
                   MOVE WS-I TO RESULT
               END-IF
               ADD L-DATA(WS-I) TO WS-LEFT-SUM
           END-PERFORM
           GOBACK.

       END PROGRAM FT3-BALANCE-POINT.
```

Closest known tasks:

- SUM-EVENS (corpus): Return the sum of the even values among the first count values.
- SUM-POSITIVES (corpus): Return the sum of the strictly positive values among the first count values.
- SUM-EVEN (corpus): Return the sum of the even values among the first count entries.

## FT3-LATE-PEAKS

window aggregation, trained kind of logic

Slide a window of SPAN neighbouring values over the first COUNT values (0..12). Return how many full windows end with a value that is strictly greater than every other value in the window. SPAN is at least 2. Return zero if no full window fits.

| Inputs | Expected |
|---|---|
| `DATA=[1, 2], COUNT=2, SPAN=3` | `0` |
| `DATA=[1, 2, 3], COUNT=3, SPAN=3` | `1` |
| `DATA=[2, 2, 2], COUNT=3, SPAN=2` | `0` |
| `DATA=[4, 1, 5, 5, 6], COUNT=5, SPAN=2` | `2` |
| `DATA=[1, 9, 7, 9, 14, 11, 12, 22, 23, 24, 28, 24], COUNT=12, SPAN=3` | `5` |
| `DATA=[2, 9, 7, 8, 11, 16, 12, 15, 17, 23, 23, 30], COUNT=11, SPAN=3` | `4` |
| `DATA=[6, 3, 12, 9, 10, 14, 20, 14, 18, 23, 23], COUNT=11, SPAN=3` | `4` |
| `DATA=[1, 4, 9, 9, 13, 15, 13], COUNT=7, SPAN=3` | `3` |
| `DATA=[6, 8, 8, 10, 14, 18, 19, 20, 24, 24, 28], COUNT=9, SPAN=2` | `7` |
| `DATA=[4, 8, 5, 13, 12, 12, 15, 14, 21, 25, 20, 28], COUNT=12, SPAN=2` | `6` |
| `DATA=[0, 4, 12, 6, 8, 15, 16, 14, 21, 19, 22], COUNT=11, SPAN=2` | `7` |
| `DATA=[8, 2, 7, 7, 8, 18, 19, 18, 20, 26, 23, 25], COUNT=11, SPAN=3` | `5` |

```cobol
       01 WS-I PIC 99.
       01 WS-J PIC 99.
       01 WS-FIRST-POS PIC 99.
       01 WS-OK PIC 9.

       PROCEDURE DIVISION USING LINKED-ITEMS.
           MOVE 0 TO RESULT
           PERFORM VARYING WS-I FROM L-SPAN BY 1 UNTIL WS-I > L-COUNT
               MOVE 1 TO WS-OK
               COMPUTE WS-FIRST-POS = WS-I - L-SPAN + 1
               PERFORM VARYING WS-J FROM WS-FIRST-POS BY 1
                   UNTIL WS-J >= WS-I
                   IF L-DATA(WS-J) >= L-DATA(WS-I)
                       MOVE 0 TO WS-OK
                   END-IF
               END-PERFORM
               ADD WS-OK TO RESULT
           END-PERFORM
           GOBACK.

       END PROGRAM FT3-LATE-PEAKS.
```

Closest known tasks:

- V3-0556 (training v3.3): Use the first SIZE samples (0..12, values in -50..50). SPAN is in 1..12. Use trailing windows of length SPAN. Return zero if no full window fits. For each full window compute the absolute value of the sum of window values. It qualifies when that measurement is at or above LIMIT. Return the sum of the 1-based end positions of qualifying windows.
- V3-0555 (training v3.3): Use the first SIZE samples (0..12, values in -50..50). SPAN is in 1..12. Use trailing windows of length SPAN. Return zero if no full window fits. For each full window compute the absolute value of the sum of window values. It qualifies when that measurement is above LIMIT. Return the sum of the 1-based end positions of qualifying windows.
- V3-0558 (training v3.3): Use the first SIZE samples (0..12, values in -50..50). SPAN is in 1..12. Use trailing windows of length SPAN. Return zero if no full window fits. For each full window compute the absolute value of the sum of window values. It qualifies when that measurement is at or below LIMIT. Return the sum of the 1-based end positions of qualifying windows.

## FT3-PACKING-RATE

binary search, trained kind of logic

The first COUNT entries (1..12) are piles of 1..99 parcels. A machine packs RATE parcels each hour, but works on only one pile during an hour, even if that pile runs out early. Return the smallest whole RATE that packs every pile within HOURS hours. HOURS is at least COUNT.

| Inputs | Expected |
|---|---|
| `DATA=[99], COUNT=1, HOURS=1` | `99` |
| `DATA=[99], COUNT=1, HOURS=2` | `50` |
| `DATA=[3, 6, 7, 11], COUNT=4, HOURS=8` | `4` |
| `DATA=[5, 5], COUNT=2, HOURS=10` | `1` |
| `DATA=[30, 11, 23], COUNT=3, HOURS=3` | `30` |
| `DATA=[32, 35, 96, 90, 33], COUNT=5, HOURS=34` | `9` |
| `DATA=[99, 97, 60, 54, 56], COUNT=3, HOURS=26` | `10` |
| `DATA=[65, 64, 96, 9, 72], COUNT=3, HOURS=20` | `12` |
| `DATA=[32, 40, 94, 4, 81], COUNT=5, HOURS=25` | `11` |
| `DATA=[99, 12, 37], COUNT=3, HOURS=19` | `9` |
| `DATA=[17, 13, 2, 37], COUNT=2, HOURS=39` | `1` |
| `DATA=[20, 7, 44, 26, 62, 80, 27], COUNT=5, HOURS=39` | `5` |

```cobol
       01 WS-I PIC 99.
       01 WS-LOW PIC 9(3).
       01 WS-HIGH PIC 9(3).
       01 WS-MID PIC 9(3).
       01 WS-NEED PIC 9(4).
       01 WS-ONE PIC 9(4).

       PROCEDURE DIVISION USING LINKED-ITEMS.
           MOVE 1 TO WS-LOW
           MOVE 99 TO WS-HIGH
           PERFORM UNTIL WS-LOW >= WS-HIGH
               COMPUTE WS-MID = (WS-LOW + WS-HIGH) / 2
               MOVE 0 TO WS-NEED
               PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
                   COMPUTE WS-ONE = (L-DATA(WS-I) + WS-MID - 1) / WS-MID
                   ADD WS-ONE TO WS-NEED
               END-PERFORM
               IF WS-NEED <= L-HOURS
                   MOVE WS-MID TO WS-HIGH
               ELSE
                   COMPUTE WS-LOW = WS-MID + 1
               END-IF
           END-PERFORM
           MOVE WS-LOW TO RESULT
           GOBACK.

       END PROGRAM FT3-PACKING-RATE.
```

Closest known tasks:

- HOURS-TO-MIN (corpus): Convert hours to minutes.
- DAYS-TO-HOURS (corpus): Convert days to hours.
- FT3-CLOCK-HANDS (this test): An analogue clock shows HOUR (0..23) and MINUTE (0..59). The hour hand moves continuously between the hours. Return twice the smaller angle between the two hands, in degrees, so the answer is always a whole number.

## FT3-CANOE-PAIRS

two pointers, trained kind of logic

The first COUNT entries (0..12) are the weights of people, in nondecreasing order. Each canoe carries one or two people with a total weight of at most LIMIT. Nobody weighs more than LIMIT. Return the smallest number of canoes that carries everyone.

| Inputs | Expected |
|---|---|
| `DATA=[50], COUNT=0, LIMIT=90` | `0` |
| `DATA=[50], COUNT=1, LIMIT=50` | `1` |
| `DATA=[40, 60], COUNT=2, LIMIT=100` | `1` |
| `DATA=[40, 61], COUNT=2, LIMIT=100` | `2` |
| `DATA=[30, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30], COUNT=12, LIMIT=60` | `6` |
| `DATA=[46, 52, 56, 61, 66, 71, 83, 86, 87], COUNT=9, LIMIT=150` | `5` |
| `DATA=[40, 41, 42, 56, 68, 74, 80, 80, 81, 82], COUNT=10, LIMIT=128` | `6` |
| `DATA=[30, 31, 36, 68, 68, 80, 85, 92, 92, 97, 100], COUNT=11, LIMIT=138` | `7` |
| `DATA=[70, 76, 78, 90, 98], COUNT=5, LIMIT=116` | `5` |
| `DATA=[44, 49, 60, 61, 83], COUNT=5, LIMIT=130` | `3` |
| `DATA=[39, 48, 57, 58, 93], COUNT=5, LIMIT=121` | `3` |
| `DATA=[32, 42, 43, 55, 59, 79, 84, 93, 99], COUNT=9, LIMIT=107` | `7` |

```cobol
       01 WS-I PIC 99.
       01 WS-J PIC 99.

       PROCEDURE DIVISION USING LINKED-ITEMS.
           MOVE 0 TO RESULT
           MOVE 1 TO WS-I
           MOVE L-COUNT TO WS-J
           PERFORM UNTIL WS-I > WS-J
               IF WS-I < WS-J
                   IF L-DATA(WS-I) + L-DATA(WS-J) <= L-LIMIT
                       ADD 1 TO WS-I
                   END-IF
               END-IF
               SUBTRACT 1 FROM WS-J
               ADD 1 TO RESULT
           END-PERFORM
           GOBACK.

       END PROGRAM FT3-CANOE-PAIRS.
```

Closest known tasks:

- FT3-FRIEND-GROUPS (this test): There are PEOPLE people (1..12), numbered from 1. For each I in 1..COUNT, persons FIRSTS(I) and SECONDS(I) are friends. COUNT is in 0..12. Two people belong to the same group if a chain of friendships connects them, and a person without friends is a group of one. Return 100 times the number of groups plus the size of the largest group.
- FT3-SPLIT-BILL (this test): PEOPLE friends share a bill of TOTAL cents as evenly as possible. The cents left over after an equal split are paid one each by the first friends in order. Return the cents paid by friend number WHO, where WHO is in 1..PEOPLE.
- STAT-WMEAN003 (training v3.3): Use the first L-COUNT entries (0..10). Return 100 times the weighted mean of L-VALUES with weights L-WEIGHTS, truncated toward zero. Return zero for total weight zero.

## FT3-EXTREME-GAP

sorting and selection, trained kind of logic

From the first COUNT values (1..12), add the TOP largest entries and subtract the TOP smallest entries. Equal values count as separate entries, and an entry can belong to both groups. TOP is in 1..COUNT. Return the result.

| Inputs | Expected |
|---|---|
| `DATA=[6], COUNT=1, TOP=1` | `0` |
| `DATA=[6, -6], COUNT=2, TOP=1` | `12` |
| `DATA=[4, 4, 9], COUNT=3, TOP=2` | `5` |
| `DATA=[3, 1, 2, 5], COUNT=4, TOP=3` | `4` |
| `DATA=[-17, 13, -66, 68, -47, 5, 23, -23, -48, 0, -72], COUNT=10, TOP=2` | `205` |
| `DATA=[42, 80, 51, -71, -28, -76, -12], COUNT=7, TOP=1` | `156` |
| `DATA=[39, 25, -76, -72, 75, -8, 29, -15, -43, -19, -50, 28], COUNT=12, TOP=2` | `262` |
| `DATA=[-28, 40, -29, -25, 13, 16], COUNT=4, TOP=2` | `72` |
| `DATA=[-33, -14, 17, -7, 50, -78, -47, 67, -33, -20, 71, -46], COUNT=12, TOP=2` | `263` |
| `DATA=[-14, -80, 44], COUNT=2, TOP=2` | `0` |
| `DATA=[-36, 71, 9, 63, -7, 0, -8, 31, -16, 7], COUNT=8, TOP=1` | `107` |
| `DATA=[-75, -17, 32, -10], COUNT=2, TOP=1` | `58` |

```cobol
       01 WS-I PIC 99.
       01 WS-J PIC 99.
       01 WS-K PIC 99.
       01 WS-T-TABLE.
           05 WS-T PIC S9(6) OCCURS 12 TIMES.
       01 WS-SWAP PIC S9(6).

       PROCEDURE DIVISION USING LINKED-ITEMS.
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               MOVE L-DATA(WS-I) TO WS-T(WS-I)
           END-PERFORM
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I >= L-COUNT
               COMPUTE WS-K = WS-I + 1
               PERFORM VARYING WS-J FROM WS-K BY 1 UNTIL WS-J > L-COUNT
                   IF WS-T(WS-J) < WS-T(WS-I)
                       MOVE WS-T(WS-I) TO WS-SWAP
                       MOVE WS-T(WS-J) TO WS-T(WS-I)
                       MOVE WS-SWAP TO WS-T(WS-J)
                   END-IF
               END-PERFORM
           END-PERFORM
           MOVE 0 TO RESULT
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-TOP
               COMPUTE WS-J = L-COUNT + 1 - WS-I
               COMPUTE RESULT = RESULT + WS-T(WS-J) - WS-T(WS-I)
           END-PERFORM
           GOBACK.

       END PROGRAM FT3-EXTREME-GAP.
```

Closest known tasks:

- REC-TOPK-L-037 (corpus): Find top 3 keys by value (top) Input: 7 records
- REC-TOPK-L-035 (corpus): Find top 3 keys by value (top) Input: 5 records
- REC-TOPK-L-040 (corpus): Find top 3 keys by value (top) Input: 10 records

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

## FT3-TURNSTILE-LOG

state machine, trained kind of logic

A turnstile starts locked. Read the first COUNT characters of TEXT (0..24), each C for a coin or P for a push. A coin unlocks a locked turnstile and is wasted on an unlocked one. A push on an unlocked turnstile lets one person pass and locks it again. A push on a locked turnstile raises an alarm. Return 10000 times the people who passed plus 100 times the wasted coins plus the number of alarms.

| Inputs | Expected |
|---|---|
| `TEXT="CP", COUNT=0` | `0` |
| `TEXT="CC", COUNT=2` | `100` |
| `TEXT="PP", COUNT=2` | `2` |
| `TEXT="CCPPC", COUNT=5` | `10101` |
| `TEXT="CCCCCCCCPCPPCPPCPPCPPP", COUNT=20` | `50703` |
| `TEXT="PCCPPCPPPCCCPCPCPCCPPPC", COUNT=20` | `60404` |
| `TEXT="PCPPCPCCPPCCPP", COUNT=13` | `40203` |
| `TEXT="PPCPPCPPCCCPCCCCC", COUNT=16` | `30504` |
| `TEXT="CCPPCCP", COUNT=4` | `10101` |
| `TEXT="CPCCPCCCPCCCCPPP", COUNT=16` | `40602` |
| `TEXT="PPCCPPPPCPP", COUNT=8` | `10105` |
| `TEXT="CPPCPPPCCPPCPPPCPPCPPCCC", COUNT=24` | `60308` |

```cobol
       01 WS-I PIC 99.
       01 WS-OPEN-NOW PIC 9.

       PROCEDURE DIVISION USING LINKED-ITEMS.
           MOVE 0 TO RESULT WS-OPEN-NOW
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               IF L-TEXT(WS-I:1) = "C"
                   IF WS-OPEN-NOW = 1
                       ADD 100 TO RESULT
                   END-IF
                   MOVE 1 TO WS-OPEN-NOW
               ELSE
                   IF WS-OPEN-NOW = 1
                       ADD 10000 TO RESULT
                   ELSE
                       ADD 1 TO RESULT
                   END-IF
                   MOVE 0 TO WS-OPEN-NOW
               END-IF
           END-PERFORM
           GOBACK.

       END PROGRAM FT3-TURNSTILE-LOG.
```

Closest known tasks:

- FT3-FRIEND-GROUPS (this test): There are PEOPLE people (1..12), numbered from 1. For each I in 1..COUNT, persons FIRSTS(I) and SECONDS(I) are friends. COUNT is in 0..12. Two people belong to the same group if a chain of friendships connects them, and a person without friends is a group of one. Return 100 times the number of groups plus the size of the largest group.
- FT3-SPLIT-BILL (this test): PEOPLE friends share a bill of TOTAL cents as evenly as possible. The cents left over after an equal split are paid one each by the first friends in order. Return the cents paid by friend number WHO, where WHO is in 1..PEOPLE.
- PASS-FAIL (corpus): Return 1 if the score is a pass (>= 60), else 0.

## FT3-CARET-CAPS

state machine, trained kind of logic

Scan TEXT from left to right and build RESULT. A caret (^) is removed and the character after it is copied in uppercase. A caret that follows a removed caret is copied as an ordinary caret and has no further effect. Copy all other characters unchanged. TEXT never ends with a caret that should be removed.

| Inputs | Expected |
|---|---|
| `TEXT="plain text"` | `"plain text"` |
| `TEXT="^cobol"` | `"Cobol"` |
| `TEXT="a^^b^^^c"` | `"a^b^C"` |
| `TEXT="^7^Q^x"` | `"7QX"` |
| `TEXT="this one is 24 long ^^^z"` | `"this one is 24 long ^Z"` |
| `TEXT="^Rac^7cRz"` | `"Rac7cRz"` |
| `TEXT="R^d^dR^  a ^eRR^az"` | `"RDDR  a ERRAz"` |
| `TEXT="Rc a^^dR^bz"` | `"Rc a^dRBz"` |
| `TEXT="R^aba^^eRR ^e^ d7z"` | `"RAba^eRR E d7z"` |
| `TEXT="^^a^cd^^7d^b^Rdz"` | `"^aCd^7dBRdz"` |
| `TEXT="7e^^e7^^eaz"` | `"7e^e7^eaz"` |
| `TEXT="ae7bbdd^dz"` | `"ae7bbddDz"` |

```cobol
       01 WS-I PIC 99.
       01 WS-OUT-POS PIC 99.
       01 WS-LIFTED PIC 9.

       PROCEDURE DIVISION USING LINKED-ITEMS.
           MOVE SPACES TO RESULT
           MOVE 0 TO WS-OUT-POS WS-LIFTED
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 24
               IF L-TEXT(WS-I:1) = "^" AND WS-LIFTED = 0
                   MOVE 1 TO WS-LIFTED
               ELSE
                   ADD 1 TO WS-OUT-POS
                   MOVE L-TEXT(WS-I:1) TO RESULT(WS-OUT-POS:1)
                   IF WS-LIFTED = 1
                       MOVE FUNCTION UPPER-CASE(L-TEXT(WS-I:1))
                           TO RESULT(WS-OUT-POS:1)
                       MOVE 0 TO WS-LIFTED
                   END-IF
               END-IF
           END-PERFORM
           GOBACK.

       END PROGRAM FT3-CARET-CAPS.
```

Closest known tasks:

- V3-0227 (training v3.3): Read exactly the first COUNT characters of TEXT, where COUNT is 0..24. A character matches if it belongs to uppercase vowels A, E, I, O and U. Spaces inside COUNT are data. Copy only matching characters in input order. Append . if at least one character was copied. Pad the rest of RESULT with spaces.
- V3-0225 (training v3.3): Read exactly the first COUNT characters of TEXT, where COUNT is 0..24. A character matches if it belongs to uppercase vowels A, E, I, O and U. Spaces inside COUNT are data. Copy only matching characters in input order. Append * if at least one character was copied. Pad the rest of RESULT with spaces.
- V3-0228 (training v3.3): Read exactly the first COUNT characters of TEXT, where COUNT is 0..24. A character matches if it belongs to uppercase vowels A, E, I, O and U. Spaces inside COUNT are data. Copy only nonmatching characters in input order. Append . if at least one character was copied. Pad the rest of RESULT with spaces.

## FT3-SNACK-MACHINE

state machine, trained kind of logic

A machine sells one snack for PRICE cents. Insert the first COUNT coins (0..12) in order. As soon as the inserted money reaches PRICE, the machine gives a snack, returns the money above PRICE as change and starts again from zero. Return the total change given. Money left in the machine at the end is not change.

| Inputs | Expected |
|---|---|
| `DATA=[50], COUNT=0, PRICE=40` | `0` |
| `DATA=[50], COUNT=1, PRICE=40` | `10` |
| `DATA=[20, 20, 20], COUNT=3, PRICE=60` | `0` |
| `DATA=[50, 50, 50, 5], COUNT=4, PRICE=45` | `15` |
| `DATA=[20, 20, 10, 50, 50, 5, 50], COUNT=7, PRICE=48` | `13` |
| `DATA=[10, 5, 50, 50, 10, 50, 20, 50], COUNT=8, PRICE=93` | `59` |
| `DATA=[50, 10, 10, 20, 10, 20, 10, 50, 20, 20, 20, 20], COUNT=12, PRICE=68` | `56` |
| `DATA=[20, 20, 10, 50, 50, 10, 50, 50, 5, 20], COUNT=10, PRICE=78` | `54` |
| `DATA=[50, 20, 20, 20, 20, 50, 20, 5, 5, 5, 10], COUNT=11, PRICE=69` | `42` |
| `DATA=[10, 50, 10, 5, 5, 50, 20, 10, 50, 20, 10], COUNT=11, PRICE=36` | `102` |
| `DATA=[5, 10, 20, 50, 10, 50, 5, 5], COUNT=8, PRICE=74` | `11` |
| `DATA=[20, 50, 10, 20, 5, 10, 50, 50, 20, 10], COUNT=10, PRICE=50` | `65` |

```cobol
       01 WS-I PIC 99.
       01 WS-HELD PIC 9(5).

       PROCEDURE DIVISION USING LINKED-ITEMS.
           MOVE 0 TO RESULT WS-HELD
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               ADD L-DATA(WS-I) TO WS-HELD
               IF WS-HELD >= L-PRICE
                   COMPUTE RESULT = RESULT + WS-HELD - L-PRICE
                   MOVE 0 TO WS-HELD
               END-IF
           END-PERFORM
           GOBACK.

       END PROGRAM FT3-SNACK-MACHINE.
```

Closest known tasks:

- DISCOUNT-AMOUNT (corpus): Return the money saved by a percentage discount on a price.
- DEC-CHANGE-012 (training v2): Change: 99.99 - 75.0.
- DEC-CHANGE-016 (training v2): Change: 90.0 - 60.0.

## FT3-PAIR-COLLAPSE

stack or queue, trained kind of logic

Take the first COUNT characters of TEXT (1..24), all lowercase letters. While two neighbouring characters are equal, remove both of them, which can bring other equal characters together. Return the letters that remain, in order. At least one letter always remains.

| Inputs | Expected |
|---|---|
| `TEXT="abbacde", COUNT=7` | `"cde"` |
| `TEXT="aaa", COUNT=3` | `"a"` |
| `TEXT="abcd", COUNT=3` | `"abc"` |
| `TEXT="cabbaccb", COUNT=7` | `"c"` |
| `TEXT="aacacbababbabbaaabaaaa", COUNT=19` | `"cacbababa"` |
| `TEXT="bbaabbabbbbbcaaabababbab", COUNT=21` | `"abcababab"` |
| `TEXT="bbcbbcccaccbcbacaaaa", COUNT=19` | `"abcbaca"` |
| `TEXT="cbbabaaacbcaaccbab", COUNT=17` | `"cabacbcba"` |
| `TEXT="cbaacbacababcbcaaaab", COUNT=17` | `"cbcbacababcbc"` |
| `TEXT="cbbabbaabbabaacabbbbcbb", COUNT=23` | `"cbcac"` |
| `TEXT="aacaababbaaacaabbbac", COUNT=19` | `"cbcba"` |
| `TEXT="bcbbbacbcbcbcbb", COUNT=13` | `"bcbacbcbcbc"` |

```cobol
       01 WS-I PIC 99.
       01 WS-TOP PIC 99.

       PROCEDURE DIVISION USING LINKED-ITEMS.
           MOVE SPACES TO RESULT
           MOVE 0 TO WS-TOP
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               IF WS-TOP = 0
                   MOVE 1 TO WS-TOP
                   MOVE L-TEXT(WS-I:1) TO RESULT(1:1)
               ELSE
                   IF RESULT(WS-TOP:1) = L-TEXT(WS-I:1)
                       MOVE SPACE TO RESULT(WS-TOP:1)
                       SUBTRACT 1 FROM WS-TOP
                   ELSE
                       ADD 1 TO WS-TOP
                       MOVE L-TEXT(WS-I:1) TO RESULT(WS-TOP:1)
                   END-IF
               END-IF
           END-PERFORM
           GOBACK.

       END PROGRAM FT3-PAIR-COLLAPSE.
```

Closest known tasks:

- COUNT-LOWER (corpus): Count the lowercase letters in text.
- COUNT-CHAR-X (corpus): Count occurrences of the letter x (lowercase) in text.
- FT3-LETTER-VARIETY (this test): Return how many different letters occur in the first COUNT characters of TEXT (0..24). Uppercase and lowercase forms of a letter are the same letter. Ignore every character that is not a letter from A to Z.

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

## FT3-FUEL-ROUTE

simulation, trained kind of logic

A truck starts with START litres in a tank of CAP litres. The first COUNT entries (0..12) are the litres needed for each leg. The truck stops for good before the first leg that needs more fuel than it has. After each finished leg it adds FILL litres, but the tank never holds more than CAP. Return 1000 times the number of finished legs plus the litres left at the end.

| Inputs | Expected |
|---|---|
| `DATA=[5], COUNT=0, START=30, CAP=90, FILL=9` | `30` |
| `DATA=[30], COUNT=1, START=30, CAP=90, FILL=0` | `1000` |
| `DATA=[31], COUNT=1, START=30, CAP=90, FILL=0` | `30` |
| `DATA=[1, 1], COUNT=2, START=88, CAP=90, FILL=20` | `2090` |
| `DATA=[45, 17, 53, 23, 60, 52], COUNT=4, START=58, CAP=100, FILL=23` | `2042` |
| `DATA=[60, 10, 28, 34, 59, 36, 47, 54, 37, 23], COUNT=9, START=57, CAP=100, FILL=31` | `57` |
| `DATA=[42, 57, 16, 48, 50, 30, 51, 53, 55], COUNT=9, START=54, CAP=100, FILL=25` | `1037` |
| `DATA=[36, 22, 18, 25, 21, 45], COUNT=6, START=62, CAP=100, FILL=13` | `4013` |
| `DATA=[21, 15, 29, 16, 15], COUNT=5, START=68, CAP=100, FILL=22` | `5082` |
| `DATA=[35, 59, 42], COUNT=3, START=99, CAP=100, FILL=37` | `3073` |
| `DATA=[52, 55, 41, 11], COUNT=4, START=76, CAP=100, FILL=31` | `2031` |
| `DATA=[56, 44, 57, 34, 28, 32, 38, 34, 46], COUNT=7, START=70, CAP=100, FILL=39` | `2048` |

```cobol
       01 WS-I PIC 99.
       01 WS-FUEL PIC S9(6).

       PROCEDURE DIVISION USING LINKED-ITEMS.
           MOVE 0 TO RESULT
           MOVE L-START TO WS-FUEL
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               IF L-DATA(WS-I) > WS-FUEL
                   EXIT PERFORM
               END-IF
               COMPUTE WS-FUEL = FUNCTION MIN(L-CAP,
                   WS-FUEL - L-DATA(WS-I) + L-FILL)
               ADD 1000 TO RESULT
           END-PERFORM
           ADD WS-FUEL TO RESULT
           GOBACK.

       END PROGRAM FT3-FUEL-ROUTE.
```

Closest known tasks:

- FT3-TANK-AFTER (this test): A tank holds at most CAP litres and starts with LEVEL. Every minute INFLOW litres enter and OUTFLOW litres leave at constant rates. The tank can overflow or run dry, and after that it stays full or empty. Return its level after MINUTES minutes.
- ML-TO-L (corpus): Convert millilitres to litres.
- L-TO-ML (corpus): Convert litres to millilitres.

## FT3-PEAK-CELLS

grid traversal, trained kind of logic

CELLS holds a grid with 3 rows and 4 columns, row by row. A cell is a peak if it is strictly greater than every cell that shares a side with it. Return the sum of the values of all peaks, or zero if there are none.

| Inputs | Expected |
|---|---|
| `CELLS=[5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5]` | `0` |
| `CELLS=[1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12]` | `12` |
| `CELLS=[9, 1, 1, 7, 1, 1, 1, 1, 8, 1, 1, 6]` | `30` |
| `CELLS=[-20, 37, -14, 31, 22, 22, 35, -11, -17, -4, -12, -11]` | `103` |
| `CELLS=[-12, 33, 39, 8, 39, 20, 14, 12, 39, 20, 28, 15]` | `67` |
| `CELLS=[38, 26, 24, 38, 4, 10, 6, 2, -9, -1, -4, -20]` | `76` |
| `CELLS=[0, -17, 22, 5, -1, -19, 17, 14, -5, 19, 19, -3]` | `22` |
| `CELLS=[-14, 14, -8, 20, 8, 35, 9, 29, 20, 27, -17, -16]` | `64` |
| `CELLS=[-3, 26, -6, -11, 18, 9, 7, -16, 32, -17, -8, -2]` | `56` |
| `CELLS=[17, 20, -3, 38, 26, 0, 34, -14, 30, 36, -11, 8]` | `136` |
| `CELLS=[29, 30, -14, 30, 5, -18, -16, -13, 30, 9, 6, 8]` | `98` |
| `CELLS=[-20, -10, -6, -4, 28, -10, -14, 20, -6, 36, -8, -6]` | `84` |

```cobol
       01 WS-R PIC 99.
       01 WS-C PIC 99.
       01 WS-P PIC 99.
       01 WS-OK PIC 9.

       PROCEDURE DIVISION USING LINKED-ITEMS.
           MOVE 0 TO RESULT
           PERFORM VARYING WS-P FROM 1 BY 1 UNTIL WS-P > 12
               COMPUTE WS-R = (WS-P - 1) / 4
               COMPUTE WS-C = WS-P - 1 - WS-R * 4
               MOVE 1 TO WS-OK
               IF WS-R > 0
                   IF L-CELLS(WS-P - 4) >= L-CELLS(WS-P)
                       MOVE 0 TO WS-OK
                   END-IF
               END-IF
               IF WS-R < 2
                   IF L-CELLS(WS-P + 4) >= L-CELLS(WS-P)
                       MOVE 0 TO WS-OK
                   END-IF
               END-IF
               IF WS-C > 0
                   IF L-CELLS(WS-P - 1) >= L-CELLS(WS-P)
                       MOVE 0 TO WS-OK
                   END-IF
               END-IF
               IF WS-C < 3
                   IF L-CELLS(WS-P + 1) >= L-CELLS(WS-P)
                       MOVE 0 TO WS-OK
                   END-IF
               END-IF
               IF WS-OK = 1
                   ADD L-CELLS(WS-P) TO RESULT
               END-IF
           END-PERFORM
           GOBACK.

       END PROGRAM FT3-PEAK-CELLS.
```

Closest known tasks:

- FT3-LARGEST-PATCH (this test): CELLS holds a grid with 3 rows and 4 columns, row by row. Its values are in 1..9. A patch is a group of cells with the same value in which every cell can be reached from every other one by steps between cells that share a side. Find the patch with the most cells and, on a tie, the one with the larger value. Return 100 times its number of cells plus its value.
- FT3-LIFE-GRID (this test): CELLS holds a grid with 3 rows and 4 columns of zeros and ones, row by row. The neighbours of a cell are the up to eight cells that touch it by a side or a corner. In each round all cells change at the same time. A cell becomes 1 if exactly three neighbours were 1, or if it was 1 and exactly two neighbours were 1. Otherwise it becomes 0. Return the grid after ROUNDS rounds (0..9).
- FT3-BOUNCE-SUM (this test): CELLS holds a grid with 3 rows and 4 columns, row by row. A ball starts on the top left cell and moves diagonally, one row down and one column to the right at each step. When the next step would leave the grid at the top or bottom, the ball first reverses its row direction. When it would leave at the left or right, it first reverses its column direction. Both can happen at once. Return the sum of the values of the first COUNT cells the ball stands on, including the start. Count a cell again each time the ball comes back to it. COUNT is in 0..40.

## FT3-TALK-PICKER

greedy allocation, trained kind of logic

There are COUNT talks (0..12). Talk I runs from STARTS(I) to ENDS(I), and every talk ends after it starts. The talks are listed in nondecreasing order of their ends, and no time is negative. A visitor attends whole talks, one at a time, and can start a talk at the moment another one ends. Return the largest number of talks one visitor can attend.

| Inputs | Expected |
|---|---|
| `STARTS=[1], ENDS=[2], COUNT=0` | `0` |
| `STARTS=[1, 2], ENDS=[2, 3], COUNT=2` | `2` |
| `STARTS=[1, 1], ENDS=[2, 3], COUNT=2` | `1` |
| `STARTS=[0, 2, 4, 6], ENDS=[2, 4, 6, 8], COUNT=4` | `4` |
| `STARTS=[2, 10, 11, 27, 35, 29, 31], ENDS=[5, 15, 21, 31, 37, 39, 40], COUNT=7` | `4` |
| `STARTS=[24, 26, 31, 31], ENDS=[32, 37, 40, 43], COUNT=4` | `1` |
| `STARTS=[4, 10, 13, 16, 22, 29], ENDS=[5, 11, 19, 26, 28, 38], COUNT=6` | `5` |
| `STARTS=[7, 30, 38], ENDS=[11, 34, 43], COUNT=3` | `3` |
| `STARTS=[2, 15, 23, 17, 27, 28, 38], ENDS=[7, 16, 24, 25, 35, 37, 47], COUNT=7` | `5` |
| `STARTS=[18, 20, 27, 26, 24], ENDS=[20, 24, 28, 30, 36], COUNT=5` | `3` |
| `STARTS=[5, 6, 8, 14, 16, 6, 16, 25, 29, 30, 38], ENDS=[7, 11, 12, 16, 17, 18, 27, 29, 35, 36, 50], COUNT=11` | `7` |
| `STARTS=[5, 9, 7, 13, 14, 19, 19, 22, 21, 19, 24, 39], ENDS=[6, 11, 12, 15, 23, 23, 25, 27, 29, 30, 31, 49], COUNT=12` | `6` |

```cobol
       01 WS-I PIC 99.
       01 WS-FREE-AT PIC S9(6).

       PROCEDURE DIVISION USING LINKED-ITEMS.
           MOVE 0 TO RESULT
           MOVE -999999 TO WS-FREE-AT
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               IF L-STARTS(WS-I) >= WS-FREE-AT
                   ADD 1 TO RESULT
                   MOVE L-ENDS(WS-I) TO WS-FREE-AT
               END-IF
           END-PERFORM
           GOBACK.

       END PROGRAM FT3-TALK-PICKER.
```

Closest known tasks:

- FT3-SHORTEST-JOB (this test): Job I arrives at time ARRIVALS(I) and needs LENGTHS(I) minutes, for the first COUNT jobs (0..12). Jobs can be listed in any order of arrival. One machine starts at time zero and finishes each job it starts. When it is free, it takes the job with the smallest length among those that have arrived, and the one with the lower position on a tie. If none is waiting, it idles until the next arrival. Return the sum over all jobs of the start time minus the arrival time.
- V3-0808 (training v3.3): Read the first SIZE half-open intervals (0 to 12) given in STARTS and ENDS. The query is the half-open interval [LEFT, RIGHT). Every endpoint pair is ordered and equal endpoints are permitted. A record's value is the absolute distance from its start to the start of the query. Qualify records whose value is at or above EDGE. Return the sum of their original one-based positions.
- V3-0807 (training v3.3): Read the first SIZE half-open intervals (0 to 12) given in STARTS and ENDS. The query is the half-open interval [LEFT, RIGHT). Every endpoint pair is ordered and equal endpoints are permitted. A record's value is the absolute distance from its start to the start of the query. Qualify records whose value is above EDGE. Return the sum of their original one-based positions.

## FT3-TOLL-STAIRS

dynamic programming, trained kind of logic

A staircase has COUNT steps (0..12). Entry I is the toll for standing on step I. Start below step 1 and climb one or two steps at a time. Pay the toll of every step you land on, and finish exactly on step COUNT. Return the smallest total toll. With no steps the total is zero.

| Inputs | Expected |
|---|---|
| `DATA=[8], COUNT=0` | `0` |
| `DATA=[8], COUNT=1` | `8` |
| `DATA=[8, 3], COUNT=2` | `3` |
| `DATA=[1, 9, 1, 1, 9, 1], COUNT=6` | `4` |
| `DATA=[25, 23, 39, 19, 58, 56, 19, 60], COUNT=7` | `117` |
| `DATA=[51, 38, 24, 59], COUNT=2` | `38` |
| `DATA=[41, 49, 21, 38, 10, 17, 18, 33, 33, 36, 30], COUNT=11` | `153` |
| `DATA=[3, 44, 57, 1, 5, 41, 12, 12, 10, 57, 3], COUNT=11` | `75` |
| `DATA=[35, 60, 15], COUNT=2` | `60` |
| `DATA=[25, 25, 26, 16, 23, 6, 30, 10], COUNT=6` | `47` |
| `DATA=[34, 28, 45, 59, 50, 48, 4], COUNT=6` | `135` |
| `DATA=[54, 31, 33, 37], COUNT=4` | `68` |

```cobol
       01 WS-I PIC 99.
       01 WS-A PIC S9(9).
       01 WS-B PIC S9(9).
       01 WS-C PIC S9(9).

       PROCEDURE DIVISION USING LINKED-ITEMS.
           MOVE 0 TO WS-A WS-B
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               COMPUTE WS-C = FUNCTION MIN(WS-A, WS-B) + L-DATA(WS-I)
               MOVE WS-B TO WS-A
               MOVE WS-C TO WS-B
           END-PERFORM
           MOVE WS-B TO RESULT
           GOBACK.

       END PROGRAM FT3-TOLL-STAIRS.
```

Closest known tasks:

- FNL-CHECKPOINT-STEPS (final test v2): Start at position zero and finish at position COUNT (0..12). Each forward step has length one or three. You may jump over blocked positions, but may only land on entries with value zero. The first COUNT values are the blocked flags for positions 1 through COUNT. Count distinct step sequences reaching COUNT. There is one empty sequence when COUNT is zero.
- V32-0467 (training v3.3): In a 3 by 4 row-major grid, cell 1 is active at time zero regardless of its value. At each step spread to side neighbors with value strictly below LIMIT. Activation is permanent. Stop after STEPS (0..20). Return activation time of cell 12, or -1 if unreached.
- V32-0468 (training v3.3): In a 3 by 4 row-major grid, cell 1 is active at time zero regardless of its value. At each step spread to side neighbors with value strictly below LIMIT. Activation is permanent. Stop after STEPS (0..20). Return the number of active cells.

## FT3-KEYED-SHIFT

single loop, trained kind of logic

KEY holds four digits. Replace the first uppercase letter of TEXT with the letter that is as many places later in the alphabet as the first digit says, the second letter using the second digit, and so on. After the fourth digit, start again from the first. After Z continue with A. Copy every other character unchanged and without using a digit.

| Inputs | Expected |
|---|---|
| `TEXT="ZEBRA", KEY="1000"` | `"AEBRB"` |
| `TEXT="A-B C", KEY="1234"` | `"B-D F"` |
| `TEXT="XYZXYZ", KEY="9035"` | `"GYCCHZ"` |
| `TEXT="THE LAST LETTER COUNTS-Z", KEY="4207"` | `"XJE SEUT SIVTLV EOBRVS-G"` |
| `TEXT="QBTBZT-MBTXTYCNA", KEY="2065"` | `"SBZGBT-SGVXZDENG"` |
| `TEXT="QTBTB 3YAMTXBZ", KEY="4933"` | `"UCEWF 3HDPXGEC"` |
| `TEXT="QATCBTB3  T", KEY="9294"` | `"ZCCGKVK3  X"` |
| `TEXT="Q3Z-BBBN", KEY="6229"` | `"W3B-DKHP"` |
| `TEXT="QBAZ-Y", KEY="3948"` | `"TKEH-B"` |
| `TEXT="QATB B-   CN  ZX-XBX3", KEY="2751"` | `"SHYC D-   JS  AZ-EGY3"` |
| `TEXT="QBTT3 -CC", KEY="6421"` | `"WFVU3 -IG"` |
| `TEXT="QXZZ Z NAZT XBM-", KEY="9924"` | `"ZGBD I WCDC GDQ-"` |

```cobol
       01 WS-I PIC 99.
       01 WS-K PIC 99.
       01 WS-D PIC 9.
       01 WS-N PIC 999.
       01 WS-ABC PIC X(26).

       PROCEDURE DIVISION USING LINKED-ITEMS.
           MOVE "ABCDEFGHIJKLMNOPQRSTUVWXYZ" TO WS-ABC
           MOVE L-TEXT TO RESULT
           MOVE 1 TO WS-K
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 24
               IF L-TEXT(WS-I:1) >= "A" AND L-TEXT(WS-I:1) <= "Z"
                   MOVE L-KEY(WS-K:1) TO WS-D
                   COMPUTE WS-N = FUNCTION ORD(L-TEXT(WS-I:1))
                       - FUNCTION ORD("A") + WS-D
                   COMPUTE WS-N = FUNCTION MOD(WS-N, 26) + 1
                   MOVE WS-ABC(WS-N:1) TO RESULT(WS-I:1)
                   COMPUTE WS-K = FUNCTION MOD(WS-K, 4) + 1
               END-IF
           END-PERFORM
           GOBACK.

       END PROGRAM FT3-KEYED-SHIFT.
```

Closest known tasks:

- MAX-DIGIT-1 (corpus): Return the largest digit in n.
- MIN-DIGIT-1 (corpus): Return the smallest digit in n.
- IS-UPPERCASE-CHAR (corpus): Return 1 if the character is an uppercase letter, else 0.

## FT3-TRAIL-LENGTH

pointer chasing, new kind of logic

Each of the first COUNT entries (1..12) holds the number of the next stop after that position, in 1..COUNT, or zero if the trail ends there. Begin at stop START and follow the trail. End when there is no next stop or when the next stop was already visited. Return 100 times the number of visited stops plus the number of the last stop visited.

| Inputs | Expected |
|---|---|
| `DATA=[0], COUNT=1, START=1` | `101` |
| `DATA=[1], COUNT=1, START=1` | `101` |
| `DATA=[2, 3, 1], COUNT=3, START=2` | `301` |
| `DATA=[3, 0, 2], COUNT=3, START=1` | `302` |
| `DATA=[4, 1, 5, 6, 4, 6], COUNT=6, START=4` | `206` |
| `DATA=[0, 6, 7, 5, 3, 6, 3, 1], COUNT=8, START=4` | `407` |
| `DATA=[4, 2, 2, 6, 4, 5, 6, 2], COUNT=8, START=4` | `305` |
| `DATA=[0, 7, 5, 0, 1, 6, 5], COUNT=7, START=5` | `201` |
| `DATA=[0, 0, 1, 4, 1, 6], COUNT=6, START=5` | `201` |
| `DATA=[1, 6, 2, 5, 4, 5], COUNT=6, START=4` | `205` |
| `DATA=[5, 1, 5, 1, 5], COUNT=5, START=2` | `305` |
| `DATA=[10, 0, 3, 4, 12, 10, 4, 1, 12, 2, 1, 3], COUNT=12, START=1` | `302` |

```cobol
       01 WS-AT PIC 99.
       01 WS-LAST-STOP PIC 99.
       01 WS-SEEN-TABLE.
           05 WS-SEEN PIC 9 OCCURS 12 TIMES.

       PROCEDURE DIVISION USING LINKED-ITEMS.
           PERFORM VARYING WS-AT FROM 1 BY 1 UNTIL WS-AT > 12
               MOVE 0 TO WS-SEEN(WS-AT)
           END-PERFORM
           MOVE 0 TO RESULT
           MOVE L-START TO WS-AT
           PERFORM UNTIL WS-AT = 0
               IF WS-SEEN(WS-AT) = 1
                   EXIT PERFORM
               END-IF
               MOVE 1 TO WS-SEEN(WS-AT)
               MOVE WS-AT TO WS-LAST-STOP
               ADD 100 TO RESULT
               MOVE L-DATA(WS-AT) TO WS-AT
           END-PERFORM
           ADD WS-LAST-STOP TO RESULT
           GOBACK.

       END PROGRAM FT3-TRAIL-LENGTH.
```

Closest known tasks:

- V32-0483 (training v3.3): Start at cell 1 of a 3 by 4 row-major grid. Values are integers in -9999..9999. At each move, consider side neighbors with value at most LIMIT. Exclude visited cells. Choose the largest value, breaking ties by lowest cell index. Stop after STEPS (0..20) or when no move exists. Return the number of moves executed.
- V32-0472 (training v3.3): Start at cell 1 of a 3 by 4 row-major grid. Values are integers in -9999..9999. At each move, consider side neighbors with value at most LIMIT. Exclude visited cells. Choose the smallest value, breaking ties by lowest cell index. Stop after STEPS (0..20) or when no move exists. Return the number of moves executed.
- V32-0482 (training v3.3): Start at cell 1 of a 3 by 4 row-major grid. Values are integers in -9999..9999. At each move, consider side neighbors with value at most LIMIT. Exclude visited cells. Choose the largest value, breaking ties by lowest cell index. Stop after STEPS (0..20) or when no move exists. Return the one-based final cell index.

## FT3-VOTE-MARGIN

tallying, new kind of logic

The first COUNT entries (0..12) are votes. A vote for candidate 1 through 5 is valid and any other number is ignored. Let W be the highest number of votes for one candidate, and let S be the highest number of votes among the other four candidates. Return 10 times W plus the difference W minus S.

| Inputs | Expected |
|---|---|
| `DATA=[1], COUNT=0` | `0` |
| `DATA=[6, 0, -2], COUNT=3` | `0` |
| `DATA=[5, 5, 1, 1], COUNT=4` | `20` |
| `DATA=[1, 1, 1, 2], COUNT=4` | `32` |
| `DATA=[5, 5, 4, 2], COUNT=4` | `21` |
| `DATA=[1, 5, 2, 4, 2, 2, 3, 5, 5], COUNT=9` | `30` |
| `DATA=[1, 5, 6, 0, 6, 2, 0, 5, 5, 2], COUNT=10` | `31` |
| `DATA=[2, 2, 0, 5, 6, 0, 1], COUNT=7` | `21` |
| `DATA=[6, 6, 2, 2, 5, 5], COUNT=6` | `20` |
| `DATA=[5, 3, 0, 0, 6, 0, 1], COUNT=7` | `10` |
| `DATA=[2, 1, 5, 4, 6, 5, 5, 2, 0], COUNT=9` | `31` |
| `DATA=[2, 6, 2], COUNT=3` | `22` |

```cobol
       01 WS-I PIC 99.
       01 WS-V-TABLE.
           05 WS-V PIC 99 OCCURS 5 TIMES.
       01 WS-W PIC 99.
       01 WS-S PIC 99.

       PROCEDURE DIVISION USING LINKED-ITEMS.
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 5
               MOVE 0 TO WS-V(WS-I)
           END-PERFORM
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               IF L-DATA(WS-I) >= 1 AND L-DATA(WS-I) <= 5
                   ADD 1 TO WS-V(L-DATA(WS-I))
               END-IF
           END-PERFORM
           MOVE 0 TO WS-W WS-S
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 5
               IF WS-V(WS-I) > WS-W
                   MOVE WS-W TO WS-S
                   MOVE WS-V(WS-I) TO WS-W
               ELSE
                   IF WS-V(WS-I) > WS-S
                       MOVE WS-V(WS-I) TO WS-S
                   END-IF
               END-IF
           END-PERFORM
           COMPUTE RESULT = 10 * WS-W + WS-W - WS-S
           GOBACK.

       END PROGRAM FT3-VOTE-MARGIN.
```

Closest known tasks:

- SUM-EVEN (corpus): Return the sum of the even values among the first count entries.
- SUM-ODD-VALUES (corpus): Return the sum of the odd values among the first count entries.
- MAX-ABS (corpus): Return the largest absolute value among the first count entries.

## FT3-UNPACK-RUNS

decoding, new kind of logic

TEXT starts with PAIRS pairs of characters (1..8). Each pair is one digit in 1..9 followed by one letter, and means that the letter is repeated that many times. Return the unpacked letters in order. They never exceed 24 characters.

| Inputs | Expected |
|---|---|
| `TEXT="1a", PAIRS=1` | `"a"` |
| `TEXT="9x9y6z", PAIRS=3` | `"xxxxxxxxxyyyyyyyyyzzzzzz"` |
| `TEXT="3k2k", PAIRS=2` | `"kkkkk"` |
| `TEXT="2a3b", PAIRS=1` | `"aa"` |
| `TEXT="3a2Y1c2X3Y3a3a1a", PAIRS=4` | `"aaaYYcXX"` |
| `TEXT="4b1c4X3X4Y1Y2c1X", PAIRS=5` | `"bbbbcXXXXXXXYYYY"` |
| `TEXT="3Z1a1X3c3c1c2c4X", PAIRS=7` | `"ZZZaXccccccccc"` |
| `TEXT="3b4b3X2Y3c1X3X3a", PAIRS=2` | `"bbbbbbb"` |
| `TEXT="2Z4a3b1Z3c4b3Z1X", PAIRS=7` | `"ZZaaaabbbZcccbbbbZZZ"` |
| `TEXT="3a1b1b2c3X3X2Z3a", PAIRS=4` | `"aaabbcc"` |
| `TEXT="2a3c3Z4c4c3Z2Y2X", PAIRS=5` | `"aacccZZZcccccccc"` |
| `TEXT="3Y4b4c3X3Z3b1X3a", PAIRS=7` | `"YYYbbbbccccXXXZZZbbbX"` |

```cobol
       01 WS-I PIC 99.
       01 WS-K PIC 99.
       01 WS-P PIC 99.
       01 WS-OUT-POS PIC 99.
       01 WS-D PIC 9.

       PROCEDURE DIVISION USING LINKED-ITEMS.
           MOVE SPACES TO RESULT
           MOVE 0 TO WS-OUT-POS
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-PAIRS
               COMPUTE WS-P = 2 * WS-I - 1
               MOVE L-TEXT(WS-P:1) TO WS-D
               PERFORM VARYING WS-K FROM 1 BY 1 UNTIL WS-K > WS-D
                   ADD 1 TO WS-OUT-POS
                   MOVE L-TEXT(WS-P + 1:1) TO RESULT(WS-OUT-POS:1)
               END-PERFORM
           END-PERFORM
           GOBACK.

       END PROGRAM FT3-UNPACK-RUNS.
```

Closest known tasks:

- FT3-LETTER-VARIETY (this test): Return how many different letters occur in the first COUNT characters of TEXT (0..24). Uppercase and lowercase forms of a letter are the same letter. Ignore every character that is not a letter from A to Z.
- COUNT-ABOVE (corpus): Return how many of the first count values exceed the threshold.
- IS-LETTER-CHAR (corpus): Return 1 if the character is a letter, else 0.

## FT3-MONEY-TEXT

number parsing, new kind of logic

TEXT holds an amount of money such as 1,234.50 or -12.05, starting in the first position. It has an optional minus sign, digits that may be grouped with commas, a period and exactly two digits for the cents. Spaces follow the amount. Return the amount in cents.

| Inputs | Expected |
|---|---|
| `TEXT="0.00"` | `0` |
| `TEXT="-0.07"` | `-7` |
| `TEXT="1,000.00"` | `100000` |
| `TEXT="-1,234,567.89"` | `-123456789` |
| `TEXT="25.10"` | `2510` |
| `TEXT="549.69"` | `54969` |
| `TEXT="404.19"` | `40419` |
| `TEXT="51,042.57"` | `5104257` |
| `TEXT="-98,068.36"` | `-9806836` |
| `TEXT="318.75"` | `31875` |
| `TEXT="42,226.60"` | `4222660` |
| `TEXT="55.44"` | `5544` |

```cobol
       01 WS-I PIC 99.
       01 WS-D PIC 9.
       01 WS-NEG PIC 9.

       PROCEDURE DIVISION USING LINKED-ITEMS.
           MOVE 0 TO RESULT WS-NEG
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 13
               EVALUATE TRUE
                   WHEN L-TEXT(WS-I:1) = "-"
                       MOVE 1 TO WS-NEG
                   WHEN L-TEXT(WS-I:1) >= "0" AND L-TEXT(WS-I:1) <= "9"
                       MOVE L-TEXT(WS-I:1) TO WS-D
                       COMPUTE RESULT = RESULT * 10 + WS-D
               END-EVALUATE
           END-PERFORM
           IF WS-NEG = 1
               COMPUTE RESULT = 0 - RESULT
           END-IF
           GOBACK.

       END PROGRAM FT3-MONEY-TEXT.
```

Closest known tasks:

- DIGIT-SUM-1 (corpus): Return the sum of digits of n.
- DIGIT-COUNT-1 (corpus): Return the number of digits in n.
- SUM-EVEN-DIGITS-1 (corpus): Return the sum of even digits in n.

## FT3-THOUSANDS-TEXT

number formatting, new kind of logic

Write the whole number VALUE with a comma between groups of three digits, counted from the right. Put a minus sign directly before a negative number and write no other signs, leading zeros or leading spaces.

| Inputs | Expected |
|---|---|
| `VALUE=0` | `"0"` |
| `VALUE=-999` | `"-999"` |
| `VALUE=1000` | `"1,000"` |
| `VALUE=-1000` | `"-1,000"` |
| `VALUE=99999999` | `"99,999,999"` |
| `VALUE=-10203040` | `"-10,203,040"` |
| `VALUE=389111` | `"389,111"` |
| `VALUE=-5818669` | `"-5,818,669"` |
| `VALUE=-35520` | `"-35,520"` |
| `VALUE=1640` | `"1,640"` |
| `VALUE=1191` | `"1,191"` |
| `VALUE=750146` | `"750,146"` |

```cobol
       01 WS-E PIC ---,---,--9.

       PROCEDURE DIVISION USING LINKED-ITEMS.
           MOVE L-VALUE TO WS-E
           MOVE FUNCTION TRIM(WS-E LEADING) TO RESULT
           GOBACK.

       END PROGRAM FT3-THOUSANDS-TEXT.
```

Closest known tasks:

- FT3-LONG-ADD (this test): FIRST and SECOND each hold a whole number of 1 to 24 digits, written from the first position without leading zeros and followed by spaces. Return the exact sum as text, starting at the first position and without leading zeros.
- LTRIM (corpus): Remove leading spaces.
- FT3-BIGGEST-LABEL (this test): Write the first COUNT numbers (1..8), each in 1..999, directly after each other without leading zeros or separators. Choose their order so that the resulting number is as large as possible. Return its digits as text. For example, 3 and 30 give 330.

## FT3-WEIGHTED-CHECK

check digits, new kind of logic

The first COUNT characters of TEXT (1..12) are digits. Starting from the last of these digits and moving left, multiply the digits by 2, 3, 4, 5, 6 and 7, then start again from 2. Add the products. Return the smallest number, zero or more, that must be added to reach a multiple of 11.

| Inputs | Expected |
|---|---|
| `TEXT="0", COUNT=1` | `0` |
| `TEXT="1", COUNT=1` | `9` |
| `TEXT="6", COUNT=1` | `10` |
| `TEXT="1000000", COUNT=7` | `9` |
| `TEXT="999999999999", COUNT=12` | `9` |
| `TEXT="88797082", COUNT=7` | `6` |
| `TEXT="79215308978", COUNT=11` | `0` |
| `TEXT="1252", COUNT=3` | `2` |
| `TEXT="314722549", COUNT=7` | `3` |
| `TEXT="4179175543", COUNT=10` | `1` |
| `TEXT="238969668422", COUNT=9` | `7` |
| `TEXT="667162", COUNT=5` | `1` |

```cobol
       01 WS-I PIC 99.
       01 WS-W PIC 9.
       01 WS-D PIC 9.
       01 WS-S PIC 9(4).

       PROCEDURE DIVISION USING LINKED-ITEMS.
           MOVE 0 TO WS-S
           MOVE 2 TO WS-W
           PERFORM VARYING WS-I FROM L-COUNT BY -1 UNTIL WS-I = 0
               MOVE L-TEXT(WS-I:1) TO WS-D
               COMPUTE WS-S = WS-S + WS-D * WS-W
               ADD 1 TO WS-W
               IF WS-W > 7
                   MOVE 2 TO WS-W
               END-IF
           END-PERFORM
           COMPUTE RESULT = 11 - FUNCTION MOD(WS-S, 11)
           IF RESULT = 11
               MOVE 0 TO RESULT
           END-IF
           GOBACK.

       END PROGRAM FT3-WEIGHTED-CHECK.
```

Closest known tasks:

- FT3-CODE-CHECK-DIGIT (this test): NUMBER has four digits, including leading zeros. Multiply the digits from left to right by 3, 7, 1 and 3 and add the products. Return the digit in 0..9 that must be added to that sum to reach a multiple of 10.
- DIGIT-COUNT-1 (corpus): Return the number of digits in n.
- DIGIT-SUM-1 (corpus): Return the sum of digits of n.

## FT3-FRACTION-SUM

fractions, new kind of logic

Add the fractions A/B and C/D. The numerators can be negative and the denominators are positive. Return the sum in lowest terms, with the numerator in RESULT(1) and a positive denominator in RESULT(2). A sum of zero is 0/1.

| Inputs | Expected |
|---|---|
| `A=1, B=2, C=1, D=2` | `[1, 1]` |
| `A=1, B=2, C=-1, D=2` | `[0, 1]` |
| `A=1, B=6, C=1, D=3` | `[1, 2]` |
| `A=-5, B=4, C=1, D=4` | `[-1, 1]` |
| `A=0, B=9, C=0, D=7` | `[0, 1]` |
| `A=-31, B=2, C=-19, D=3` | `[-131, 6]` |
| `A=-31, B=13, C=19, D=15` | `[-218, 195]` |
| `A=6, B=22, C=-11, D=18` | `[-67, 198]` |
| `A=-39, B=5, C=15, D=16` | `[-549, 80]` |
| `A=-8, B=2, C=24, D=29` | `[-92, 29]` |
| `A=29, B=16, C=13, D=30` | `[539, 240]` |
| `A=17, B=20, C=17, D=6` | `[221, 60]` |

```cobol
       01 WS-X PIC 9(9).
       01 WS-Y PIC 9(9).
       01 WS-T PIC 9(9).

       PROCEDURE DIVISION USING LINKED-ITEMS.
           COMPUTE RESULT(1) = L-A * L-D + L-C * L-B
           COMPUTE RESULT(2) = L-B * L-D
           COMPUTE WS-X = FUNCTION ABS(RESULT(1))
           MOVE RESULT(2) TO WS-Y
           PERFORM UNTIL WS-Y = 0
               COMPUTE WS-T = FUNCTION MOD(WS-X, WS-Y)
               MOVE WS-Y TO WS-X
               MOVE WS-T TO WS-Y
           END-PERFORM
           DIVIDE WS-X INTO RESULT(1)
           DIVIDE WS-X INTO RESULT(2)
           GOBACK.

       END PROGRAM FT3-FRACTION-SUM.
```

Closest known tasks:

- FT3-WHOLE-FROM-PARTS (this test): Add the fractions A/B and C/D, whose denominators are positive. Return how many whole units the exact sum contains, ignoring the part of a unit that is left.
- V3-0403 (training v3.3): Process the first SIZE events in order (0..12), starting with START in 0..10. Event amounts range from -9 to 9 and LIMIT is in 2..12. Add each event amount to the current balance, then replace negative balances by zero. Return the lowest balance including START.
- STAT-HIST002 (training v2): Count the first L-COUNT values in four histogram bins. The bins are values below 10, 10 through 19, 20 through 29, and 30 or more. Negative values go in the first bin. Put the counts in RESULT(1) through RESULT(4).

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

## FT3-LAST-CHAIR

elimination circle, new kind of logic

PEOPLE players sit in a circle and are numbered from 1. Counting starts at player 1 and goes up in number, wrapping around. Every STEP-th counted player leaves at once, and the count restarts from one at the next player still seated. Return the number of the last player left. Both inputs are positive.

| Inputs | Expected |
|---|---|
| `PEOPLE=1, STEP=5` | `1` |
| `PEOPLE=6, STEP=1` | `6` |
| `PEOPLE=2, STEP=2` | `1` |
| `PEOPLE=7, STEP=3` | `4` |
| `PEOPLE=41, STEP=3` | `31` |
| `PEOPLE=36, STEP=9` | `7` |
| `PEOPLE=9, STEP=6` | `7` |
| `PEOPLE=6, STEP=8` | `3` |
| `PEOPLE=55, STEP=10` | `34` |
| `PEOPLE=59, STEP=7` | `5` |
| `PEOPLE=34, STEP=8` | `33` |
| `PEOPLE=13, STEP=9` | `11` |

```cobol
       01 WS-SIZE-NOW PIC 99.
       01 WS-POS PIC 9(4).

       PROCEDURE DIVISION USING LINKED-ITEMS.
           MOVE 0 TO WS-POS
           PERFORM VARYING WS-SIZE-NOW FROM 2 BY 1
               UNTIL WS-SIZE-NOW > L-PEOPLE
               COMPUTE WS-POS =
                   FUNCTION MOD(WS-POS + L-STEP, WS-SIZE-NOW)
           END-PERFORM
           COMPUTE RESULT = WS-POS + 1
           GOBACK.

       END PROGRAM FT3-LAST-CHAIR.
```

Closest known tasks:

- CIRCLE-AREA (corpus): Return the area of a circle.
- CTR-VOWEL (corpus): Insert '*' around each vowel.
- FT3-SNAKE-SEAT (this test): Seats are numbered from 1 with WIDTH seats in each row. Odd rows are numbered from left to right and even rows from right to left. Return the column of seat SEAT, counted from 1 at the left.

## FT3-RALLY-GAMES

game scoring, new kind of logic

The first COUNT characters of TEXT (0..24) are A or B and name the winner of each point. A player wins a game with at least 5 points and a lead of at least 2 points, and then both scores return to zero. Return 1000 times the games won by A, plus 100 times the games won by B, plus 10 times A's points in the unfinished game, plus B's points in it. Both scores in the unfinished game are below 10.

| Inputs | Expected |
|---|---|
| `TEXT="A", COUNT=0` | `0` |
| `TEXT="AAAAA", COUNT=5` | `1000` |
| `TEXT="AAAABBBBAA", COUNT=10` | `1000` |
| `TEXT="AAAABBBBAB", COUNT=10` | `55` |
| `TEXT="BBBBBBBBBB", COUNT=10` | `200` |
| `TEXT="BABAAAAAABAAAAABAAB", COUNT=16` | `2021` |
| `TEXT="AABAAAAABAAABAAB", COUNT=15` | `2021` |
| `TEXT="AABBAAAABAABAA", COUNT=11` | `1031` |
| `TEXT="BAABBBBBBBBBAA", COUNT=12` | `200` |
| `TEXT="AAAABBAABB", COUNT=8` | `1010` |
| `TEXT="ABBBABABABBAAB", COUNT=14` | `133` |
| `TEXT="AABABBAAABABBABA", COUNT=16` | `1044` |

```cobol
       01 WS-I PIC 99.
       01 WS-A PIC 99.
       01 WS-B PIC 99.

       PROCEDURE DIVISION USING LINKED-ITEMS.
           MOVE 0 TO RESULT WS-A WS-B
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > L-COUNT
               IF L-TEXT(WS-I:1) = "A"
                   ADD 1 TO WS-A
               ELSE
                   ADD 1 TO WS-B
               END-IF
               IF WS-A >= 5 AND WS-A >= WS-B + 2
                   ADD 1000 TO RESULT
                   MOVE 0 TO WS-A WS-B
               END-IF
               IF WS-B >= 5 AND WS-B >= WS-A + 2
                   ADD 100 TO RESULT
                   MOVE 0 TO WS-A WS-B
               END-IF
           END-PERFORM
           COMPUTE RESULT = RESULT + 10 * WS-A + WS-B
           GOBACK.

       END PROGRAM FT3-RALLY-GAMES.
```

Closest known tasks:

- V3-0019 (training v3.3): The measurement is A times B plus C. It qualifies when it is below EDGE. Return 1 if it qualifies and 0 otherwise. A, B and C are signed integers in -50..50 and EDGE is in -3000..3000.
- V3-0020 (training v3.3): The measurement is A times B plus C. It qualifies when it is at or below EDGE. Return 1 if it qualifies and 0 otherwise. A, B and C are signed integers in -50..50 and EDGE is in -3000..3000.
- V3-0027 (training v3.3): The measurement is A times B plus C. It qualifies when it is below EDGE. Return the edge if it qualifies and 0 otherwise. A, B and C are signed integers in -50..50 and EDGE is in -3000..3000.

## FT3-CLOCK-GAP

time text, new kind of logic

FROM and UNTIL are times on a 24-hour clock, written as HH:MM. Return how many minutes pass from FROM until the clock next shows UNTIL. The gap can cross midnight. If both times are equal, a full day passes.

| Inputs | Expected |
|---|---|
| `FROM="09:30", UNTIL="09:30"` | `1440` |
| `FROM="23:59", UNTIL="00:00"` | `1` |
| `FROM="00:00", UNTIL="23:59"` | `1439` |
| `FROM="08:15", UNTIL="17:05"` | `530` |
| `FROM="10:09", UNTIL="10:10"` | `1` |
| `FROM="03:52", UNTIL="05:01"` | `69` |
| `FROM="16:34", UNTIL="01:13"` | `519` |
| `FROM="23:32", UNTIL="22:59"` | `1407` |
| `FROM="18:42", UNTIL="07:25"` | `763` |
| `FROM="05:06", UNTIL="00:20"` | `1154` |
| `FROM="14:06", UNTIL="22:46"` | `520` |
| `FROM="14:31", UNTIL="23:30"` | `539` |

```cobol
       01 WS-H PIC 99.
       01 WS-M PIC 99.
       01 WS-A PIC S9(4).
       01 WS-B PIC S9(4).

       PROCEDURE DIVISION USING LINKED-ITEMS.
           MOVE L-FROM(1:2) TO WS-H
           MOVE L-FROM(4:2) TO WS-M
           COMPUTE WS-A = WS-H * 60 + WS-M
           MOVE L-UNTIL(1:2) TO WS-H
           MOVE L-UNTIL(4:2) TO WS-M
           COMPUTE WS-B = WS-H * 60 + WS-M
           COMPUTE RESULT = WS-B - WS-A
           IF RESULT <= 0
               ADD 1440 TO RESULT
           END-IF
           GOBACK.

       END PROGRAM FT3-CLOCK-GAP.
```

Closest known tasks:

- FT3-CLOCK-LABEL (this test): A clock shows MINUTES minutes after midnight (0..1439). Move it by SHIFT minutes, which can be negative, wrapping at midnight. Return the new time as HH:MM on a 24-hour clock with two digits in both parts.
- FT3-TWELVE-HOUR (this test): Convert a time given as HOUR (0..23) and MINUTE (0..59) to a 12-hour clock. Return the hour without a leading zero, a colon, two digits for the minutes, one space and AM or PM. Midnight is 12:00 AM and noon is 12:00 PM.
- REPEAT-TO-LEN (corpus): Repeat string until it reaches width.

## FT3-COLUMN-LETTERS

positional codes, new kind of logic

Spreadsheet columns are named A, B and so on through Z, then AA, AB and so on through AZ, BA and so on through ZZ, then AAA. Return the name of column NUMBER, counted from 1. NUMBER is in 1..18278 and the name has at most three letters.

| Inputs | Expected |
|---|---|
| `NUMBER=1` | `"A"` |
| `NUMBER=26` | `"Z"` |
| `NUMBER=27` | `"AA"` |
| `NUMBER=52` | `"AZ"` |
| `NUMBER=702` | `"ZZ"` |
| `NUMBER=703` | `"AAA"` |
| `NUMBER=18278` | `"ZZZ"` |
| `NUMBER=14833` | `"UXM"` |
| `NUMBER=9534` | `"NBR"` |
| `NUMBER=679` | `"ZC"` |
| `NUMBER=276` | `"JP"` |
| `NUMBER=13914` | `"TOD"` |

```cobol
       01 WS-N PIC 9(5).
       01 WS-R PIC 9(5).
       01 WS-NAME PIC X(3).
       01 WS-ABC PIC X(26).

       PROCEDURE DIVISION USING LINKED-ITEMS.
           MOVE "ABCDEFGHIJKLMNOPQRSTUVWXYZ" TO WS-ABC
           MOVE SPACES TO RESULT
           MOVE L-NUMBER TO WS-N
           PERFORM UNTIL WS-N = 0
               SUBTRACT 1 FROM WS-N
               DIVIDE WS-N BY 26 GIVING WS-N REMAINDER WS-R
               MOVE RESULT TO WS-NAME
               MOVE WS-ABC(WS-R + 1:1) TO RESULT(1:1)
               MOVE WS-NAME(1:2) TO RESULT(2:2)
           END-PERFORM
           GOBACK.

       END PROGRAM FT3-COLUMN-LETTERS.
```

Closest known tasks:

- RLE (corpus): Run-length encode: 'aaa' -> 'a3'.
- FT3-PLATE-SWAP (this test): A licence plate has three letters, a hyphen and four digits, such as ABC-1234. Return the four digits, then a hyphen, then the three letters in reverse order.
- MAX-THREE (corpus): Return the largest of three integers.
