# Why text results failed on development

All five archived comparisons scored **0 of 45 text tasks** on development V2.1. In the main family-sampling run, 31 completions compiled and then failed the functional tests. Fixing compilation alone would leave those 31 tasks unresolved. The archived results show several failure modes and cannot establish a single cause.

## Where the attempts failed

Each row accounts for the same 45 tasks across 18 families. A task passes only if every case passes. The last three columns count individual cases for compiled programs.

| Archived run | Assembly failed | Compilation failed | Compiled but failed tests | Tasks passed | Wrong output | Execution error | Cases passed |
|---|---:|---:|---:|---:|---:|---:|---:|
| [Base](../runs/base-dev/dev.json) | 45 | 0 | 0 | 0 | 0 | 0 | 0 |
| [Families, seed 1337](../runs/famiglie-dev/dev.json) | 1 | 13 | 31 | 0 | 34 | 28 | 0 |
| [Families, seed 1338](../runs/famiglie-s1338-dev/dev.json) | 0 | 20 | 25 | 0 | 38 | 12 | 0 |
| [Families, seed 1339](../runs/famiglie-s1339-dev/dev.json) | 1 | 14 | 30 | 0 | 52 | 6 | 2 |
| [Rows, corrected run](../runs/righe-fix-dev/dev.json) | 10 | 21 | 14 | 0 | 16 | 12 | 0 |

The [main run's completions](../runs/famiglie-dev/dev.jsonl) show four attempts to use `COMPUTE RESULT =` on an alphanumeric result. For instance, `INVERT-CASE` increments the result as a number and `INT-TO-ROMAN` divides its input by 100. No text reference in training V2 or development does this. Other errors include an unterminated literal in `ACRONYM`. Even a compiled answer can follow the wrong rule. In `CSV-LAST-2-0`, the generated code writes a closing parenthesis when it encounters a comma. The [scorer](../scripts/valuta_cobol.py) records only the case status for execution failures, so we cannot assign each one a cause from this archive.

## Prompts, field layouts and references

We selected tasks by the declaration of `RESULT`, including both `PIC X` and `PIC X(n)`. Only the V2 column describes training for the archived runs.

| Measure | Training V2 | Dev V2.1 | Training V3.2.1 | Training V3.3 |
|---|---:|---:|---:|---:|
| Text tasks | 248 | 45 | 370 | 426 |
| Families with text tasks | 98 | 18 | 133 | 151 |
| Result width 50 | 155 | 34 | 155 | 211 |
| Result width 100 | 30 | 5 | 30 | 46 |
| Median assistant tokens | 329 | 299 | 346.5 | 339.5 |
| References containing `MOVE SPACES TO RESULT` | 213 | 44 | 335 | 391 |
| References using a result substring | 175 | 32 | 297 | 353 |

The opening instruction is identical throughout. The example marker `>>>` occurs in 243 of 248 V2 text prompts and all 45 development prompts. Of the 45 development tasks, 29 have an exact match for the full `LINKED-ITEMS` declaration in V2 training. Width 20, used by one development task, is absent from training. The common widths and substring syntax were well represented. These checks give little evidence for a general template mismatch. They leave room for differences in individual operations and combinations of fields.

## What V3.3 changes

We replaced 16 repeated word-capitalization tasks and added 72 text tasks in 18 families. The net increase is 56. Variants share an interface while changing the operation. They exercise character selection, paired strings, section boundaries and runs of characters. Tests include empty strings, padding and full-width inputs. This is a coverage choice. We have no V3.3 model results yet.

After training, compare the same 45 tasks by assembly, compilation, case outcomes and full-task passes. Keep the overall development score alongside this diagnostic slice. Development informed the design, and the original final test has also been examined.

## Reproduce the tables

Run the [audit](../dati/preparazione/analizza_testo.py) from the repository root with Python 3. It reads frozen rows and archived predictions without executing generated COBOL.

```bash
python3 dati/preparazione/analizza_testo.py
```
