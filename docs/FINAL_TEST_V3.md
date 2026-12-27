# Final test V3

This is a new final test for the models trained on V3.3. **It was frozen on 2026-12-22, before V3.3 training, and used on 2026-12-23.** Five models ran on it once, after development scoring, and none solved a task. [Results](REPORT_V33.md#final-test-v3-1) On 2026-12-27 two of them ran on it again with 10 sampled answers per task, as an exploratory follow-up, and still solved none. [Pass@k](REPORT_V33.md#pass5-and-pass10) Four models were planned. On 2026-12-23, before the test ran, Luca approved a fifth: V3.3 trained in random order. [Reason and rules](RUN_LOG_V33.md)

## What it contains

| Level | Tasks | Kinds of logic in V3.3 | Other kinds |
|---|---|---|---|
| Easy: one formula or condition | 30 | 24 | 6 |
| Medium: one loop or one value carried along | 40 | 28 | 12 |
| Hard: nested loops, queues, parsing, planning | 30 | 18 | 12 |
| Total | 100 | 70 | 30 |

The other kinds of logic are more common among the hard tasks, so the two groups are compared within each level and not only overall. Levels are a judgement: four medium tasks still use a short nested loop (`DIGIT-ROUNDS`, `SPACED-PAIR`, `CLEAR-VIEW` and `LETTER-VARIETY`).

Each task has a prompt, a COBOL solution and 12 hidden cases, so there are 1,200 cases. Half of the prompts show one worked example, in equal parts within each level and group. The files are in [`dati/test-finale/v3/`](../dati/test-finale/v3).

## Who wrote and reviewed it

Claude wrote the tasks, the COBOL solutions and the Python functions at Luca's request. Claude had read the training data to avoid copying it. A separate Claude review then implemented every task again from its description, without using the author's functions. All 1,200 expected results and all 50 worked examples matched. Luca read some of the tasks. The report must state who wrote the test and who reviewed it, and that no person or independent reviewer has checked every task.

The [review](https://claude.ai/artifact/TNPZ8DBcm3LpWpWJR1rsiN) asked for these changes, all applied:

- **Text.** `LIFT-SECONDS` now says what to return. The worked example of `TRIP-FUEL` no longer puts a number in quotes. `SNAKE-SEAT` and `SALES-BONUS` are worded more clearly.
- **Wrong answers that passed.** One new case each in `RECORD-JUMPS` and `ABOVE-AVERAGE` rejects a wrong program that used to pass all 12.
- **Shortcuts.** In `SPLIT-BILL`, `ZIGZAG-TOTAL`, `SPACED-PAIR`, `EXTREME-GAP`, `REST-DAY-TRADES` and `RECENT-PAGES`, the solution of a simpler training task passed 6 or 7 cases and now passes at most 4. In `EVEN-SPLIT`, a common shortcut passed 11 and now passes 8.
- **Levels.** `BOUNCE-SUM`, `ROVER-FACING` and `BANK-CODE` moved to medium. `MAGNITUDE-ORDER`, `RATE-LIMITER` and `XOR-ROW` moved to hard.

The 23 replacement cases are in [casi_revisione_v3.jsonl](../dati/test-finale/casi_revisione_v3.jsonl). The builder recalculates their results in Python.

## What has been checked

- **Expected results.** A separate Python function calculates them. Where it was natural, it uses a different method from the COBOL solution.
- **Solutions.** All 100 compile with GnuCOBOL 3.2 and pass the 1,200 hidden cases. They also agree with Python on 6,000 extra random cases that are not part of the test.
- **Trivial programs.** A fixed answer or a copy of one input passes at most 4 of the 12 cases of any task. The general limit is 40% of the cases. A yes/no task may reach 50%, with an even number of cases split equally between the two answers. The test has no yes/no tasks, and the report must say so.
- **Wrong solutions.** We made 2,070 copies of the solutions with one small mistake each, such as `<` changed to `<=`. The hidden cases reject 1,897 and 26 do not compile. The other 147 give the same results on all hidden and extra cases. Claude read this list and found only changes that do not alter the result. The list is the same after the review. They are listed under `same_results` in [verifica.json](../dati/test-finale/v3/verifica.json).
- **Overlap.** Every task was compared with the source corpus, training V2, training V3.3, development V2.1, final test V2, COBOLEval and the other new tasks. No code or description passes the similarity limits used for V2. COBOLEval gave 8 warnings, all caused by the common words "multiply", "longest" and "compare" in a description.
- **Close tasks, read one by one.** A spiral walk through a grid was too close to a training task and was replaced. These pairs remain because the rules differ:
  - `ZIGZAG-TOTAL` skips zeros before it alternates signs, while `LST-ALTSUM` in training alternates by position.
  - `REST-DAY-TRADES` allows many trades with a pause, while `HA-PROFIT-01` in training allows one trade.
  - `ROVER-FACING` turns and skips blocked moves, while `FNL-GRID-ROBOT` in the old test finds the first step that leaves the field.
- **Length.** Every prompt fits with 1,024 new tokens in the 2,048-token window.

## Read the tasks

The pages for [easy](../dati/test-finale/v3/revisione-easy.md), [medium](../dati/test-finale/v3/revisione-medium.md) and [hard](../dati/test-finale/v3/revisione-hard.md) tasks show each description with its cases, its solution and the closest known tasks. Do not show them to anyone who works on the training data.

## What is frozen

Luca read some of the tasks and approved the freeze on 2026-12-22. [`manifest-v3.json`](../dati/test-finale/v3/manifest-v3.json) holds SHA-256 checksums for:

- **The test**: prompts, hidden cases, solutions, labels and review pages.
- **Its sources**: the task files, the builder, the checker and the data used for the overlap comparison.
- **The rules**: the scripts that generate the answers, score them and compare two models.

`python3 scripts/verifica_progetto.py` fails if any of these files changes.

## If a mistake is found later

Do not edit `v3/`. The models have run on it, so report the mistake in the [run log](RUN_LOG_V33.md) and keep the published numbers. These commands rebuild and check the test from its sources:

```bash
modal run scripts/modal_app.py::check_final_test --out replications/test-v3/evidence-new.json
python dati/test-finale/verifica_v3.py --evidence replications/test-v3/evidence-new.json --out-dir replications/test-v3/rebuilt
```

The first command takes about a minute. The second stops with a list of problems if any rule fails.
