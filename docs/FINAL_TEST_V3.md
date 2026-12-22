# Final test V3 (draft)

This is a new final test for the models trained on V3.3. **It is a draft: do not run any model on it.** The team reviews it first, then we freeze it, and only then does training start.

## What it contains

| Level | Tasks | Kinds of logic in V3.3 | Other kinds |
|---|---|---|---|
| Easy: one formula or condition | 30 | 24 | 6 |
| Medium: one loop or one value carried along | 40 | 28 | 12 |
| Hard: nested loops, queues, parsing, planning | 30 | 18 | 12 |
| Total | 100 | 70 | 30 |

The other kinds of logic are more common among the hard tasks, so the two groups are compared within each level and not only overall.

Each task has a prompt, a COBOL solution and 12 hidden cases, so there are 1,200 cases. Half of the prompts show one worked example, in equal parts within each level and group. The files are in [`dati/test-finale/v3-bozza/`](../dati/test-finale/v3-bozza).

## Who wrote it

Claude wrote the tasks, the COBOL solutions and the Python functions at Luca's request. Claude had read the training data to avoid copying it. The report must state both facts. No person has reviewed the tasks yet.

## What has been checked

- **Expected results.** A separate Python function calculates them. Where it was natural, it uses a different method from the COBOL solution.
- **Solutions.** All 100 compile with GnuCOBOL 3.2 and pass the 1,200 hidden cases. They also agree with Python on 6,000 extra random cases that are not part of the test.
- **Trivial programs.** A fixed answer or a copy of one input passes at most 4 of the 12 cases of any task. The general limit is 40% of the cases. A yes/no task may reach 50%, with an even number of cases split equally between the two answers. This draft has no yes/no tasks, and the report must say so.
- **Wrong solutions.** We made 2,070 copies of the solutions with one small mistake each, such as `<` changed to `<=`. The hidden cases reject 1,897 and 26 do not compile. The other 147 give the same results on all hidden and extra cases. Claude read this list and found only changes that do not alter the result. They are listed under `same_results` in [verifica.json](../dati/test-finale/v3-bozza/verifica.json).
- **Overlap.** Every task was compared with the source corpus, training V2, training V3.3, development V2.1, final test V2, COBOLEval and the other new tasks. No code or description passes the similarity limits used for V2. COBOLEval gave 8 warnings, all caused by the common words "multiply", "longest" and "compare" in a description.
- **Close tasks, read one by one.** A spiral walk through a grid was too close to a training task and was replaced. These pairs remain because the rules differ:
  - `ZIGZAG-TOTAL` skips zeros before it alternates signs, while `LST-ALTSUM` in training alternates by position.
  - `REST-DAY-TRADES` allows many trades with a pause, while `HA-PROFIT-01` in training allows one trade.
  - `ROVER-FACING` turns and skips blocked moves, while `FNL-GRID-ROBOT` in the old test finds the first step that leaves the field.
- **Length.** Every prompt fits with 1,024 new tokens in the 2,048-token window.

## How to review it

Read the pages for [easy](../dati/test-finale/v3-bozza/revisione-easy.md), [medium](../dati/test-finale/v3-bozza/revisione-medium.md) and [hard](../dati/test-finale/v3-bozza/revisione-hard.md) tasks. Each one shows the description, the cases, the solution and the closest known tasks. For each task, check that:

1. The description allows only one answer for every input.
2. A few expected results are right when you work them out by hand.
3. The level is right.
4. The task does not repeat one you know from training.

Write down the task name and the problem. Do not show the tasks to anyone who works on the training data.

## Change a task and check again

The tasks are in `esercizi_v3_facili.py`, `esercizi_v3_medi.py` and `esercizi_v3_difficili.py`. The draft folder is generated from them, so change the sources, remove the old draft and run:

```bash
modal run scripts/modal_app.py::check_final_test --out replications/test-v3/evidence-new.json
python dati/test-finale/verifica_v3.py --evidence replications/test-v3/evidence-new.json --out-dir dati/test-finale/v3-bozza
python -m unittest tests.test_finale_v3
```

The first command takes about a minute. The second stops with a list of problems if any rule fails.

## Freeze it

After the review:

1. Export the reviewed version to a new folder and write checksums for the tasks, the cases and the scorer.
2. Add the new test to `genera_cobol.py` and `valuta_cobol.py`.
3. Commit everything before V3.3 training starts.
