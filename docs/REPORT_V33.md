# V3.3 experiment: what we are doing and why

This report describes the V3.3 experiment in detail. The models are trained and scored on development and on the final test. **No model solves a task of the final test.** The finished V2 experiment has its own [report](REPORT.md).

[Run log](RUN_LOG_V33.md) · [Replication guide](REPLICATE_V33.md) · [Final test](FINAL_TEST_V3.md)

## Summary

- **Question:** does the new training data (V3.3) help MiniPLE write COBOL programs that work, compared with the V2 data?
- **Starting point:** V2 taught the model to write programs that compile, but none of its answers solved a task of the old final test (0 of 50).
- **Main measure:** Pass@1, the share of tasks where the single answer compiles and passes every case.
- **Main comparison:** V3.3 in random order against V2 family sampling on 100 new tasks. The original plan compared V3.3 in the planned order. We changed it after the development results and before the test.
- **Final result:** all five models solve **0 of 100** tasks. The new data does not improve Pass@1. V2 family compiles 73 programs, and V3.3 compiles 32 in the planned order and 29 in random order. [Results](#final-test-v3-1)
- **On development,** the planned V3.3 solves **fewer** tasks than V2 with every seed (2, 23 and 3 of 260, against 31, 30 and 28), and fewer of its programs compile.
- **How solid this is:** the drop in programs that compile is clear. The drop in solved tasks comes almost entirely from one family of 26 near-identical additions.
- **Why:** mostly the order of the exercises. The planned order put most short exercises early. With the same data in random order, V3.3 solves 17, 31 and 30 tasks and about 205 programs compile, close to V2. [Test C](#test-c-the-same-data-in-random-order)
- **More epochs do not help on new tasks.** With three epochs, the model solves more of the exercises it trained on, but not more new development tasks. [Test D](#test-d-three-epochs)
- **Fixed before training:** the test, the cases, the scoring rules, the seeds and four of the five models. V3.3 in random order was added later, before the test.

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

We froze it on 2026-12-22, before training, together with the scripts that score the answers. Each model ran on it once, on 2026-12-23. A second, exploratory run with 10 answers per task followed on 2026-12-27 for [two models](#pass5-and-pass10).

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

**Only the drop in compiled programs is certain.** The 26 additions are almost one task counted 26 times, so we also calculate the interval by family. V3.3 minus V2, over the three seeds:

| Measure | Difference in points | 95% interval, by family |
|---|---:|---|
| Tasks solved | -7.8 | -22.0 to +0.8 |
| Tasks solved without `DEC-ADD` | -0.1 | -1.5 to +1.2 |
| Programs that compile | -26.9 | -36.7 to -14.3 |

The p-values below 0.001 in the run log treat the 26 additions as separate evidence, so they are too strong. `python scripts/analisi_semi.py` prints these numbers.

**The drop is not only in that family.** V3.3 programs compile in 141 to 147 tasks, against 212 to 220 for V2. With seed 1337, the most common errors are variables that were never declared and loops that were never closed.

**V3.3 writes loops where none are needed.** The solutions of 111 development tasks have no loop. V3.3 adds one in 94, 56 and 54 of them, and V2 in 7, 12 and 7. For example, to add two numbers, seed 1337 writes three loops and never adds them.

**A likely reason is the mix of training examples.** V3.3 added many longer exercises:

| Examples with | V2 | V3.3 | Development |
|---|---:|---:|---:|
| A solution of 8 lines or fewer | 36% | 6% | 33% |
| A solution without loops | 38% | 17% | 43% |

The [diagnosis](#why-v33-does-worse) below looks at this in detail.

**The seeds differ a lot.** V3.3 goes from 2 to 23 tasks, almost entirely because of `DEC-ADD`. V2 went from 28 to 31. A single seed says little about this recipe.

### Final test V3

| Model | Pass@1 | Compiles | Beats trivial | Adjusted pass rate |
|---|---:|---:|---:|---:|
| Base | 0/100 | 0 | 0 | 0.0% |
| V2 family | 0/100 | 73 | 1 | 0.5% |
| V2 row | 0/100 | 25 | 0 | 0.0% |
| V3.3, planned order | 0/100 | 32 | 0 | 0.0% |
| V3.3, random order | 0/100 | 29 | 3 | 0.5% |

Every trained model uses seed 1337. V3.3 in random order was added after the development results and before any model ran on the test.

**No model solves a task.** The main comparison is a tie: V3.3 in random order minus V2 family is 0 points, with a 95% interval from -2.7 to +2.7. With 0 of 100, the true rate of one model could still be as high as 3.6%. The test cannot rank the models on Pass@1.

**The programs that compile do not solve the problem.** The best answer passes 7 of 12 cases. Over the whole test, V2 family passes 56 of 1,200 cases and V3.3 in random order passes 33. The best programs without logic would pass 198.

**V2 family compiles far more programs than V3.3.** The gap is 44 tasks against random order and 41 against the planned order, too large to be chance on these tasks. We looked at this after seeing the results, with one seed per recipe, so it describes these models and does not prove a general rule.

**Development did not predict this.** There, random order compiled almost as many programs as V2 with this seed (215 and 220 of 260). Development comes from the same source as the older exercises, and the final test has new tasks. The answers of V3.3 are also longer: the median is 347 tokens, against 146 for V2 family. Longer programs leave more room for mistakes, which may explain part of the gap, but we did not test it.

**The zeros are not a scoring error.** The reference solutions pass all 1,200 cases with the same scorer, and separate code gives the same result on every case that ran.

### Pass@5 and Pass@10

Pass@1 allows one answer. Pass@k is more forgiving: a task counts as solved if at least one of k answers passes every case. We measured it on 2026-12-27, after the final test, to see how much the models gain from more tries.

Each model wrote 10 answers for each of the 260 development tasks, with temperature 0.8 and top-p 0.95. We fixed these settings before any run. Every value comes from the same 10 answers, with the usual formula for Pass@k. [Method](EXPERIMENT.md#passk)

| Development v2.2, seed 1337 | V2 family | V3.3, random order | Difference in points, 95% interval by family |
|---|---:|---:|---|
| One most likely answer, the published Pass@1 | 11.9% | 6.5% | |
| Pass@1, sampled | 6.7% | 3.0% | -3.7 (-9.7 to +0.1) |
| Pass@5 | 14.6% | 10.4% | -4.2 (-10.3 to +0.4) |
| Pass@10 | 17.3% | 14.6% | -2.7 (-6.2 to +0.8) |
| Pass@1 without the 26 additions | 1.6% | 1.1% | -0.5 (-1.7 to +0.2) |
| Pass@5 without the 26 additions | 5.3% | 4.2% | -1.1 (-3.4 to +0.7) |
| Pass@10 without the 26 additions | 8.1% | 6.4% | -1.7 (-5.2 to +1.0) |
| At least one of 10 programs compiles | 95.0% | 96.9% | +1.9 (-1.3 to +6.6) |

**More tries help, but mostly on easy tasks.** V2 solves 45 of 260 tasks at least once, and 26 of them are the near-identical additions. V3.3 solves 38, with 23 additions. The others are mainly one formula or one short loop, such as inches to centimetres or counting zeros, and most of them succeed in only 1 to 3 of the 10 answers.

**V3.3 is still not better than V2.** Its values are lower at every k, but every interval includes zero.

**Compiling is not the main obstacle.** For about 95% of the tasks, at least one of the 10 programs compiles. The logic is what is missing.

**Limits.** There is one seed per model. The sampled Pass@1 is lower than the published one because random choices replace the most likely ones. For each model, two of the tasks solved outside the additions can also be solved by a program without logic.

**On final test V3, 10 tries do not solve any task either.** Luca asked for this second run on 2026-12-27. It is exploratory, because we had already seen the results of the first run. The models and settings are the same as on development.

| Final test V3, 10 answers per task | V2 family | V3.3, random order | Difference in points, 95% interval |
|---|---:|---:|---|
| Pass@1, Pass@5 and Pass@10 | 0% | 0% | |
| One program compiles | 56.1% | 26.0% | -30.1 (-36.3 to -24.2) |
| At least one of 5 compiles | 90.3% | 67.4% | -22.8 (-30.2 to -15.8) |
| At least one of 10 compiles | 94.0% | 83.0% | -11.0 (-19.0 to -4.0) |
| Tasks where an answer beats a program without logic | 7 of 100 | 4 of 100 | |

None of the 1,000 answers of either model passes all 12 cases of a task. The best one passes 7. With 0 of 100 tasks solved, the true rate for 10 tries could still be up to about 3.6%. V2 writes programs that compile more often than V3.3 on these new tasks, while on development the two are equal.

### Do the models generalize?

Very little, but this is only part of the problem. The models also fail on most of the exercises they trained on.

#### Exercises the models had seen

On 2026-12-27 we gave both models 200 training exercises, one per family, drawn at random from those that both had seen. They come from the same older corpus as development, and their solutions have a similar length. The answers use the same generator and scorer as Pass@1. Each exercise has up to 10 cases, 1,885 in total.

| Share of tasks solved, one answer, seed 1337 | V2 family | V3.3, random order |
|---|---:|---:|
| Exercises seen in training, 200 | 17.5% (12.0 to 23.0) | 9.0% (5.0 to 13.0) |
| New development tasks, 234 without the additions | 2.1% (0.4 to 4.5) | 2.6% (0.5 to 5.4) |
| Seen exercises that compile | 89% | 78% |

- **There is a gap between seen and new tasks.** Both models solve a larger share of the exercises they had seen.
- **Even seen exercises mostly fail.** V2 solves 35 of 200 and V3.3 solves 18. The solved ones are mainly short formulas: with a solution longer than 172 tokens, the development median, V2 solves 2 of 102 and V3.3 solves 1. So the models did not learn most of the exercises well enough to write them again.
- **When a model solves a seen exercise, it usually repeats the solution.** 29 of the 35 answers of V2 and 14 of the 18 of V3.3 have the same text as the training solution.
- **V2 had seen these exercises more often.** It read each one 1 to 9 times, with a median of 3, while V3.3 read each one once. This explains at least part of the difference: after three epochs, V3.3 solves 56 of them. [Test D](#test-d-three-epochs)

The intervals draw whole families again. The new inputs are small changes of the original ones, and the training solution gives the expected results. With the original cases alone, V2 passes 40 exercises and V3.3 passes 25. `python scripts/esercizi_visti.py compare` prints these numbers.

#### New tasks by closeness to the training data

On new tasks, the models solve almost only tasks whose solution looks like one they trained on. For each development task, we compared the reference solution with every training solution that the model had seen. Closeness 1 means the same code with other variable names. We made this comparison on 2026-12-27, from the saved answers.

| Closeness to the nearest training solution | Development tasks | V2: solved with one answer | V2: solved within 10 | V3.3 random: solved with one answer | V3.3 random: solved within 10 |
|---|---:|---:|---:|---:|---:|
| Below 0.5 | 88 | 0 | 0 | 0 | 0 |
| 0.5 to 1 | 140 | 4 | 14 | 5 | 13 |
| 1, same code with other names | 32 | 27 | 31 | 12 | 25 |

- **Length does not explain the zeros.** Of the 88 distant tasks, 36 have a solution no longer than the median. Neither model solves any of them.
- **The final test is almost all distant tasks.** On the same scale, 99 of its 100 tasks are below 0.5 for both models, because we removed tasks close to the training data. This fits the zeros there.
- **Many wrong answers copy a training solution.** On development, this holds for 57 of 229 wrong answers of V2 and 82 of 243 of V3.3, apart from the names. Nearly all are short formulas used for the wrong task.
- **Neither check shows that the size of the model is the cause.** We have no larger model trained on the same data. The training data or the amount of training could also limit the models.

Of the 32 tasks in the last row, 26 are the near-identical additions, so that row covers only 7 families. The comparison has one seed per model and was designed after we had seen the results. `python scripts/vicinanza_training.py` prints these numbers.

### General ability

| Model | Validation loss | HellaSwag | PIQA | ARC-Easy | ARC-Challenge |
|---|---:|---:|---:|---:|---:|
| Base | 2.7995 | 39.14 | 68.01 | 58.42 | 27.99 |
| V2 family | 3.2912 | 38.73 | 65.51 | 56.61 | 31.57 |
| V2 row | 3.1944 | 39.09 | 67.14 | 57.45 | 29.69 |
| V3.3, planned order, seed 1337 | 3.4814 | 39.01 | 66.65 | 56.99 | 29.78 |
| V3.3, random order, seed 1337 | 3.5563 | 39.10 | 66.49 | 57.41 | 30.55 |

The validation loss rises more than with V2, so V3.3 moves further from the base model. For both V3.3 models, the four benchmarks stay within 2.6 points of the base model.

The random-order model has the highest validation loss. Its selected checkpoint was trained longer, on 2,444,186 input positions against 1,842,372 for the planned order, so the gap may come from the length of training and not from the order.

## Why V3.3 does worse

We studied the saved answers and ran small tests on CPU, all on development. `python scripts/diagnosi_v33.py` prints the numbers.

### 1. It starts the answer the wrong way

In 81 development tasks the solution needs no variables, so it starts directly with `PROCEDURE DIVISION`. V3.3 usually declares variables instead. It then has to use them, and writes loops that make no sense.

| Model | Training examples that start directly | Tasks started the right way | Chance the model gives to the right start |
|---|---:|---:|---:|
| V2 family, three seeds | 30% to 34% | 79, 75 and 79 of 81 | about 90% |
| V2 row | 32% | 71 of 81 | 83% |
| V3.3, three seeds | 6% to 8% | 13, 42 and 14 of 81 | 44%, 57% and 37% |

The chance is the median over the 81 tasks.

**The first line causes many of the compile errors.** We wrote the correct first line for the model and let it continue. On the 81 tasks, compiled programs rise from 46, 51 and 27 to 76, 79 and 74.

### 2. It has not learned which formula to write

**The right start does not fix the logic.** With that help, V3.3 solves only 3, 23 and 2 of the 81 tasks. On "add two numbers", seeds 1337 and 1339 still solve none of the 26, because they multiply the two numbers in 51 of the 52 answers.

**A likely reason is less practice.** V3.3 saw 71 examples with a single operation, such as `A * B`. V2 family saw about 250, because it repeated each family about four times. Only two exercises in either training set are plain additions.

Practice may not be the whole story. V2 row saw 180 such examples and solved 7 of the 26 additions, against 25 or 26 for V2 family.

### 3. The new exercises did not help the other tasks

Without the three large decimal families, 184 tasks remain. V2 solves 4.0 of them on average and V3.3 solves 3.7. They beat a program without logic in 7.3 and 7.0 tasks. The 2,451 new exercises brought **no visible gain** there.

This holds for development only. Development comes from the same source as the older exercises and has none of the new families, so it cannot show a gain on the new kinds of logic.

### Why the seeds differ

In V3.3 the seed changes only the order of the exercises. The starting weights are the same and the model has no dropout. Three things turn a different order into a very different score:

1. **The first line.** Seed 1338 gives the right start a chance of 60% on the addition tasks, and seeds 1337 and 1339 give it 45% and 38%. The model always picks the most likely option, so a small difference decides almost all 26 tasks together.
2. **The formula.** In tests A and B below, every seed starts all 26 additions the right way, and the score still goes from 1 to 26. There the seeds differ in the formula they write.
3. **The selected checkpoint.** The chance of the right start on the additions moves a lot within one run:

   | Seed | About update 60 | Update 168 | Update 219 |
   |---|---:|---:|---:|
   | 1337 | 37% | 45%, selected | 25% |
   | 1338 | 89% | not measured | 60%, selected |
   | 1339 | 8% | 38%, selected | 54% |

   With seed 1339, the last checkpoint gives the right start more than 50% on 25 of the 26 additions, and the selected one on none. Their development losses are close, 0.3311 and 0.3218. The additions hold 2.5% of the tokens in that loss, so the selection hardly sees them.

Seed 1338 is not a better model in general: outside this family it solves 6 tasks, and the others solve 2 and 3.

### The order of the exercises

The one-pass order takes one exercise per family in each round. Most older families have one or two exercises and most new ones have four, so the older families run out first.

| Part of the training | Examples that start directly | New exercises |
|---|---:|---:|
| First 1,000 examples | 14% to 17% | 51% to 54% |
| Last 2,000 examples | about 1% | 70% to 89% |

None of the 2,451 new exercises starts directly. The loss counts tokens, so short exercises also weigh little: those that start directly hold 1.5% of the V3.3 answer tokens, against about 10% in V2.

The code follows the plan, so this is a flaw in the plan and not a bug. Tests A and B change the mix and the order together, so they cannot say how much the order matters. [Test C](#test-c-the-same-data-in-random-order) changes only the order and shows that it explains most of the drop.

### What we ruled out

- **A mistake in the scoring or the chat format.** The prompts are the same as for V2, and answers from an interrupted run came out identical.
- **Copying the new exercises.** Only 2% to 4% of the word sequences in the answers come only from them.
- **A coding error.** A second Claude review on 2026-12-23 recalculated the token counts, training orders, learning rates and checkpoint choices, and scored the V3.3 answers again with separate code. It found no error that changes a result.

**Not ruled out: forgetting how to start short answers.** V3.3 meets most short exercises in the first 1,500 examples. Its average loss on 60 of them keeps falling or stays level, about 0.13 at the end against 0.06 for V2. That average hides the first line. With seed 1338 the chance of the right start on the 81 tasks fell from 88% to 57% during training, but with seed 1339 it rose from 8% to 53%.

### Two controlled tests

To check these causes, we trained two more recipes with three seeds each. Both read 3,500 examples, like V3.3, and use only V3.3 exercises. `python scripts/confronta_prove.py` prints the results.

- **Test A, more short exercises:** the 222 exercises that start directly are repeated until they are 30% of the examples, spread over the whole training. They replace 828 of the new exercises.
- **Test B, only older exercises:** the 1,049 exercises that V3.3 kept from V2, each seen three or four times. About 23% of the examples start directly.

Mean of three seeds on development v2.2, with the lowest and highest seed in brackets:

| | V2 family | V3.3 | Test A | Test B |
|---|---:|---:|---:|---:|
| Right start, of 81 tasks | 78 (75 to 79) | 23 (13 to 42) | 74 (65 to 79) | 77 (76 to 77) |
| Compiles, of 260 | 215 (212 to 220) | 145 (141 to 147) | 184 (156 to 203) | 200 (176 to 221) |
| Pass@1, of 260 | 29.7 (28 to 31) | 9.3 (2 to 23) | 16.0 (6 to 29) | 21.3 (16 to 31) |
| Additions solved, of 26 | 25.7 (25 to 26) | 5.7 (0 to 17) | 11.3 (1 to 26) | 15.7 (9 to 24) |
| Solved outside the decimal families, of 184 | 4.0 (3 to 5) | 3.7 (2 to 6) | 4.7 (3 to 6) | 5.7 (3 to 7) |
| Mean family pass rate | 4.1% | 2.6% | 4.5% | 4.3% |

**The wrong start can be repaired.** Both tests bring it back to about the level of V2, and more programs compile. V3.3 had few examples that start directly, and most of them came early. These two tests do not tell which of the two matters more. Test C below does.

**On development, the new exercises do not help.** Test B has none of them and does at least as well as test A on almost every row. The differences between A and B are smaller than those between seeds, so we cannot say that the new exercises do harm.

**Simple formulas stay unreliable.** The additions go from 1 to 26 depending on the seed. Test A saw about as many one-operation examples as V2 (256 and 262 on average), but they were the same 71 exercises repeated. Repeating them is not enough. V2 had many variants with other numbers and wordings, and V3.3 dropped 337 of them. That could be the reason, but V2 row had the variants too and solved only 7 additions, so it is not proven.

**No recipe goes clearly beyond V2.** With each family counted once, tests A and B are level with V2. Outside the decimal families, every recipe solves 2 to 7 of 184 tasks. Fixing the mix repairs what V3.3 lost, but does not teach the model harder logic.

### Test C: the same data in random order

Test C trains on the 3,500 V3.3 exercises, each exactly once, in plain random order. The data, the tokens, the 219 updates and the settings are the same as in V3.3. **Only the order changes.** We ran the same three seeds.

| Mean of three seeds, development v2.2 | V2 family | V3.3, planned order | Test C, random order |
|---|---:|---:|---:|
| Right start, of 81 tasks | 78 (75 to 79) | 23 (13 to 42) | 67 (57 to 75) |
| Compiles, of 260 | 215 (212 to 220) | 145 (141 to 147) | 205 (199 to 215) |
| Pass@1, of 260 | 29.7 (28 to 31) | 9.3 (2 to 23) | 26.0 (17 to 31) |
| Additions solved, of 26 | 25.7 (25 to 26) | 5.7 (0 to 17) | 20.3 (11 to 25) |
| Other tasks solved, of 234 | 4.0 (3 to 5) | 3.7 (2 to 6) | 5.7 (5 to 6) |
| Mean family pass rate | 4.1% | 2.6% | 4.6% |

Differences in points, with a 95% interval by family:

| Comparison | Programs that compile | Tasks solved | Tasks solved without `DEC-ADD` |
|---|---:|---:|---:|
| Test C minus V3.3 | +22.9 (+12.3 to +30.5) | +6.4 (0.0 to +17.2) | +0.9 (-0.3 to +2.5) |
| Test C minus V2 | -4.0 (-8.3 to +0.4) | -1.4 (-5.4 to +2.3) | +0.7 (-1.1 to +2.7) |

**The order caused most of the drop.** With the same exercises, about 60 more programs compile and the right start comes back. Only 6% of the examples start directly in both cases, so a larger share is not needed when they are spread over the whole training.

**The low V3.3 scores came mainly from a flaw in our training plan, not from the data.** The planned order seemed fair, because every family appears in each round, but it left mostly new and long exercises for the end.

**V3.3 is still not better than V2.** On development, in random order, the two recipes are level, and the small differences are within chance. Outside the additions, every recipe solves only a few tasks.

**The seeds still differ.** Test C solves 17, 31 and 30 tasks. Again the gap comes from the additions, with 11, 25 and 25 solved. Outside them the seeds solve 6, 6 and 5.

The development loss hardly shows any of this. It is 0.302 to 0.307 for test C and 0.312 to 0.322 for V3.3, and it was still falling at the last checkpoint of every test C run.

### Test D: three epochs

V3.3 read each exercise once, while V2 repeated its exercises. Test D trains on V3.3 in random order for three epochs, with the same three seeds and a learning rate that falls over all three epochs. We ran it on 2026-12-27, after all other results, so it is exploratory. The rules were written in the [run log](RUN_LOG_V33.md) before the runs.

**Overfitting starts after 1.5 to 2.25 epochs.** Each cell shows the training loss, as a mean of the last 20 updates, and the development loss. The selected checkpoint is in bold.

| Seed | 0.75 epochs | 1.5 epochs | 2.25 epochs | 3 epochs |
|---|---:|---:|---:|---:|
| 1337 | 0.077 / 0.327 | **0.031 / 0.284** | 0.015 / 0.295 | 0.013 / 0.300 |
| 1338 | 0.082 / 0.316 | **0.033 / 0.292** | 0.013 / 0.311 | 0.010 / 0.296 |
| 1339 | 0.058 / 0.333 | 0.030 / 0.292 | **0.015 / 0.286** | 0.012 / 0.293 |

The training loss keeps falling, while the development loss stops improving. Selecting the lowest development loss works like early stopping, so the scored models had 1.5 to 2.25 epochs.

| Mean of three seeds, development v2.2 | V2 family | Test C, one epoch | Test D, up to three epochs |
|---|---:|---:|---:|
| Pass@1, of 260 | 29.7 (28 to 31) | 26.0 (17 to 31) | 18.3 (15 to 24) |
| Additions solved, of 26 | 25.7 (25 to 26) | 20.3 (11 to 25) | 16.0 (13 to 20) |
| Other tasks solved, of 234 | 4.0 (3 to 5) | 5.7 (5 to 6) | 2.3 (1 to 4) |
| Compiles, of 260 | 215 (212 to 220) | 205 (199 to 215) | 194 (155 to 228) |

Test D minus test C is -2.9 points of Pass@1, with a 95% interval by family from -6.4 to -0.2. Test D minus V2 is -4.4 (-11.1 to +0.1).

**Repetition improves learning, not generalization.** As planned, we also tested the last checkpoint of seed 1337, which had all three epochs:

| Seed 1337, one answer | One epoch | Three full epochs |
|---|---:|---:|
| Exercises seen in training, of 200 | 18 (9%) | 56 (28%) |
| New development tasks without the additions, of 234 | 6 (2.6%) | 6 (2.6%) |
| All development tasks, of 260 | 17 | 31 |

The gain on seen exercises is 19 points, with a 95% interval from 13 to 25. On new tasks, only the additions improve, from 11 to 25, which is where V2 and the other seeds of test C already are. 45 of the 56 solved exercises repeat the text of the training solution.

**The development loss is a weak guide to Pass@1.** For seed 1337, the last checkpoint has a higher loss than the selected one and solves 31 tasks instead of 15. So part of the drop from test C comes from the selection rule. We tested the last checkpoint for one seed only.

### What the new training data should look like

We recommend stopping the training here, because no recipe shows a gain on new tasks. If the team continues, a new version needs a new final test.

These are suggestions from development, written after tests A and B and before the final test ran. **Test C changes them:** use random order first, and treat points 1, 4 and 5 as open, because V3.3 does as well as its older exercises alone once its order is random.

1. **Start from the 1,049 older exercises**, the recipe of test B.
2. **Add about 1,000 new short and medium exercises**: one formula, one condition or one loop. Cover the four operations, whole and decimal numbers.
3. **Write several different exercises for each skill**, with other numbers, names and wordings, instead of repeating the same one.
4. **Keep 25% to 30% of the examples starting directly**, spread evenly over the training.
5. **Leave out most of the new long exercises.** Add them back only if a test shows a gain.
6. **Keep the development families out**, including the plain addition of two decimals. Otherwise the results on development would mean nothing.

The new version should be compared with tests B and C over three seeds, not only with V3.3. Use the mean family pass rate and the tasks outside the decimal families next to Pass@1, because the 26 additions can change the total by chance.

## Limits

- **One change is not isolated.** Data, order and amount of training change together. V3.3 also shows each older exercise once, while V2 repeated each family about four times. Test D shows that repeating V3.3 does not close the gap on new tasks.
- **Development favors the older exercises.** It comes from the same source, so it says little about the new kinds of logic. The checkpoints are also selected on it.
- **The final test does not separate the models on Pass@1.** All of them score zero, so it is too hard for models of this size and training. It cannot show small improvements.
- **The final test is now used.** We have seen its results, so it cannot guide new models. A new recipe would need a new test, or a disclosed second run.
- **Some new exercises declare variables they never use.** They are 372 of 2,451. The programs work, but they teach a bad habit.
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
| 2026-12-23 | Train V3.3 again in random order, three seeds, development only (test C) | The planned order puts most short exercises early, and its effect is unknown |
| 2026-12-23 | Correct four conclusions of this report after a second review | They were stronger than the evidence |
| 2026-12-23 | Add V3.3 in random order, seed 1337, as a fifth model on the final test and make it the main comparison with V2 family | Test C showed that the planned order had a flaw. Decided after the development results and before any model ran on the test |
| 2026-12-27 | Measure Pass@5 and Pass@10 on development for V2 family and V3.3 in random order, seed 1337 | Pass@1 does not show whether a model can solve a task with more tries. Exploratory, after all other results |
| 2026-12-27 | Run the same two models again on final test V3 with 10 answers per task | Luca asked for more results. Exploratory second run on a test we had already used. No model or setting changed |
| 2026-12-27 | Train V3.3 in random order for three epochs, three seeds, development only (test D) | V2 repeated its exercises and V3.3 did not. Exploratory, after all other results |
