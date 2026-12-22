# V3.3 experiment: what we are doing and why

This report describes the V3.3 experiment in detail. The models are trained and scored on development. **The final test has not run yet.** The finished V2 experiment has its own [report](REPORT.md).

[Run log](RUN_LOG_V33.md) · [Replication guide](REPLICATE_V33.md) · [Final test](FINAL_TEST_V3.md)

## Summary

- **Question:** does the new training data (V3.3) help MiniPLE write COBOL programs that work, compared with the V2 data?
- **Starting point:** V2 taught the model to write programs that compile, but none of its answers solved a task of the old final test (0 of 50).
- **Main measure:** Pass@1, the share of tasks where the single answer compiles and passes every case.
- **Main comparison:** V3.3 against V2 family sampling on 100 new tasks that no model has seen.
- **Result so far:** on development, V3.3 solves **fewer** tasks than V2 with every seed (2, 23 and 3 of 260, against 31, 30 and 28), and fewer of its programs compile.
- **Fixed before training:** the test, the cases, the scoring rules, the seeds and the models to compare.

## Why another experiment

On the old final test, the main V2 model compiled 32 of 50 programs and solved none. On development it solved 32 of 260 tasks, but 26 of them belong to one family of almost identical tasks. The model had learned the form of a COBOL answer more than how to solve problems.

V2 also showed limits in how we measured:

- **The old test cannot guide us again.** We had studied its results, and they influenced the V3 data.
- **Development had few cases.** Most tasks had two, so a wrong program could pass by luck.
- **Pass@1 alone says little when it is close to zero.** It does not show whether a model is getting closer to a solution.

## Training data

| | V2 | V3.3 |
|---|---:|---:|
| Examples | 1,567 | 3,500 |
| Task families | 594 | 1,274 |
| Input positions used in training | 1,648,930 | 2,444,186 |
| Assistant targets used in training | 730,125 | 1,143,416 |
| Order | Random, with repetition | Every example exactly once |

V3.3 has more kinds of tasks, fewer repetitions and corrected solutions. Its families do not appear in development. [How V3.3 was built](DATA.md#training-with-v33)

Data, order and amount of training all change between V2 and V3.3. A difference between the models therefore belongs to the **whole recipe**, not to the data alone.

## Training

We start from the official MiniPLE 50B model, which has 146.5 million parameters, and train all its weights. The loss counts only the tokens of the answer.

- **Schedule:** one pass over the 3,500 examples, one example per family in each round, 16 examples per update, 219 updates.
- **Optimizer:** AdamW, newly created for each run. The learning rate rises to 5e-5 over the first 5% of the updates and then falls to 5e-6.
- **Selection:** four checkpoints per run. We keep the one with the lowest loss on the development answers.
- **Seeds:** 1337, 1338 and 1339. Three runs show how much the result changes by chance.
- **Hardware:** Modal A10G with 24 GB, as in V2.

## How we measure

### Final test V3

The test has 100 new tasks: 30 easy, 40 medium and 30 hard. Each has 12 hidden cases. In 70 tasks the kind of logic is common in the V3.3 training data, and in 30 it is not.

We froze it on 2026-12-22, before training, together with the scripts that score the answers. Each planned model runs on it once.

**Who wrote it.** Claude wrote the tasks, the solutions and the Python functions at Luca's request, after reading the training data to avoid copying it. A separate Claude review solved all 100 tasks again from their descriptions, and its corrections were applied. Luca read some of the tasks and approved them. No person or independent reviewer has checked every task. [Details and checks](FINAL_TEST_V3.md)

### Development v2.2

Development has 260 tasks in 105 families. We use it to select checkpoints and study mistakes. The tasks have not changed since V2, but every task now has at least 10 cases instead of 2.

| | v2.1 | v2.2 |
|---|---:|---:|
| Cases | 920 | 2,883 |
| Tasks that a program without logic solves | 17 | 5 |
| Cases that such a program passes, average per task | 51% | 19% |

A Python function calculated the new results, and all 260 reference solutions pass them. To test the cases themselves, we made 3,273 wrong versions of the solutions with one small mistake each. The old cases reject 2,467 and the new set 2,688.

One V2 answer shows why this matters. For the volume of a cone, the model wrote a formula that ignores the height. It passed because both old cases had a height of 3, where the mistake cancels out. The new cases reject it.

### Metrics

- **Pass@1** is the main result.
- **Six steps** show where an answer stops: correct format, compiles, runs, reacts to the input, beats the best program without logic, passes every case.
- **Adjusted pass rate** gives partial credit only for cases beyond what a program without logic passes. Such a program always returns the same answer or copies one input.
- **Groups:** results by level, by kind of logic and by family. We compare familiar and new kinds of logic within the same level.

[Definitions](EXPERIMENT.md#read-the-stepwise-metrics)

### Comparing two models

Both models answer the same tasks, so we count the tasks that only one of them solves. We report the difference in Pass@1 with a 95% interval and an exact p-value. On 100 tasks, a model must win at least 6 tasks and lose none for a p-value below 0.05. A smaller difference is not evidence of improvement.

### General ability

Training on COBOL can make the model worse at other things. We measure the course validation loss and four benchmarks (HellaSwag, PIQA, ARC-Easy and ARC-Challenge) before and after training.

## Results

### Training

| Seed | Selected checkpoint | Lowest development loss | V2 family, same seed | GPU time |
|---|---|---:|---:|---:|
| 1337 | `step-168.pt` | 0.3116 | 0.2458 | 324 s |
| 1338 | `step-219.pt` | 0.3214 | 0.2506 | 328 s |
| 1339 | `step-168.pt` | 0.3218 | 0.2680 | 322 s |

The three runs behave alike. The loss falls from 1.9051 to about 0.32 by the middle of training and then changes little.

**V3.3 has a higher development loss than V2 with every seed.** Its answers are therefore less close to the wording of our solutions. This does not say whether the programs work, which only the test cases can show. We do not know the reason for the difference yet.

### Development v2.2

V2 answers were scored again on the new cases, without generating new ones.

| Model | Pass@1 | Compiles | Beats trivial | Adjusted pass rate | Mean family pass rate |
|---|---:|---:|---:|---:|---:|
| Base | 0/260 | 0 | 0 | 0.0% | 0.0% |
| V2 family, seed 1337 | 31/260 | 220 | 35 | 12.4% | 4.3% |
| V2 family, seed 1338 | 30/260 | 213 | 33 | 11.7% | 4.3% |
| V2 family, seed 1339 | 28/260 | 212 | 31 | 11.2% | 3.8% |
| V2 row | 10/260 | 151 | 9 | 3.5% | 3.1% |
| V3.3, seed 1337 | 2/260 | 147 | 7 | 1.5% | 1.4% |
| V3.3, seed 1338 | 23/260 | 141 | 25 | 9.1% | 4.0% |
| V3.3, seed 1339 | 3/260 | 147 | 6 | 1.3% | 2.4% |

The adjusted pass rate leaves out the 5 tasks that a program without logic solves.

#### What the development results say

**Most of the lost tasks belong to one family.** `DEC-ADD` asks 26 times to add two decimal numbers. V2 solves 25 or 26 of them, and V3.3 solves 0, 17 and 0. Outside this family both recipes solve very little: V3.3 solves 2, 6 and 3 tasks, and V2 solves 5, 4 and 3.

**The drop is not only in that family.** V3.3 programs compile in 141 to 147 tasks, against 212 to 220 for V2. With seed 1337, the most common errors are variables that were never declared and loops that were never closed.

**V3.3 writes loops where none are needed.** The solutions of 111 development tasks have no loop. V3.3 adds one in 94, 56 and 54 of them, and V2 in 7, 12 and 7. For example, to add two numbers, seed 1337 writes three loops and never adds them.

**A likely reason is the mix of training examples.** V3.3 added many longer exercises:

| Examples with | V2 | V3.3 | Development |
|---|---:|---:|---:|
| A solution of 8 lines or fewer | 36% | 6% | 33% |
| A solution without loops | 38% | 17% | 43% |

This explanation fits the results, but we have not tested it. A test would train on data with more short exercises and change nothing else.

**The seeds differ a lot.** V3.3 goes from 2 to 23 tasks, almost entirely because of `DEC-ADD`. V2 went from 28 to 31. A single seed says little about this recipe.

### Final test V3

| Model | Pass@1 | Compiles | Beats trivial | Adjusted pass rate |
|---|---:|---:|---:|---:|
| Base | not run yet | | | |
| V2 family | not run yet | | | |
| V2 row | not run yet | | | |
| V3.3, seed 1337 | not run yet | | | |

### General ability

| Model | Validation loss | HellaSwag | PIQA | ARC-Easy | ARC-Challenge |
|---|---:|---:|---:|---:|---:|
| Base | 2.7995 | 39.14 | 68.01 | 58.42 | 27.99 |
| V2 family | 3.2912 | 38.73 | 65.51 | 56.61 | 31.57 |
| V2 row | 3.1944 | 39.09 | 67.14 | 57.45 | 29.69 |
| V3.3, seed 1337 | 3.4814 | 39.01 | 66.65 | 56.99 | 29.78 |

The validation loss rises more than with V2, so V3.3 moves further from the base model. The four benchmarks stay within two points of the base model.

## Limits

- **One change is not isolated.** Data, order and amount of training change together.
- **The test comes from the same source as the data.** Claude wrote both the training tasks and the test, so the test may favor a familiar style. We checked it for copies and close tasks.
- **The new metrics came after V2.** We chose them after seeing the V2 results, so on V2 answers they only describe. For V3.3 they were fixed before training.
- **Development is uneven.** Three families hold 76 of the 260 tasks. Read the mean family pass rate next to Pass@1.
- **One seed takes the final test.** The other two show the variation on development only.

## Decisions

| Date | Decision | Reason |
|---|---|---|
| 2026-12-22 | Write a new final test of 100 tasks | The old one had been studied and is too small |
| 2026-12-22 | Use seed 1337 for the final test, chosen in advance | Picking the best of three would favor V3.3 |
| 2026-12-22 | Add steps and the adjusted pass rate | Pass@1 near zero hides progress |
| 2026-12-22 | Leave a task out of the adjusted rate when a program without logic solves it | The rate has no meaning there |
| 2026-12-22 | Freeze the test and the rules before training | The results cannot influence them |
| 2026-12-22 | Add development cases and keep v2.1 unchanged | Fewer lucky passes, and the V2 numbers stay comparable |
