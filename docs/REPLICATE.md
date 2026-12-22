# Replicate the experiment by hand

This guide takes you from an empty computer to the results in the [run log](RUN_LOG.md) by typing every command yourself. No AI tool is needed. Training and generation run on rented GPUs at [Modal](https://modal.com), so your own computer needs no GPU.

Commands are written for **Windows PowerShell**. On Linux or macOS they are the same, except for the PowerShell environment assignments. Use `export NAME=value` on Linux or macOS. To reproduce the scoring without cloud access, start with the [CPU demo](DEMO.md) and saved files in `runs/`.

## Choose the run

For the next training run, complete steps 1–5 to prepare Modal and the official weights. Then use the V3.2.1 one-epoch command. [Launch the next run](DATA.md#launch-the-next-run)

Use steps 6–11 to reproduce the published V2 experiment. The training commands in those steps use the launcher's V2 default and the original token budget. Costs and timings below refer to that experiment.

## What you are replicating

We take the MiniPLE 50B checkpoint (146.5 million parameters, pretrained only) and fine-tune it to complete GnuCOBOL subprograms. We compare:

| Model | How it is made |
|---|---|
| Base | The official checkpoint, unchanged |
| `famiglie` (main) | Fine-tuned, sampling a task family first and then an example |
| `righe` (ablation) | Fine-tuned, sampling examples uniformly |

The main metric is **Pass@1**: the share of tasks where the single generated program compiles and passes all of its test cases.

You do **not** need to rebuild the data. Training, development, and test files are frozen in the repository and checked by SHA-256. The tasks in the source corpus were written with AI assistance; see the [data audit](DATA.md) for their provenance and regeneration.

## Time and cost

| Step | Time | Approximate cost |
|---|---|---:|
| Setup (steps 1 to 5) | 20 to 30 min | a few cents |
| Pilot | 2 min | $0.03 |
| Each full training run | 5 to 7 min | $0.15 |
| Full dev evaluation, one model | 15 to 25 min for a fine-tuned model, about 1 h for the base (its answers never stop) | $0.50 to $1.50 |

New Modal accounts came with free credit when this was written ($30 on ours). Check the current offer and prices on [modal.com/pricing](https://modal.com/pricing), and watch your real spend on the Modal dashboard.

## 1. Install the tools

1. Install [Git](https://git-scm.com/downloads).
2. Install [Python 3.12](https://www.python.org/downloads/). On Windows, tick "Add python.exe to PATH".
3. Create a Modal account at [modal.com](https://modal.com).
4. Install the Modal command line tool and sign in. The second command opens your browser.

```powershell
python -m pip install modal==1.7.0
```

```powershell
modal setup
```

## 2. Get the code

Clone with line-ending conversion switched off, so that Windows does not rewrite files whose checksums are verified.

```powershell
git -c core.autocrlf=false clone --recurse-submodules https://github.com/AlexThunder01/miniple-cobol.git
```

```powershell
cd miniple-cobol
```

Set these two variables in **every new PowerShell window**. Without them, some scripts fail on Windows with a `charmap` encoding error.

```powershell
$env:PYTHONUTF8 = "1"
```

```powershell
$env:PYTHONIOENCODING = "utf-8"
```

All following commands are run from the `miniple-cobol` folder. Use PowerShell rather than Git Bash, which rewrites paths such as `/repo/...`.

## 3. Check the files on your computer

```powershell
python scripts/verifica_progetto.py
```

Expected lines include:

```text
Verified MiniPLE at commit 99aa2da1d91f8873be886a2662cdc4d8d21f2547
Verified training, development, and final test checksums
Matched 920 development cases across 260 tasks
```

If a checksum fails, do not continue. Delete the folder and clone again as in step 2.

## 4. Check the cloud environment

This builds the container image (Python 3.12, PyTorch 2.8, FlashAttention, GnuCOBOL 3.2, Bubblewrap) and runs the project tests inside it. The first build takes several minutes.

```powershell
modal run scripts/modal_app.py::check_env
```

You should see `cobc (GnuCOBOL) 3.2.0`, the three lines from step 3, and a passing test summary. The `git status` section should be empty. If it lists files, you have uncommitted changes, and your runs will be recorded as `dirty`.

## 5. Download the base model

Choose an unused Modal volume for the replication. The launcher creates it on first use and writes under its `runs/` directory. The original team volume is named `miniple-cobol`.

```powershell
$env:MINIPLE_MODAL_VOLUME = "miniple-cobol-replica"
```

On Linux or macOS, use `export MINIPLE_MODAL_VOLUME=miniple-cobol-replica`. Set the variable again when opening a new terminal.

```powershell
modal run scripts/modal_app.py::fetch_weights
```

The last line must start with `957249a427b31e4237063cdc70d789551da6971c3da106a27a8c623d043a7898`.

## Rules before you run anything

- **Run names must be new.** A script refuses to overwrite an existing folder. If the volume already holds `famiglie`, use for example `famiglie-replica`, and use that name in later commands.
- **Keep the terminal open** and the computer awake until a command finishes.
- **Write down each run** in the [run log](RUN_LOG.md): command, git commit (`git rev-parse HEAD`), results, and cost.

List what is already on the volume with:

```powershell
modal volume ls $env:MINIPLE_MODAL_VOLUME runs
```

## 6. Run the pilot

This 20-update pilot is part of the V2 reproduction. For the V3.2.1 follow-up, use the [one-epoch training command](DATA.md#launch-the-next-run).

```powershell
modal run scripts/modal_app.py::pilot --steps 20 --name pilot
```

Each line of output is a training update. `train_ce` is the training loss, `dev_ce` the loss on development data (lower is better), and `peak_allocated_bytes` the GPU memory used.

Our values: `dev_ce` goes from **1.905** to **0.488**, with a peak of about **4.3 GB**. Stop and investigate if the loss is not a finite number.

## 7. Train the two models

`--steps 0` means the full token budget.

```powershell
modal run scripts/modal_app.py::pilot --steps 0 --name famiglie --arm famiglie
```

```powershell
modal run scripts/modal_app.py::pilot --steps 0 --name righe --arm righe
```

The trainer validates at 25, 50, 75, and 100% of the budget and keeps the checkpoint with the **lowest development loss**. Our values:

| Run | Updates | Input positions | Dev CE at the four checks | Selected checkpoint |
|---|---:|---:|---|---|
| `famiglie` | 192 | 1,648,930 | 0.348, 0.281, **0.246**, 0.256 | `step-144.pt` |
| `righe` | 195 | 1,649,593 | 0.319, **0.272**, 0.276, 0.276 | `step-98.pt` |

The update counts and input positions must match exactly. Losses can differ in the later decimals, because GPU arithmetic is not perfectly repeatable.

Download the small result files (not the checkpoints) and look at the selection:

```powershell
New-Item -ItemType Directory -Force replications/famiglie
modal volume get $env:MINIPLE_MODAL_VOLUME runs/famiglie/result.json replications/famiglie/result.json
```

```powershell
Get-Content replications/famiglie/result.json
```

The `best` entry names the selected checkpoint. Repeat for `righe`.

## 8. Evaluate on development data

Each command generates one answer for each of the 260 development tasks, then compiles and tests them in a sandbox. `runs/famiglie` automatically means that run's selected checkpoint.

```powershell
modal run scripts/modal_app.py::dev_eval --checkpoint runs/famiglie --name famiglie
```

```powershell
modal run scripts/modal_app.py::dev_eval --checkpoint runs/righe --name righe
```

```powershell
modal run scripts/modal_app.py::dev_eval --checkpoint base --name base
```

The last printed line is the summary: `passed`, `compiled`, `prompts_all_checks`, and `checks_passed`. Our values:

| Model | Passed | Compiled | All 4 instruction checks |
|---|---:|---:|---:|
| Base, zero-shot | 0 / 260 | 0 | 0 |
| `famiglie` | 32 / 260 | 220 | 250 |
| `righe` | 10 / 260 | 151 | 189 |

Small differences of a few tasks are possible, because greedy decoding on a GPU is not guaranteed to repeat exactly. Our `famiglie` and base numbers were produced before early stopping was added to the generator; `righe` was produced with it.

Check the stop reasons in `dev.jsonl`: without `--few-shot`, every line must say `assistant_end` or `limit`. If you see `end_program`, your copy of the generator has a bug fixed on 2026-12-08; run `git pull`.

**Pass rate per family.** 26 of our 32 passes come from one family of near-identical tasks, so also report the family-level numbers. Download the report, then run the one-line script:

```powershell
New-Item -ItemType Directory -Force replications/famiglie-dev
modal volume get $env:MINIPLE_MODAL_VOLUME runs/famiglie-dev/dev.json replications/famiglie-dev/dev.json
```

```powershell
python -c "import json,collections as c;d={r['task_id']:r['family_id'] for r in map(json.loads,open('dati/preparazione/sviluppo-v2.1/dev.jsonl',encoding='utf-8'))};f=c.defaultdict(list);[f[d[x['task_id']]].append(x['passed']) for x in json.load(open('replications/famiglie-dev/dev.json',encoding='utf-8'))['exercises']];print(sum(any(v) for v in f.values()),'of',len(f),'families have a pass; mean family pass rate',round(sum(sum(v)/len(v) for v in f.values())/len(f),4))"
```

Ours: 7 of 105 families, mean 0.0524.

**Read some failures yourself.** Download `dev.jsonl` the same way. Each line holds a `task_id` and the model's `completion`. In `dev.json`, each exercise has a `state` (`pass`, `failed_cases`, `compile_error`, `assembly_error`) and, for compile errors, the compiler message. Compare with the reference answer in `dati/preparazione/sviluppo-v2.1/dev.jsonl`.

## 9. Optional: few-shot base model and extra seeds

Few-shot gives the base model example programs before the task. `--few-shot` accepts 0 to 4, and `--limit 20` restricts the test to 20 tasks.

```powershell
modal run scripts/modal_app.py::dev_eval --checkpoint base --name base-fewshot2 --few-shot 2 --limit 20
```

In our tests with 1, 2, and 3 examples in the default `plain` format, the base model passed none of the 20 tasks. A `chat`-format check with 2 examples was stopped after 15 prompts and not scored.

Extra seeds repeat the main training with a different random order:

```powershell
modal run scripts/modal_app.py::pilot --steps 0 --name famiglie-s1338 --arm famiglie --seed 1338
```

```powershell
modal run scripts/modal_app.py::pilot --steps 0 --name famiglie-s1339 --arm famiglie --seed 1339
```

Our values:

| Seed | Updates | Input positions | Best dev CE | Selected checkpoint |
|---:|---:|---:|---:|---|
| 1337 | 192 | 1,648,930 | 0.246 | `step-144.pt` |
| 1338 | 195 | 1,648,565 | 0.251 | `step-148.pt` |
| 1339 | 193 | 1,649,646 | 0.268 | `step-145.pt` |

To get their Pass@1, evaluate them as in step 8, for example:

```powershell
modal run scripts/modal_app.py::dev_eval --checkpoint runs/famiglie-s1338 --name famiglie-s1338
```

Our dev results:

| Seed | Passed | Compiled | Mean family pass rate |
|---:|---:|---:|---:|
| 1337 | 32 / 260 | 220 | 5.2% |
| 1338 | 32 / 260 | 213 | 5.2% |
| 1339 | 28 / 260 | 212 | 3.8% |

To get the family rate for another run, change the folder name in the one-line script of step 8.

## 10. Final test (only once, at the end)

> **We ran this once, on 2026-12-08.** Run it only to reproduce those numbers. Do not change anything about the models or the generator to improve them: the 50 tasks are no longer unseen.

Run generation and then scoring for each of the three models. For the base model:

```powershell
modal run scripts/modal_app.py::generate --checkpoint /repo/miniple-challenge/baselines/50b/final_l3_mix.pt --out runs/finale/base.jsonl --split finale
```

```powershell
modal run scripts/modal_app.py::score --generations runs/finale/base.jsonl --out runs/finale/base.json --split finale
```

For the fine-tuned models, replace the checkpoint with `runs/famiglie` or `runs/righe`, and `base` in the file names with `famiglie` or `righe`. Use the same code revision for all three, or the comparison script will refuse them.

If Modal answers `App create rate limit exceeded`, wait a minute and run that command again.

Then download the folder and compare:

```powershell
New-Item -ItemType Directory -Force replications
```

```powershell
modal volume get $env:MINIPLE_MODAL_VOLUME runs/finale replications/finale
```

```powershell
python scripts/confronta_esiti.py --dir replications/finale --sft famiglie
```

```powershell
python scripts/confronta_esiti.py --dir replications/finale --sft righe
```

The output gives the passes of each model, the difference in percentage points, and which tasks were gained (`guadagni`) and lost (`perdite`).

Our results:

| Model | Pass@1 | Compiled | Prompts with all 4 checks | Instruction checks |
|---|---:|---:|---:|---:|
| Base | 0 / 50 | 0 | 0 / 50 | 0 / 200 |
| `famiglie` | 0 / 50 | 32 | 46 / 50 | 195 / 200 |
| `righe` | 0 / 50 | 27 | 42 / 50 | 185 / 200 |

## 11. Course benchmarks

This measures whether fine-tuning hurts the model's general ability: validation loss and four multiple-choice benchmarks. It takes about 5 minutes per model and runs the three models in parallel.

```powershell
modal run scripts/modal_app.py::retention --names base,famiglie,righe
```

Results are written to `runs/finale/` on the volume. The launcher refuses existing output paths. Create `replications/finale` on your computer before downloading the files.

```powershell
modal volume get $env:MINIPLE_MODAL_VOLUME runs/finale/famiglie-benchmark.json replications/finale/famiglie-benchmark.json
```

```powershell
modal volume get $env:MINIPLE_MODAL_VOLUME runs/finale/famiglie-ce.json replications/finale/famiglie-ce.json
```

Report `acc_norm` for HellaSwag and ARC-Challenge, and `acc` for PIQA and ARC-Easy. Our values (accuracies in percent):

| Model | Validation CE (perplexity) | HellaSwag `acc_norm` | PIQA `acc` | ARC-Easy `acc` | ARC-Challenge `acc_norm` |
|---|---:|---:|---:|---:|---:|
| Course's published 50B | 2.7997 | 39.23 | 67.95 | 58.38 | 27.65 |
| Base 50B (our run) | 2.7995 (16.4) | 39.14 | 68.01 | 58.42 | 27.99 |
| `famiglie` | 3.2912 (26.9) | 38.73 | 65.51 | 56.61 | 31.57 |
| `righe` | 3.1944 (24.4) | 39.09 | 67.14 | 57.45 | 29.69 |

## Troubleshooting

| Symptom | Fix |
|---|---|
| `charmap` or `UnicodeDecodeError` | Run the two `$env:` lines in step 2 again. |
| Checksum mismatch | Clone again with `core.autocrlf=false`. |
| "The output file already exists" or `FileExistsError` | Use a new run name. |
| `git status` lists files in `check_env` | Commit or undo your changes before a run that counts. |
| `git push` rejected for authentication | Run `git push` in your own terminal and sign in when the browser opens. |
| `modal` is not recognized | Use `python -m modal` in place of `modal`. |

## Doing it without Modal

On your own Linux machine with an RTX 3090, follow the [experiment guide](EXPERIMENT.md), which runs the same Python scripts directly.
