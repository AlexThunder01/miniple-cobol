# V3.3 run log

This is the record of everything done for the V3.3 experiment, in order: what ran, why, what it cost and what it showed. Add an entry **each time** something runs, including failed runs. New entries go at the bottom, and times are in CET.

The V2 experiment and the preparation up to the review of the new test are in the [V2 run log](RUN_LOG.md). See also the [replication guide](REPLICATE_V33.md) and the [report](REPORT_V33.md).

## Where we are

| Step | Status |
|---|---|
| Freeze final test V3 and the scoring rules | Done 2026-12-22 |
| Add development cases and freeze development v2.2 | Done 2026-12-22 |
| Train V3.3 with seeds 1337, 1338 and 1339 | Done 2026-12-22 |
| Score the three models on development | Done 2026-12-23 |
| Measure general ability for seed 1337 | Done 2026-12-22, and 2026-12-23 for random order |
| Study why V3.3 does worse | Done 2026-12-23 |
| Test the two likely causes with new training runs | Done 2026-12-23 |
| Check the code and the logic of the whole V3.3 path | Done 2026-12-23 |
| Test the order of the exercises (test C) | Done 2026-12-23 |
| Run five models once on final test V3 | Done 2026-12-23: no model solves a task |
| Measure Pass@5 and Pass@10 on development, two models | Done 2026-12-27: V3.3 is not better than V2 |
| Repeat it on final test V3, as an exploratory second run | Done 2026-12-27: both models still solve no task |
| Test two models on 200 exercises they trained on | Done 2026-12-27: V2 solves 35 and V3.3 solves 18 |
| Train V3.3 for three epochs (test D) | Done 2026-12-27: it learns more training exercises, but solves no more new tasks |

## How to add an entry

Copy this template and fill in every field with measured values.

```markdown
### YYYY-MM-DD HH:MM CET · <run name>

- **Who:** <person, and whether an agent ran it>
- **Goal:** <what the run checks or produces>
- **Where:** <GPU or CPU, platform>
- **Revision:** <git commit>, and whether there were uncommitted changes
- **Command:** <exact commands>
- **Config:** <seed, updates, input positions, assistant targets>
- **Outputs:** <paths, checkpoint name and SHA-256>
- **Results:** <measured values>
- **Time and cost:** <container time, cost>
- **Notes and decision:** <what we learned, what comes next>
```

## Entries

### 2026-12-22 22:44 CET · Freeze of final test V3

- **Who:** Claude. Luca read some of the tasks and approved the freeze.
- **Goal:** Fix the 100 tasks, their hidden cases and the scoring rules before V3.3 training. No model was run.
- **Where:** Modal CPU containers (90 with 1 core and 2 GB each), GnuCOBOL 3.2.0. No GPU.
- **Revision:** branch `eval/v33-metrics`, working tree on top of `0158c42`, committed after the checks.
- **Commands:**

  ```bash
  modal run scripts/modal_app.py::check_final_test --out replications/test-v3/evidence-freeze.json
  python dati/test-finale/verifica_v3.py --evidence replications/test-v3/evidence-freeze.json --out-dir dati/test-finale/v3
  modal run scripts/modal_app.py::check_env
  ```

- **What changed in the code:** the generator and the scorer accept `--split finale-v3`, and the scorer also accepts `--split dev-v2.2`. Score reports now record the SHA-256 of the case file, and the comparison of two models requires it to match. The way answers are generated and scored did not change.
- **Outputs:** [`dati/test-finale/v3/`](../dati/test-finale/v3), with checksums for the test, its sources and the four scripts that hold the rules. Prompts, cases and solutions are identical to the reviewed draft.
- **Results:** all 100 solutions pass 1,200 hidden cases and 6,000 extra cases. The project verification and all tests pass. To try the whole scoring path, we scored the reference solutions as if they were answers: 100 of 100 pass, and the comparison of two reports works. These are not model answers.
- **Time and cost:** about two minutes, included in the total below.
- **Notes and decision:** the test and the rules can no longer change. [What is frozen](FINAL_TEST_V3.md#what-is-frozen)

### 2026-12-22 22:52 CET · Development v2.2

- **Who:** Claude, asked by Luca.
- **Goal:** Give every development task enough cases, so that a wrong program rarely passes by luck.
- **Where:** Modal CPU containers (90 with 1 core and 2 GB each), GnuCOBOL 3.2.0. No GPU.
- **Revision:** branch `eval/v33-metrics`, working tree on top of `0158c42`, committed after the checks.
- **Commands:**

  ```bash
  modal run scripts/modal_app.py::check_dev_cases --out replications/dev-v2.2/evidence-2.json
  python dati/preparazione/amplia_sviluppo.py --evidence replications/dev-v2.2/evidence-2.json --out-dir dati/preparazione/sviluppo-v2.2
  ```

- **What changed:** the 260 tasks and their prompts are the same. We added 1,963 cases to the 920 of v2.1, so there are 2,883 and every task has at least 10. A Python function calculates each new result. For the tasks that received cases, the same function also reproduces every v2.1 result.
- **Results:**

  | Measure | v2.1 | v2.2 |
  |---|---:|---:|
  | Cases | 920 | 2,883 |
  | Fewest cases in a task | 2 | 10 |
  | Tasks that a program without logic solves | 17 | 5 |
  | Cases that such a program passes, average per task | 51% | 19% |
  | Wrong versions rejected, out of 3,273 | 2,467 | 2,688 |

  All 260 reference solutions pass every case. The wrong versions are copies of the solutions with one small mistake. The other 585 give the same results on every case. Most of them do not change what the program does, and some differ only on inputs that the task does not describe, such as strings of different lengths in `INT-LEAF`.
- **First attempt:** `evidence-1.json` was a complete run on an earlier set of new cases. Reading the wrong versions it did not reject led to better inputs, such as an even number in `PRIME-FLAG`. An earlier launch stopped with an error in the checking script, caused by empty lines in some solutions.
- **Time and cost:** about one minute per run, included in the total below.
- **Notes and decision:** five tasks stay solvable without logic because of what they ask. For example, `RTRIM` removes trailing spaces from a field that always ends with spaces. The adjusted pass rate leaves them out. [List and reasons](../dati/preparazione/sviluppo-v2.2/riepilogo.json)

### 2026-12-22 22:53 CET · V2 answers scored on development v2.2

- **Who:** Claude, asked by Luca.
- **Goal:** Measure the V2 models on the new cases, to compare V3.3 with them later. No new answers were generated.
- **Where:** Modal CPU containers, GnuCOBOL 3.2.0. No GPU.
- **Command:**

  ```bash
  modal run scripts/modal_app.py::rescore --names base-dev/dev,famiglie-dev/dev,famiglie-s1338-dev/dev,famiglie-s1339-dev/dev,righe-fix-dev/dev --split dev-v2.2 --out replications/rescore-v2/dev-v2.2
  ```

- **Outputs:** [`runs/v33/dev-v2.2-modelli-v2/`](../runs/v33/dev-v2.2-modelli-v2).
- **Results:**

  | V2 model | Pass@1 on v2.1 | Pass@1 on v2.2 | Beats trivial | Adjusted pass rate | Mean family pass rate |
  |---|---:|---:|---:|---:|---:|
  | Base | 0/260 | 0/260 | 0 | 0.0% | 0.0% |
  | Family sampling, seed 1337 | 32/260 | 31/260 | 35 | 12.4% | 4.3% |
  | Family sampling, seed 1338 | 32/260 | 30/260 | 33 | 11.7% | 4.3% |
  | Family sampling, seed 1339 | 28/260 | 28/260 | 31 | 11.2% | 3.8% |
  | Row sampling | 10/260 | 10/260 | 9 | 3.5% | 3.1% |

- **Time and cost:** up to seven minutes for the slowest model, included in the total below.
- **Notes and decision:** the new cases caught three wrong answers that v2.1 accepted. In `CONE-VOLUME` the V2 model ignored the height, and both old cases had a height of 3, where the mistake does not show. The other two are `ARRAY-CONTAINS` and `CONTAINS-VALUE` with seed 1338. Report V3.3 on v2.2, and also on v2.1 to compare it with the published V2 numbers.

### 2026-12-22 23:08 CET · Training V3.3, seeds 1337, 1338 and 1339

- **Who:** Claude, approved by Luca.
- **Goal:** Train the three V3.3 models.
- **Where:** Modal, three A10G GPUs at the same time, one per seed.
- **Revision:** `e01c093` on branch `eval/v33-metrics`, with no uncommitted changes.
- **Command:** once per seed. `--detach` keeps the run alive if the computer disconnects.

  ```bash
  modal run --detach scripts/modal_app.py::pilot --steps 0 --one-pass --dataset v3.3 --arm famiglie --seed 1337 --name famiglie-v33-s1337
  ```

- **Config:** 219 updates, 2,444,186 input positions and 1,143,416 assistant targets per seed. Each run read all 3,500 examples exactly once, in a different order.
- **Outputs:** [`runs/v33/`](../runs/v33), one folder per seed. The checkpoints are on the Modal volume under `runs/famiglie-v33-s<seed>/`.
- **Results:** development loss at the start and at the four checkpoints. The lowest value is in bold, and that checkpoint is selected.

  | Seed | Start | 25% | 50% | 75% | 100% |
  |---|---:|---:|---:|---:|---:|
  | 1337 | 1.9051 | 0.3555 | 0.3193 | **0.3116** | 0.3173 |
  | 1338 | 1.9051 | 0.3705 | 0.3269 | 0.3302 | **0.3214** |
  | 1339 | 1.9051 | 0.3777 | 0.3273 | **0.3218** | 0.3311 |

  | Seed | Selected checkpoint | SHA-256 |
  |---|---|---|
  | 1337 | `step-168.pt` | `d70bfce3a7368438141f1b39e6f7c11a7f2a1d6faf1f1f83b1fa22f4fd942447` |
  | 1338 | `step-219.pt` | `a39a8b82521b799d9c6d8db2ad6f344e13a4ab0f82f9e9e0cdace8541aacb4d9` |
  | 1339 | `step-168.pt` | `463b2647f72c541a6a4a36d4bbc6e708eb704a5ca39414790f556048a88b207a` |

- **Time and cost:** 324, 328 and 322 seconds. About $0.10 each, estimated from the GPU time.
- **Notes and decision:** the runs finished without errors. The development loss is **higher than for V2 family sampling**, which reached 0.2458, 0.2506 and 0.2680 with the same seeds. The loss measures how closely a model follows the wording of our solutions, not whether its programs work, so development Pass@1 comes next. The settings and the selection rule stay as planned.
- **About `"dirty": true` in `config.json`:** the launcher does not upload `replications/`, so Git reports five old audit files there as deleted. Training does not use them.

### 2026-12-22 23:16 CET · General ability of V3.3, seed 1337

- **Who:** Claude, following the plan.
- **Goal:** Check whether COBOL training made the model worse at other tasks.
- **Where:** Modal A10G.
- **Revision:** `750ec4d`.
- **Command:** `modal run --detach scripts/modal_app.py::retention --names famiglie-v33-s1337`
- **Outputs:** [`runs/v33/finale/`](../runs/v33/finale).
- **Results:** course validation loss 3.4814, HellaSwag 39.01, PIQA 66.65, ARC-Easy 56.99, ARC-Challenge 29.78. The loss is higher than for the base model (2.7995) and V2 family (3.2912). The four benchmarks stay within two points of the base model.
- **Time and cost:** 253 seconds, about $0.08 of GPU time.

### 2026-12-22 23:16 CET · V3.3 on development, three seeds

- **Who:** Claude, following the plan.
- **Goal:** Measure how many development tasks each V3.3 model solves.
- **Where:** Modal, one A10G per seed for the answers, CPU for the scoring.
- **Revision:** `750ec4d` for seed 1337, `f35b3ed` for seeds 1338 and 1339.
- **Commands:** once per seed, then the comparison with V2.

  ```bash
  modal run --detach scripts/modal_app.py::dev_eval --checkpoint runs/famiglie-v33-s1337 --name famiglie-v33-s1337
  python scripts/dettaglio_sviluppo.py
  ```

- **Outputs:** `runs/v33/famiglie-v33-s<seed>-dev/` and [`confronto-sviluppo.json`](../runs/v33/confronto-sviluppo.json).
- **Results on v2.2:**

  | Seed | Pass@1, V3.3 | Pass@1, V2 | Only V3.3 solves | Only V2 solves | Difference and 95% interval, in points | p |
  |---|---:|---:|---:|---:|---:|---:|
  | 1337 | 2/260 | 31/260 | 1 | 30 | -11.2 (-15.2 to -7.0) | < 0.001 |
  | 1338 | 23/260 | 30/260 | 4 | 11 | -2.7 (-5.7 to +0.4) | 0.12 |
  | 1339 | 3/260 | 28/260 | 3 | 28 | -9.6 (-13.7 to -5.4) | < 0.001 |

  On v2.1, V3.3 solves 3, 23 and 4 tasks. V2 solved 32, 32 and 28.
- **Interruption:** Modal took back the GPUs of seeds 1338 and 1339 after 16 minutes and restarted the calls. The restarts failed, because a file with part of the answers already existed. We changed the launcher to save the answers only when all are ready, deleted the two incomplete files from the volume and ran both seeds again. Seed 1338 was interrupted once more and recovered by itself. The 306 answers of the interrupted runs are identical to the new ones.
- **Comparison script:** `confronta_modelli.py` refuses these reports, because the V2 answers were made with an earlier `miniple_sft.py`. The only change since then is an option for the training folder, so prompts and chat format are the same. `dettaglio_sviluppo.py` checks for exactly those two versions and then uses the same comparison.
- **Time and cost:** 1,333, 1,314 and 1,611 seconds for the complete runs, plus 2,471 seconds lost to interruptions. About $2.05 of GPU time.
- **Notes and decision:** V3.3 solves fewer development tasks than V2 with every seed, and fewer of its programs compile. [Analysis](REPORT_V33.md#what-the-development-results-say). The final test has not run. Luca decides whether to run it now or first improve the training data.

### 2026-12-23 01:15 CET · Diagnosis of the V3.3 models

- **Who:** Claude. Luca asked for tests before any new training version.
- **Goal:** Find out why V3.3 does worse than V2 on development, and what the new training data should look like.
- **Where:** Modal CPU containers with 8 cores. No GPU and no training.
- **Revision:** working tree on top of `dc5f0bd`, committed after the tests.
- **Commands:** loss of 24 checkpoints on each development task and on 60 short training tasks, then the first line of the answer.

  ```bash
  modal run scripts/modal_app.py::task_loss --checkpoints <checkpoints> --out replications/v33/analisi/loss.json
  modal run scripts/modal_app.py::opening --parts 13 --checkpoints <V3.3 checkpoints> --out replications/v33/analisi/apertura.json
  modal run scripts/modal_app.py::opening --parts 1 --only-probability --checkpoints <checkpoints> --out replications/v33/analisi/apertura-prob.json
  python scripts/diagnosi_v33.py
  ```

- **Outputs:** [`runs/v33/diagnosi/`](../runs/v33/diagnosi). The answers with a given first line are a diagnosis, not results of the models.
- **Results:** V3.3 often starts short answers the wrong way, and has not learned simple formulas well. The new exercises brought no visible gain on the other tasks. [Full findings](REPORT_V33.md#why-v33-does-worse)
- **Time and cost:** about $2.10. The test of the first line cost $1.40, because generating text on CPU is slow. A GPU would have been cheaper.
- **Notes and decision:** two controlled training tests are proposed, for about $5. The final test stays unused.

### 2026-12-23 01:09 CET · Controlled tests A and B

- **Who:** Claude, approved by Luca.
- **Goal:** Check whether the mix of exercises explains the drop of V3.3, and whether its new exercises help.
- **Where:** Modal, six A10G GPUs at the same time, one per run. CPU for the scoring.
- **Revision:** `80acab2`.
- **Commands:** the training orders, then two commands per run. `short` is test A and `older` is test B.

  ```bash
  python scripts/ordini_prova.py --out-dir dati/preparazione/prove-v3.3
  modal run --detach scripts/modal_app.py::pilot --steps 0 --dataset v3.3 --arm famiglie --seed 1337 --order dati/preparazione/prove-v3.3/short-1337.txt --name prova-short-s1337
  modal run --detach scripts/modal_app.py::dev_eval --checkpoint runs/prova-short-s1337 --name prova-short-s1337
  python scripts/confronta_prove.py
  ```

- **Config:** 219 updates and 3,500 examples per run, with the same settings as V3.3. The examples are shorter, so test A reads about 2.11 million input positions and test B about 1.92 million, against 2.44 million for V3.3.
- **Outputs:** `runs/v33/prova-<test>-s<seed>/` and `runs/v33/prova-<test>-s<seed>-dev/`. The checkpoints are on the Modal volume.
- **Results on v2.2:**

  | Run | Selected checkpoint | Development loss | Pass@1 | Compiles |
  |---|---|---:|---:|---:|
  | Test A, seed 1337 | `step-219.pt` | 0.3074 | 13/260 | 203 |
  | Test A, seed 1338 | `step-165.pt` | 0.2953 | 6/260 | 193 |
  | Test A, seed 1339 | `step-110.pt` | 0.3122 | 29/260 | 156 |
  | Test B, seed 1337 | `step-165.pt` | 0.2683 | 17/260 | 176 |
  | Test B, seed 1338 | `step-165.pt` | 0.2577 | 16/260 | 221 |
  | Test B, seed 1339 | `step-165.pt` | 0.2642 | 31/260 | 203 |

- **Time and cost:** about 5 minutes of training and 13 to 19 minutes of generation per run. About $3.50 in total, against $5 estimated.
- **Notes and decision:** the mix explains the wrong starts, and the new exercises bring no gain. Simple formulas stay unreliable, and no recipe goes clearly beyond V2. [Findings and suggestions for the data](REPORT_V33.md#two-controlled-tests). Building a new training version waits for Luca. The final test stays unused.

### 2026-12-23 13:16 CET · Check of the V3.3 code and logic

- **Who:** Claude, in a new conversation that had not written the code. Luca asked for the check before spending more.
- **Goal:** Rule out coding and logic errors, and explain why the seeds give such different results.
- **Where:** Luca's computer, CPU only. No Modal, no model, and no use of the final test by a model.
- **Revision:** `0a1ba7b`, with no uncommitted changes.
- **Command:** `python scripts/analisi_semi.py` prints the numbers on seeds, families and order. The script was added after the check. The other checks used temporary scripts that are not in the repository.
- **What was checked:** file checksums, token counts with a separate tokenizer, the loss positions, the order and learning rate of 13 runs, the checkpoint selection, the V2 and V3.3 versions of the trainer and generator, 69 GPU answers against the slower CPU method, the scores of the nine runs on V3.3 data with separate code, development v2.2, the orders of tests A and B, and the final test files.
- **Results:** no coding error that changes a result. The training order has a flaw in its plan, because most short exercises come early. The seeds differ mainly through the 26 additions of `DEC-ADD` and the selected checkpoint. [Details](REPORT_V33.md#why-the-seeds-differ)
- **Corrections:** the p-values below 0.001 in the entry "V3.3 on development, three seeds" treat 26 near-identical tasks as separate evidence. By family, V3.3 minus V2 is -7.8 points, with a 95% interval from -22.0 to +0.8. The report also claimed too much about forgetting, the new exercises and the causes of the wrong start. All four points are corrected there.
- **Limits:** this computer has no COBOL compiler or PyTorch, so training, generation and compilation were not repeated.
- **Time and cost:** no Modal cost.
- **Notes and decision:** Luca approved test C, the same V3.3 data in random order, for about $1.75. The final test stays unused. [Full write-up](https://claude.ai/artifact/QhjaphfLC3R6oo17rM4aq5)

### 2026-12-23 13:28 CET · Controlled test C, random order

- **Who:** Claude, approved by Luca.
- **Goal:** Find out how much of the V3.3 drop comes from the order of the exercises.
- **Where:** Modal, three A10G GPUs at the same time, one per seed. CPU for the scoring.
- **Revision:** `0a1ba7b` for training and `4dac130` for the answers. Only documents and one analysis script changed between the two.
- **Commands:** once per seed, then the comparison. `--arm righe` with `--one-pass` shuffles all the exercises, so no code was changed.

  ```bash
  modal run --detach scripts/modal_app.py::pilot --steps 0 --one-pass --dataset v3.3 --arm righe --seed 1337 --name prova-random-s1337
  modal run --detach scripts/modal_app.py::dev_eval --checkpoint runs/prova-random-s1337 --name prova-random-s1337
  python scripts/confronta_prove.py
  python scripts/analisi_semi.py
  ```

- **Config:** 219 updates, 2,444,186 input positions and 1,143,416 assistant targets per seed, as in V3.3. Every example is read once. The configuration differs from V3.3 only in the order.
- **Outputs:** `runs/v33/prova-random-s<seed>/` and `runs/v33/prova-random-s<seed>-dev/`. The checkpoints are on the Modal volume under `runs/prova-random-s<seed>/`.
- **Development loss at the four checkpoints.** The last one is selected in every run.

  | Seed | 25% | 50% | 75% | 100% |
  |---|---:|---:|---:|---:|
  | 1337 | 0.4182 | 0.3723 | 0.3247 | **0.3023** |
  | 1338 | 0.4161 | 0.3596 | 0.3093 | **0.3065** |
  | 1339 | 0.4187 | 0.3392 | 0.3276 | **0.3063** |

  | Seed | Selected checkpoint | SHA-256 |
  |---|---|---|
  | 1337 | `step-219.pt` | `1a6ecb8ecf5790264937a55038b7cc724943a7ca9e6b25e52d023e4b9b1e70b5` |
  | 1338 | `step-219.pt` | `b46389f1db054e0ef0395c74cb32e6ccc399a63146e346f799d9c6baae3986ae` |
  | 1339 | `step-219.pt` | `5f6827ced0237743241bcd2a3cfa6eac251701f3fa26acd2ee8d52e60b011621` |

- **Results on v2.2:**

  | Seed | Pass@1 | Compiles | Right start, of 81 | Additions, of 26 | Other tasks, of 234 |
  |---|---:|---:|---:|---:|---:|
  | 1337 | 17/260 | 215 | 75 | 11 | 6 |
  | 1338 | 31/260 | 199 | 57 | 25 | 6 |
  | 1339 | 30/260 | 200 | 68 | 25 | 5 |

  On v2.1 the three runs solve 20, 31 and 31 tasks.
- **Checks:** each order is the seeded shuffle of the 3,500 exercises, the answers come from the selected checkpoints, and separate code gives the same scores.
- **Time and cost:** 320, 322 and 311 seconds of training, then 771, 967 and 1,051 seconds of generation. $1.66 in the Modal billing report, read just after the runs ended. No interruptions.
- **Notes and decision:** the order explains most of the V3.3 drop. In random order V3.3 is level with V2 on development, not better. [Findings](REPORT_V33.md#test-c-the-same-data-in-random-order). The final test stays unused. Luca decides whether the random-order recipe replaces the planned one there.

### 2026-12-23 14:10 CET · Plan of the final test, written before it runs

- **Who:** Claude, approved by Luca.
- **Change from the original plan:** five models instead of four. The four planned ones stay: base, V2 family, V2 row and V3.3 with seed 1337. We add V3.3 in random order with seed 1337 (`prova-random-s1337`).
- **Why:** test C showed that the planned order caused most of the V3.3 drop. **The fifth model was added after the development results and before any model ran on this test.**
- **Main comparison:** V3.3 in random order against V2 family. The planned V3.3 against V2 family, which was the main comparison before, is also reported.
- **Seed:** 1337, chosen before any V3.3 training. It solves the fewest development tasks of the three random-order models.
- **Unchanged:** the test, the hidden cases, the generator, the scorer and the comparison script. Each model runs once, and the results are reported whatever they are.

### 2026-12-23 14:10 CET · Final test V3, five models

- **Who:** Claude, approved by Luca.
- **Goal:** Measure Pass@1 once per model on the 100 frozen tasks.
- **Where:** Modal, five A10G GPUs at the same time. CPU for the scoring.
- **Revision:** `12ab009` for all five models.
- **Commands:** once per model, with the checkpoints and names in the [replication guide](REPLICATE_V33.md#5-final-test-only-once). For the fifth model:

  ```bash
  modal run --detach scripts/modal_app.py::generate --split finale-v3 --checkpoint runs/prova-random-s1337 --out runs/finale-v3/random-v33.jsonl
  modal run --detach scripts/modal_app.py::score --split finale-v3 --generations runs/finale-v3/random-v33.jsonl --out runs/finale-v3/random-v33.json
  python scripts/confronta_modelli.py --new runs/v33/finale-v3/random-v33.json --old runs/v33/finale-v3/famiglie-v2.json
  ```

- **Config:** greedy decoding, at most 1,024 new tokens, no examples in the prompt. Seed 1337 for every trained model.
- **Outputs:** `runs/v33/finale-v3/`, with answers, scores and five comparisons (`confronto-<new>-<old>.json`).
- **Results:**

  | Model | Pass@1 | Correct format | Compiles | Runs | Reacts to input | Beats trivial | Cases passed, of 1,200 |
  |---|---:|---:|---:|---:|---:|---:|---:|
  | Base | 0/100 | 0 | 0 | 0 | 0 | 0 | 0 |
  | V2 family | 0/100 | 88 | 73 | 52 | 39 | 1 | 56 |
  | V2 row | 0/100 | 60 | 25 | 18 | 10 | 0 | 26 |
  | V3.3, planned order | 0/100 | 50 | 32 | 22 | 12 | 0 | 24 |
  | V3.3, random order | 0/100 | 44 | 29 | 23 | 12 | 3 | 33 |

- **Main comparison:** V3.3 in random order minus V2 family is 0 points, with a 95% interval from -2.7 to +2.7. No wins and no losses. Every other pair gives the same result.
- **Hashes:**

  | Model | Checkpoint SHA-256 | Answers SHA-256 |
  |---|---|---|
  | Base | `957249a427b31e4237063cdc70d789551da6971c3da106a27a8c623d043a7898` | `1c94a88d8b01b0259a96c4c9d1330d55e341196010d79bc9e9bcf45d5f7849e2` |
  | V2 family | `9286cd77473f4dfbca553549219e53f79303e0b96af804d921bf00a2ccaca073` | `d2c61d56fe213f570d1116dfefdd122b3a2b7383461cb86b1c38cdcddc91052d` |
  | V2 row | `93727280c5672dd651a9f6646389eac091f2107138e28546e5977f541b051033` | `6600f218e397a74d2cafea74f061fff4af1394a763edb640ba395fb37514940e` |
  | V3.3, planned order | `d70bfce3a7368438141f1b39e6f7c11a7f2a1d6faf1f1f83b1fa22f4fd942447` | `b2efbea9b6e72346efe368a46a654670489c0efcbf055d55030a89e87580c503` |
  | V3.3, random order | `1a6ecb8ecf5790264937a55038b7cc724943a7ca9e6b25e52d023e4b9b1e70b5` | `9f5c4dcde739c1db479177b30501422b4cfa8fe51f7edad0c5b8a5bdf0bfa866` |

- **Checks:** the frozen files passed `verifica_progetto.py` before the run. The checkpoints are the selected ones. Separate code gives the same result on every case that ran. The reference solutions pass all 1,200 cases with this scorer, so the zeros are not a scoring error.
- **Interruptions:** Modal stopped the GPU once for V2 family, after 14 seconds, and once for the planned V3.3, after 370 seconds. Both started again from the first task. No partial answers were saved or read, so each model has one complete set of answers.
- **Time and cost:** 1,401, 287, 642, 699 and 627 seconds of generation in the order of the table, plus the 14 and 370 seconds lost. $1.59 in the Modal billing report, read just after the runs ended.
- **Notes and decision:** no recipe improves Pass@1 on this test. **Final test V3 is now used.** It must not guide new models, and any later run on it must be disclosed. [Findings](REPORT_V33.md#final-test-v3-1)

### 2026-12-23 19:07 CET · General ability of V3.3 in random order, seed 1337

- **Who:** Claude, approved by Luca.
- **Goal:** Close a gap in the report: general ability was measured only for the planned order.
- **Where:** Modal A10G.
- **Revision:** `379f5e0`.
- **Command:** `modal run --detach scripts/modal_app.py::retention --names prova-random-s1337`
- **Config:** course validation loss on 262,144 targets and the four full benchmarks, zero-shot, as for the other models.
- **Outputs:** `runs/v33/finale/prova-random-s1337-ce.json` and `runs/v33/finale/prova-random-s1337-benchmark.json`. Checkpoint `step-219.pt`, SHA-256 `1a6ecb8ecf5790264937a55038b7cc724943a7ca9e6b25e52d023e4b9b1e70b5`.
- **Results:** course validation loss 3.5563, HellaSwag 39.10, PIQA 66.49, ARC-Easy 57.41, ARC-Challenge 30.55. The loss is the highest of all measured models. The benchmarks stay within 2.6 points of the base model.
- **Time and cost:** 254 seconds, $0.09 in the Modal billing report, read just after the run.
- **Notes and decision:** the run came after the final test and changes no model or choice. [Table](REPORT_V33.md#general-ability)
- **Other work on the same day, without a run:** `scripts/compila_result.py` now also fills the course result files of the two V3.3 models in `docs/risultati/`. The six selected V3.3 checkpoints were downloaded outside the repository, and their SHA-256 values match. Luca uploaded them to the team's Drive folder the same evening. The uploaded copies were not checked again.

### 2026-12-27 14:06 CET · Pass@5 and Pass@10 on development

- **Who:** Claude, approved by Luca with a limit of $4.
- **Goal:** See how many tasks the models solve when they can try more than once. Until now every run had one answer per task.
- **Where:** Modal, five A10G GPUs per model at the same time. CPU for the scoring.
- **Revision:** `3c5fed3`. The runs report `dirty` because the launcher does not upload `replications/`.
- **Commands:**

  ```bash
  modal run --detach scripts/modal_app.py::pass_k --checkpoint runs/famiglie --name famiglie --parts 5
  modal run --detach scripts/modal_app.py::pass_k --checkpoint runs/prova-random-s1337 --name prova-random-s1337 --parts 5
  python scripts/calcola_pass_k.py --split dev-v2.2 --scores runs/v33/pass-k/famiglie
  python scripts/calcola_pass_k.py --split dev-v2.2 --scores runs/v33/pass-k/prova-random-s1337 --minus runs/v33/pass-k/famiglie
  ```

- **Config:** 10 answers per task, temperature 0.8, top-p 0.95, no top-k, sampling seed 1337, at most 1,024 new tokens. Checkpoints `step-144.pt` (`9286cd77…`) and `step-219.pt` (`1a6ecb8e…`). The settings were fixed before any run. A value of 0.85 was committed first and replaced before anything ran.
- **Trial:** 8 tasks before the full run. With temperature 0, the batch gives the saved answer on 6 of 8 tasks. The other two are long answers that differ, as in earlier repeated runs. Compiling the decoder saved no time on 8 tasks, so the full run does not use it.
- **Outputs:** `runs/v33/pass-k/`, with every answer, 10 score reports per model and the summaries.
- **Results:** Pass@1, Pass@5 and Pass@10 are 6.7%, 14.6% and 17.3% for V2 family, and 3.0%, 10.4% and 14.6% for V3.3 in random order. Without the 26 additions they are 1.6%, 5.3% and 8.1%, and 1.1%, 4.2% and 6.4%. The difference between the models is within chance at every k. [Table](REPORT_V33.md#pass5-and-pass10)
- **Checks:** each model has 2,600 answers, 10 for each task, from the right checkpoint. Separate code that tries every choice of k answers gives the same values.
- **Time and cost:** 1,817 GPU seconds for V2 family, 1,564 for V3.3 and 286 for the trials. $1.89 in the Modal billing report, read just after the runs.
- **Notes and decision:** exploratory, after all other results. It changes no model or choice. This run did not use the final test. The next entry does.

### 2026-12-27 15:03 CET · Pass@5 and Pass@10 on final test V3 (exploratory second run)

- **Who:** Claude, requested by Luca after the development results.
- **Goal:** See whether 10 tries solve any task of the final test.
- **Disclosure:** the test was first used on 2026-12-23, and we knew that every model had solved 0 of 100 tasks. This run is an addition and does not replace that result. The models and settings were already fixed on development, and nothing was changed for the test.
- **Where:** Modal, three A10G GPUs per model at the same time. CPU for the scoring.
- **Revision:** `f06965a`. It only lets `calcola_pass_k.py` read a test without family labels. The frozen test, generator and scorer are unchanged.
- **Commands:**

  ```bash
  modal run --detach scripts/modal_app.py::pass_k --checkpoint runs/famiglie --name famiglie --split finale-v3 --parts 3
  modal run --detach scripts/modal_app.py::pass_k --checkpoint runs/prova-random-s1337 --name prova-random-s1337 --split finale-v3 --parts 3
  python scripts/calcola_pass_k.py --split finale-v3 --scores runs/v33/pass-k/finale-v3/famiglie
  python scripts/calcola_pass_k.py --split finale-v3 --scores runs/v33/pass-k/finale-v3/prova-random-s1337 --minus runs/v33/pass-k/finale-v3/famiglie
  ```

- **Config:** as in the previous entry: 10 answers per task, temperature 0.8, top-p 0.95, sampling seed 1337.
- **Outputs:** `runs/v33/pass-k/finale-v3/`, with every answer, 10 score reports per model and the summaries.
- **Results:** Pass@1, Pass@5 and Pass@10 are 0 for both models. At least one of 10 programs compiles for 94 tasks with V2 family and 83 with V3.3 in random order. An answer beats a program without logic on 7 and 4 tasks. The answers pass 428 and 222 of 12,000 cases. [Table](REPORT_V33.md#pass5-and-pass10)
- **Checks:** each model has 1,000 answers, 10 for each task, from the right checkpoint and with one setting. Separate code recounts the passed cases from the raw reports and finds the same totals.
- **Time and cost:** 656 GPU seconds for V2 family and 1,176 for V3.3. $1.00 in the Modal billing report, read just after the runs.
- **Notes and decision:** the conclusion does not change. No recipe solves a task on this test, even with 10 tries.

### 2026-12-27 · Closeness to the training solutions (no GPU)

- **Who:** Claude, after Luca asked for a metric on generalization.
- **Goal:** See whether the models solve only tasks that look like their training exercises.
- **Where:** Luca's computer, from saved orders, answers and scores.
- **Command:** `python scripts/vicinanza_training.py`
- **Config:** V2 family and V3.3 in random order, seed 1337. Only training solutions seen before the chosen checkpoint count: 890 for V2 and 3,500 for V3.3. Closeness is the share of common runs of four symbols (Jaccard), with variable names removed.
- **Results:** with closeness below 0.5, both models solve 0 of 88 tasks, even within 10 answers. With the same code apart from the names, they solve 31 and 25 of 32 within 10 answers. [Table](REPORT_V33.md#do-the-models-generalize)
- **Notes and decision:** exploratory, on development only. It shows that success depends on similarity to training. It does not show that the size of the model is the cause.

### 2026-12-27 16:34 CET · Exercises seen in training

- **Who:** Claude, approved by Luca with a limit of $1.50.
- **Goal:** See whether the models fail on new tasks because they do not generalize, or because they did not learn the exercises.
- **Where:** Modal, one A10G per model. CPU for the cases and the scoring.
- **Revision:** `a40b6ca`. The exercises and cases were committed before any result.
- **Commands:**

  ```bash
  python scripts/esercizi_visti.py select
  modal run scripts/modal_app.py::seen_cases
  modal run --detach scripts/modal_app.py::seen_eval --checkpoint runs/famiglie --name famiglie
  modal run --detach scripts/modal_app.py::seen_eval --checkpoint runs/prova-random-s1337 --name prova-random-s1337
  python scripts/esercizi_visti.py compare
  ```

- **Config:** greedy decoding with the frozen generator and scorer. 200 exercises with seed 1337, one per family, from the 564 families that both models had seen before their checkpoint. 1,885 cases, and the training solutions pass all of them. A program without logic passes 11 exercises. Without them, the results are 15.9% and 9.0%.
- **Outputs:** `dati/preparazione/esercizi-visti/` for the exercises and `runs/v33/visti/` for the answers and scores.
- **Results:** V2 family solves 35 of 200 and V3.3 in random order 18. [Table](REPORT_V33.md#do-the-models-generalize)
- **Checks:** separate code recounted the passed cases, the checkpoints and the training orders. No family is also in development.
- **Time and cost:** 717 and 703 GPU seconds. $0.66 in the Modal billing report, read just after the runs.
- **Notes and decision:** exploratory. Both models fail on most exercises they trained on, so weak learning comes before weak generalization. It changes no model or choice.

### 2026-12-27 18:53 CET · Three epochs of V3.3, plan written before the runs

- **Who:** Claude. Luca asked why V3.3 had only one epoch and chose three seeds, for about $3.
- **Goal:** See whether reading each V3.3 exercise three times helps on development, and whether the model then learns its training exercises better.
- **Runs:** V3.3 in random order for 3 epochs, seeds 1337, 1338 and 1339, from the base model. Each epoch has a new random order. The first one is the order of test C with the same seed.
- **Config:** as in test C, with 10,500 examples, 657 updates and 7,332,558 input positions per run. The learning rate falls over all three epochs. So the first epoch is not a copy of test C.
- **Main comparison:** Pass@1 on development v2.2 for the checkpoint with the lowest development loss, as in all other runs. The trainer saves checkpoints after 0.75, 1.5, 2.25 and 3 epochs. The comparison is with test C and V2 family, three seeds each, with intervals by family.
- **Learning check:** the last checkpoint of seed 1337 answers the 200 exercises seen in training, because it has had all three epochs. One-epoch V3.3 solves 18 of them.
- **If the loss selects an earlier checkpoint for seed 1337:** its last checkpoint also answers the development tasks, as a secondary result.
- **Expected cost:** about $2.85, from the times of test C, plus about $0.40 for the secondary result.
- **Status:** exploratory, because the test was chosen after all other results. The final tests are not used.

### 2026-12-27 18:54 CET · Test D, three epochs of V3.3, results

- **Who:** Claude, approved by Luca. The plan is in the entry above.
- **Where:** Modal, one A10G per run. CPU for the scoring.
- **Revision:** `fd430b5` for training. The answers use the same frozen generator.
- **Commands:** the first two for each seed, then the planned checks on the last checkpoint of seed 1337.

  ```bash
  python scripts/ordini_epoche.py --out-dir dati/preparazione/epoche-v3.3
  modal run --detach scripts/modal_app.py::pilot --steps 0 --dataset v3.3 --arm righe --seed 1337 --order dati/preparazione/epoche-v3.3/random-3-1337.txt --name prova-epoche3-s1337
  modal run --detach scripts/modal_app.py::dev_eval --checkpoint runs/prova-epoche3-s1337 --name prova-epoche3-s1337
  modal run --detach scripts/modal_app.py::dev_eval --checkpoint runs/prova-epoche3-s1337/step-657.pt --name prova-epoche3-s1337-ultimo
  modal run --detach scripts/modal_app.py::seen_eval --checkpoint runs/prova-epoche3-s1337/step-657.pt --name prova-epoche3-s1337-ultimo
  python scripts/confronta_prove.py
  python scripts/analisi_semi.py
  python scripts/esercizi_visti.py compare
  ```

- **Config:** 10,500 examples, 657 updates, 7,332,558 input positions and 3,430,248 assistant targets per seed.
- **Outputs:** `runs/v33/prova-epoche3-s<seed>/`, `runs/v33/prova-epoche3-s<seed>-dev/`, and the folders ending in `-ultimo` for the last checkpoint. The checkpoints are on the Modal volume.
- **Training loss (mean of 20 updates) / development loss.** The selected checkpoint is in bold.

  | Seed | 0.75 epochs | 1.5 epochs | 2.25 epochs | 3 epochs |
  |---|---:|---:|---:|---:|
  | 1337 | 0.077 / 0.327 | **0.031 / 0.284** | 0.015 / 0.295 | 0.013 / 0.300 |
  | 1338 | 0.082 / 0.316 | **0.033 / 0.292** | 0.013 / 0.311 | 0.010 / 0.296 |
  | 1339 | 0.058 / 0.333 | 0.030 / 0.292 | **0.015 / 0.286** | 0.012 / 0.293 |

  | Seed | Selected checkpoint | SHA-256 |
  |---|---|---|
  | 1337 | `step-328.pt` | `8782a0a350a31851246cb45b1dad9694298afa1914e99988c8ed0b0c3c7b6db6` |
  | 1338 | `step-329.pt` | `a28eac7dcffe864be51ab2b08c5a5e1764bfc1f9929e35a87580f572d8aa0d34` |
  | 1339 | `step-493.pt` | `bbff8d77d61ae76c6a0ba0b880c2b72c8aee94d035214e443fc84cfae425cf6c` |

- **Results on v2.2:**

  | Run | Pass@1 | Compiles | Additions, of 26 | Other tasks, of 234 |
  |---|---:|---:|---:|---:|
  | Seed 1337, selected | 15/260 | 155 | 13 | 2 |
  | Seed 1338, selected | 16/260 | 199 | 15 | 1 |
  | Seed 1339, selected | 24/260 | 228 | 20 | 4 |
  | Seed 1337, last checkpoint | 31/260 | 215 | 25 | 6 |

  The last checkpoint of seed 1337 (`f4b36d59…`) solves 56 of the 200 seen exercises.
- **Checks:** separate code confirmed the three epochs, the learning rate, the selected checkpoints, the checkpoint behind each answer and the scores. The configuration differs from test C only in the order, the number of examples and the revision.
- **Time and cost:** 861, 854 and 856 seconds of training, then 1,663, 834 and 767 seconds of generation. The two extra checks took 764 and 757 seconds. $3.24 in the Modal billing report, read just after the runs. Generation for seed 1337 was slower than expected.
- **Notes and decision:** exploratory. More epochs help the model remember its exercises, but not solve new ones. The final tests were not used. [Findings](REPORT_V33.md#test-d-three-epochs)

## Cost of the V3.3 experiment

| Date | Runs | Cost |
|---|---|---:|
| 2026-12-22 | All CPU checks until 23:00, including those in the V2 log | $0.65 |
| 2026-12-22 | Training, development and general ability, with the interruptions | $3.40 |
| 2026-12-23 | Diagnosis on CPU | $2.10 |
| 2026-12-23 | Controlled tests A and B, six runs | about $3.50 |
| 2026-12-23 | Controlled test C, three runs | $1.66 |
| 2026-12-23 | Final test V3, five models | $1.59 |
| 2026-12-23 | General ability of V3.3 in random order | $0.09 |
| 2026-12-27 | Pass@5 and Pass@10 on development, two models | $1.89 |
| 2026-12-27 | Pass@5 and Pass@10 on final test V3, two models | $1.00 |
| 2026-12-27 | 200 exercises seen in training, two models | $0.66 |
| 2026-12-27 | Test D, three epochs of V3.3, three seeds | $3.24 |

The values come from the Modal billing report, which also counts CPU and memory.
