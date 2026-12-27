# Replicate the V3.3 experiment by hand

This guide lists every command of the V3.3 experiment, so that anyone in the team can run it without an AI tool. Training and generation run on rented GPUs at Modal. Commands are for **Windows PowerShell**.

Results go in the [V3.3 run log](RUN_LOG_V33.md) and the [report](REPORT_V33.md). For the V2 experiment, use the [V2 guide](REPLICATE.md).

## What you will do

| Step | What it gives | Time | Cost, estimated |
|---|---|---|---:|
| 1. Prepare | A verified copy of the project | 20 min the first time | a few cents |
| 2. Train three models | One model per seed | about 6 min each | $0.30 in total, measured |
| 3. Score on development | Pass@1 and the other metrics | about 25 min each | $1.30 in total, measured |
| 4. Measure general ability | Course loss and four benchmarks | 5 min | $0.10, measured |
| Optional: test C, V3.3 in random order | Three more models. The final test needs seed 1337 | about 25 min each | $1.66 in total, measured with CPU and memory |
| 5. Final test, once | The main result | about 25 min in parallel | $1.59, measured with CPU and memory |

Unless the table says otherwise, the measured values count GPU time only. CPU and memory add about 40%. Our own cost was higher, because Modal interrupted some runs.

## 1. Prepare

If you have never used Modal on this computer, complete [steps 1 to 5 of the V2 guide](REPLICATE.md#1-install-the-tools) first. They install the tools, download the project and prepare the base model.

For the team's own run, use the team's Modal workspace and the volume `miniple-cobol`. It already holds the base model and the V2 models that the final comparison needs. Do **not** set `MINIPLE_MODAL_VOLUME`.

Open PowerShell in the project folder and set these variables in every new window:

```powershell
$env:PYTHONUTF8 = "1"
```

```powershell
$env:PYTHONIOENCODING = "utf-8"
```

Switch to the branch of this experiment. In GitHub Desktop, choose **Current branch**, then `eval/v33-metrics`. Until the branch is merged, `main` does not have these files.

Check the files on your computer:

```powershell
python scripts/verifica_progetto.py
```

You must see these lines:

```text
Verified training V3.3 with 3500 tasks in 1274 families
Verified final test V3 with 100 tasks, 1200 hidden cases, and its scoring rules
Matched 2883 development v2.2 cases across 260 tasks
```

On Windows without Bash, the command can fail after these lines, when it checks the course starter. The next command repeats every check on Modal, where they all must pass:

```powershell
modal run scripts/modal_app.py::check_env
```

It ends with `OK`. In its output, `git status` lists five deleted files under `replications/audit-v31/`, because the launcher does not upload that folder. If it lists other files, commit them before a run that counts.

## 2. Train three models

The three models use the same data and settings. Only the seed changes, which changes the order of the examples. Each command starts from the base model and reads the 3,500 examples once.

```powershell
modal run scripts/modal_app.py::pilot --steps 0 --one-pass --dataset v3.3 --arm famiglie --seed 1337 --name famiglie-v33-s1337
```

```powershell
modal run scripts/modal_app.py::pilot --steps 0 --one-pass --dataset v3.3 --arm famiglie --seed 1338 --name famiglie-v33-s1338
```

```powershell
modal run scripts/modal_app.py::pilot --steps 0 --one-pass --dataset v3.3 --arm famiglie --seed 1339 --name famiglie-v33-s1339
```

You can run them at the same time in three windows. Keep each window open until its command finishes.

Each line of output is one update. `train_ce` is the loss on the training examples and `dev_ce` the loss on development. Lower is better. Stop if a loss is not a number.

Expected for every seed: **219 updates, 2,444,186 input positions and 1,143,416 assistant targets**. The trainer saves a checkpoint at about 25%, 50%, 75% and 100% of the run and selects the one with the lowest `dev_ce`.

Download the small result files. Repeat with `s1338` and `s1339`:

```powershell
New-Item -ItemType Directory -Force replications/v33/famiglie-v33-s1337
```

```powershell
foreach ($file in "config.json", "metrics.jsonl", "ordine.txt", "result.json") { modal volume get miniple-cobol runs/famiglie-v33-s1337/$file replications/v33/famiglie-v33-s1337/$file }
```

```powershell
Get-Content replications/v33/famiglie-v33-s1337/result.json
```

The `best` entry holds the selected checkpoint and its SHA-256. Copy both to the run log.

## 3. Score on development

Each command writes one answer for each of the 260 tasks. It scores the same answers twice: on the v2.1 cases, to compare with the published V2 numbers, and on the larger v2.2 set, which is the one to report.

```powershell
modal run scripts/modal_app.py::dev_eval --checkpoint runs/famiglie-v33-s1337 --name famiglie-v33-s1337
```

```powershell
modal run scripts/modal_app.py::dev_eval --checkpoint runs/famiglie-v33-s1338 --name famiglie-v33-s1338
```

```powershell
modal run scripts/modal_app.py::dev_eval --checkpoint runs/famiglie-v33-s1339 --name famiglie-v33-s1339
```

Download the answers (`dev.jsonl`) and both reports (`dev.json` for v2.1 and `dev-v22.json` for v2.2). Repeat for the other seeds:

```powershell
New-Item -ItemType Directory -Force replications/v33/famiglie-v33-s1337-dev
```

```powershell
foreach ($file in "dev.jsonl", "dev.json", "dev-v22.json") { modal volume get miniple-cobol runs/famiglie-v33-s1337-dev/$file replications/v33/famiglie-v33-s1337-dev/$file }
```

Compare V3.3 with V2 family sampling, task by task, for all three seeds. This command reads the results saved in `runs/v33/`:

```powershell
python scripts/dettaglio_sviluppo.py
```

The output gives the tasks that only one of the two models solves, the difference in Pass@1 with its 95% interval, and the p-value. [What the metrics mean](EXPERIMENT.md#read-the-stepwise-metrics)

Read some wrong answers yourself. In `dev.jsonl`, `completion` is the answer. In the reports, each task has a `state` and the output of every case.

## 4. Measure general ability

This checks whether training on COBOL made the model worse at other tasks. Run it for seed 1337. After test C, repeat it with `prova-random-s1337` instead of `famiglie-v33-s1337`:

```powershell
modal run scripts/modal_app.py::retention --names famiglie-v33-s1337
```

```powershell
New-Item -ItemType Directory -Force replications/v33/finale
```

```powershell
foreach ($file in "ce", "benchmark") { modal volume get miniple-cobol runs/finale/famiglie-v33-s1337-$file.json replications/v33/finale/famiglie-v33-s1337-$file.json }
```

Compare with the base model and V2 in the [V2 guide](REPLICATE.md#11-course-benchmarks). Use `acc_norm` for HellaSwag and ARC-Challenge, and `acc` for PIQA and ARC-Easy.

## 5. Final test, only once

> Start only when steps 2 to 4 are finished and logged. Run each model once and report the result whatever it is. If a command fails before it writes any answer, log the failure and run it again. After the first answer, do not change the models, the generator, the scorer or the test.

The team ran this test on 2026-12-23, and two models again on 2026-12-27 for [Pass@k](REPORT_V33.md#pass5-and-pass10). Disclose any new run on it as a repetition.

Five models take the test: the base model, V2 with family sampling, V2 with row sampling, V3.3 with seed 1337, and V3.3 in random order with seed 1337. The fifth was added after the development results and before the test. Seed 1337 was chosen before training, so the choice does not depend on the results. Use the same commit for all five. Train the fifth model first, with the commands of [test C](#optional-v33-in-random-order-test-c).

Generate the answers:

```powershell
modal run scripts/modal_app.py::generate --split finale-v3 --checkpoint /repo/miniple-challenge/baselines/50b/final_l3_mix.pt --out runs/finale-v3/base.jsonl
```

```powershell
modal run scripts/modal_app.py::generate --split finale-v3 --checkpoint runs/famiglie --out runs/finale-v3/famiglie-v2.jsonl
```

```powershell
modal run scripts/modal_app.py::generate --split finale-v3 --checkpoint runs/righe --out runs/finale-v3/righe-v2.jsonl
```

```powershell
modal run scripts/modal_app.py::generate --split finale-v3 --checkpoint runs/famiglie-v33-s1337 --out runs/finale-v3/famiglie-v33.jsonl
```

```powershell
modal run scripts/modal_app.py::generate --split finale-v3 --checkpoint runs/prova-random-s1337 --out runs/finale-v3/random-v33.jsonl
```

Score them:

```powershell
foreach ($model in "base", "famiglie-v2", "righe-v2", "famiglie-v33", "random-v33") { modal run scripts/modal_app.py::score --split finale-v3 --generations runs/finale-v3/$model.jsonl --out runs/finale-v3/$model.json }
```

Download everything and run the main comparison:

```powershell
modal volume get miniple-cobol runs/finale-v3 replications/v33/
```

```powershell
python scripts/confronta_modelli.py --new replications/v33/finale-v3/random-v33.json --old replications/v33/finale-v3/famiglie-v2.json
```

Repeat the comparison with `base.json` and `righe-v2.json` as `--old`, and with `famiglie-v33.json` as `--new`.

## Optional: V3.3 in random order (test C)

This is the test that showed how much the order of the exercises matters. It uses the same data, with `--arm righe` instead of `--arm famiglie`. It costs about $0.55 per seed. Run both commands for seeds 1337, 1338 and 1339:

```powershell
modal run scripts/modal_app.py::pilot --steps 0 --one-pass --dataset v3.3 --arm righe --seed 1337 --name prova-random-s1337
```

```powershell
modal run scripts/modal_app.py::dev_eval --checkpoint runs/prova-random-s1337 --name prova-random-s1337
```

Compare all the recipes from the results saved in `runs/v33/`:

```powershell
python scripts/confronta_prove.py
```

```powershell
python scripts/analisi_semi.py
```

## Optional: three epochs (test D)

It costs about $0.80 per seed. Run both commands for seeds 1337, 1338 and 1339, then compare as for test C:

```powershell
modal run scripts/modal_app.py::pilot --steps 0 --dataset v3.3 --arm righe --seed 1337 --order dati/preparazione/epoche-v3.3/random-3-1337.txt --name prova-epoche3-s1337
```

```powershell
modal run scripts/modal_app.py::dev_eval --checkpoint runs/prova-epoche3-s1337 --name prova-epoche3-s1337
```

## Optional: Pass@5 and Pass@10

Sample 10 answers per development task for two models and score them. It takes about 15 minutes and costs about $0.90 per model.

```powershell
modal run --detach scripts/modal_app.py::pass_k --checkpoint runs/famiglie --name famiglie --parts 5
modal run --detach scripts/modal_app.py::pass_k --checkpoint runs/prova-random-s1337 --name prova-random-s1337 --parts 5
```

[Read the results](EXPERIMENT.md#passk)

## 6. Save the evidence

Copy the downloaded files from `replications/v33/` to `runs/v33/`. Do not add checkpoints, which are too large for Git. Then fill in the [run log](RUN_LOG_V33.md) and the tables in the [report](REPORT_V33.md), and commit.

Checkpoints stay on the Modal volume. Record their names and SHA-256, as in the [checkpoint guide](CHECKPOINTS.md).

## How the frozen files were made

You do not need these commands to repeat the experiment. They rebuild the files into `replications/`, so that you can compare them with the frozen ones.

```powershell
modal run scripts/modal_app.py::check_dev_cases --out replications/check-dev.json
```

```powershell
python dati/preparazione/amplia_sviluppo.py --evidence replications/check-dev.json --out-dir replications/sviluppo-v2.2
```

```powershell
modal run scripts/modal_app.py::check_final_test --out replications/check-final.json
```

```powershell
python dati/test-finale/verifica_v3.py --evidence replications/check-final.json --out-dir replications/test-v3-rebuilt
```

## If something goes wrong

| What you see | What to do |
|---|---|
| `FileExistsError` or "The output file already exists" | That name was already used. Check the volume with `modal volume ls miniple-cobol runs` before choosing a new name. |
| `Unexpected SHA-256` | A frozen file changed. Undo the change, or clone again as in the V2 guide. |
| "Container terminated due to preemption" | Modal took the GPU back and restarts the command by itself. Generation starts again from the first task, and incomplete answers are never saved. Training stops with `FileExistsError`: log the failure and train again with a new name. |
| `App create rate limit exceeded` | Wait one minute and run the command again. |
| `charmap` or `UnicodeDecodeError` | Set the two variables of step 1 again. |
| "The reports differ in ..." | The two reports used different cases, scorers or settings. Score both again with the same version. |
