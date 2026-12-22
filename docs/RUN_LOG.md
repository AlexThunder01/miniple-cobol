# Run log

This is a chronological record of every GPU run and evaluation, so the whole team can follow what was done, why, what it cost, and what it showed. Add an entry **each time** something runs, including failed or aborted runs. Newest entries go at the bottom. Times are in CET (UTC+1).

The summary table in the [proposal run ledger](../PROPOSAL.md#run-ledger) points here for details.

## How to add an entry

Copy this template and fill in every field. Use measured values only.

```markdown
### YYYY-MM-DD HH:MM CET · <run name>

- **Who:** <person, and whether an agent ran it>
- **Goal:** <what the run checks or produces>
- **Where:** <GPU and platform>, image and package versions
- **Revision:** <git commit>, dirty flag, untracked files that matter
- **Command:** <exact command(s)>
- **Config:** arm, seed, updates, input positions, assistant targets, other settings that differ from the defaults
- **Outputs:** <volume/folder paths, checkpoint names and SHA-256>
- **Results:** <metrics: dev CE, Pass@1, memory, throughput>
- **Time and cost:** <container wall time, estimated cost>
- **Notes and decision:** <what we learned, what comes next>
```

## Where runs execute

Modal does not offer the RTX 3090 named in the course protocol, so GPU runs use a Modal **A10G** (Ampere, 24 GB; reported by `nvidia-smi` as `NVIDIA A10`, 23,028 MiB) as the closest 24 GB equivalent. The report must state this substitution. Scoring runs on Modal CPU containers, where the Bubblewrap sandbox works.

- **Launcher:** [`scripts/modal_app.py`](../scripts/modal_app.py). It builds the image, copies the repository (including `.git`, so runs record the real revision), and mounts the volume. Its docstring lists the commands.
- **Image:** `python:3.12-slim-trixie`, Python 3.12.16, PyTorch 2.8.0+cu128, flash-attn 2.8.3.post1, liger-kernel 0.8.4, GnuCOBOL 3.2.0, Bubblewrap 0.12.0. The full `pip freeze` of each training run is saved next to it as `runs/<name>-ambiente.txt`.
- **Storage:** Modal volume `miniple-cobol`. The official 50B checkpoint is at `weights/50b/final_l3_mix.pt` (SHA-256 `957249a4…7898`, verified), and each run writes to `runs/<name>/`. Download a run with `modal volume get miniple-cobol runs/<name> runs/`.
- **Pricing used for estimates:** A10G at $0.000306/s (about $1.10/h), plus CPU and memory, about $1.40/h in total for the GPU functions. [Modal pricing](https://modal.com/pricing)

## Entries

### 2026-12-07 18:50 CET · Environment check and weight download

- **Who:** Luca, with Claude running the commands.
- **Goal:** Build the Modal image and check that the pipeline runs there before using the GPU.
- **Where:** Modal CPU containers.
- **Revision:** `8514495`, with `scripts/modal_app.py` untracked.
- **Command:** `modal run scripts/modal_app.py::check_env` and `modal run scripts/modal_app.py::fetch_weights`
- **Results:** `verifica_progetto.py` passed: submodule at `99aa2da`, frozen training, development and final-test checksums, and 920 development cases across 260 tasks. All 5 team CPU tests passed, including the scorer tests that compile and run COBOL inside Bubblewrap. The 50B checkpoint (1.41 GB) was downloaded and its SHA-256 matched the manifest.
- **Time and cost:** Under 4 minutes of CPU time in total, a few cents.
- **Notes and decision:** The environment matches the course requirements: Python 3.12, PyTorch 2.8, FlashAttention, and GnuCOBOL 3.2.

### 2026-12-07 18:54 CET · `pilot` (20-update trainer check)

- **Who:** Luca, with Claude running the commands.
- **Goal:** Check memory, throughput, finite loss and gradients, and checkpoint writes before the full runs. This is the "Pilot" row of the proposal ledger.
- **Where:** Modal A10G (`NVIDIA A10`, 23,028 MiB, driver 620.70.06).
- **Revision:** `8514495`. `dirty: true` only because `scripts/modal_app.py` was untracked at that time. No pipeline file was modified.
- **Command:** `modal run scripts/modal_app.py::pilot --steps 20 --name pilot`, which runs `python scripts/train_sft.py --device cuda --arm famiglie --out runs/pilot --pilot-steps 20`
- **Config:** family sampling, seed 1337, BF16 autocast, flash attention, chunked loss, accumulation 16, microbatch 1. The 20 updates cover 320 sequences (259 distinct), **175,819 input positions and 79,546 assistant targets**. The learning-rate schedule spans only these 20 updates, peaking at 5e-5 and ending at 5e-6, so it is not the schedule of the full run.
- **Outputs:** volume `runs/pilot/`, containing `config.json`, `metrics.jsonl`, `ordine.txt`, `result.json`, and checkpoints `step-6.pt`, `step-10.pt`, `step-15.pt`, `step-20.pt`. The best checkpoint is `step-20.pt`, SHA-256 `c477c9e055c0a2bef7809add8440964a2476bea9a0ee43a2a3017bbba4bbe90c`.
- **Results:**

  | Update | Input positions | Train CE | Dev CE (260 examples) | Grad norm |
  |---:|---:|---:|---:|---:|
  | 0 | 0 | – | 1.905 | – |
  | 6 | 51,216 | 0.829 | 0.748 | 4.04 |
  | 10 | 91,275 | 0.417 | 0.592 | 2.51 |
  | 15 | 135,256 | 0.310 | 0.510 | 1.95 |
  | 20 | 175,819 | 0.454 | 0.488 | 2.25 |

  - Loss and gradients were finite throughout. The gradient norm before clipping fell from 15.8 to about 2.
  - Peak allocated memory was **4.30 GB** (4,304,034,816 bytes), well below the 22 GiB target.
  - Training throughput was about **6,900 input positions/s**: 167,434 positions between updates 1 and 20 took 47.0 s, of which 22.7 s were three validations with checkpoint writes. One validation pass over the 260 dev examples with a checkpoint save takes about 7.5 s.
  - The trainer's elapsed time was 63 s.
- **Time and cost:** 93 s of container wall time, about **$0.03**.
- **Notes and decision:** The memory and throughput leave a large margin. A full arm (1.65M input positions) should take about 4 minutes of training, plus 5 validations, about 6 minutes and $0.15 per run. This is much less than the proposal's estimate of 0.5–1.0 h.

### 2026-12-07 18:56 CET · `pilot-dev20` (end-to-end dev evaluation check)

- **Who:** Luca, with Claude running the commands.
- **Goal:** Check that generation and scoring run end to end on development data. This is not a quality measurement.
- **Where:** Modal A10G for generation, Modal CPU for scoring.
- **Revision:** `8514495`, with `scripts/modal_app.py` untracked.
- **Command:** `modal run scripts/modal_app.py::dev_eval --checkpoint runs/pilot --name pilot --limit 20`, which runs
  - `python scripts/genera_cobol.py --device cuda --checkpoint runs/pilot --split dev --out runs/pilot-dev20/dev.jsonl --limit 20`
  - `python scripts/valuta_cobol.py --split dev --generazioni runs/pilot-dev20/dev.jsonl --out runs/pilot-dev20/dev.json`
- **Config:** the pilot's best checkpoint (`step-20.pt`), greedy decoding, a limit of 1,024 new tokens, and the first 20 dev prompts.
- **Outputs:** volume `runs/pilot-dev20/dev.jsonl` and `dev.json`. Generations SHA-256 `99d28f5b…8142`, scorer SHA-256 `cab5ef41…5e75`.
- **Results:** 20 received out of 260 (the full denominator is kept). Passed 0, compiled 0, instruction checks passed 22 of the 80 that were scored. 19 of 20 answers hit the 1,024-token limit without emitting `assistant_end`. The model writes a plausible program and `END PROGRAM`, then repeats fragments (for example ` pione       MOVE 0 TO WS-J …`) until the limit, so the extra text after `END PROGRAM` causes a compile error.
- **Time and cost:** generation took 316 s, about $0.12 (about 15 s per prompt at the 1,024-token limit). Scoring cost a few cents.
- **Notes and decision:** The pipeline works end to end: GPU generation, transfer through the volume, GnuCOBOL compilation, the sandboxed run, and the report. After only 20 updates the model has not yet learned to end its answer. The `assistant_end` token never appears in pretraining and is 1 target out of several hundred per example. The full run will show whether stopping is learned. When answers run to the limit, generation (one prompt at a time) dominates cost: a full dev evaluation costs about $1.60 at the limit, or about $0.50 if answers stop normally.

### 2026-12-07 19:17 CET · `famiglie` (main SFT run, family sampling)

- **Who:** Luca approved the run, and Claude ran the commands.
- **Goal:** Run the main arm of the experiment: full-weight SFT with uniform family sampling over the whole input budget, then select a checkpoint on development CE.
- **Where:** Modal A10G (`NVIDIA A10`, 23,028 MiB, driver 620.70.06).
- **Revision:** `0065fb3`. `config.json` records `dirty: true`, but no tracked file differed from the commit. The only untracked path in the container was the `runs` symlink that the launcher creates to reach the volume. `.gitignore` has `/runs/`, which matches a directory but not a symlink. The launcher fix that excludes it is pending.
- **Command:** `modal run scripts/modal_app.py::pilot --steps 0 --name famiglie`, which runs `python scripts/train_sft.py --device cuda --arm famiglie --out runs/famiglie`
- **Config:** family sampling, seed 1337, BF16 autocast, flash attention, chunked loss, AdamW (weight decay 0.01, clipping 1.0), peak learning rate 5e-5 with 5% warmup and cosine decay to 5e-6, accumulation 16, microbatch 1. **192 updates, 3,059 sequences (964 distinct examples, 592 families), 1,648,930 input positions, and 730,125 assistant targets**, exactly the counts planned in the proposal.
- **Outputs:** volume `runs/famiglie/`, containing `config.json`, `metrics.jsonl`, `ordine.txt`, `result.json`, and four checkpoints. The pip freeze is in `runs/famiglie-ambiente.txt`.
- **Results:**

  | Update | Input positions | Assistant targets | Train CE (that update) | Dev CE (260 examples) | Checkpoint SHA-256 |
  |---:|---:|---:|---:|---:|---|
  | 0 | 0 | 0 | – | 1.9051 | official 50B |
  | 48 | 412,572 | 182,422 | 0.234 | 0.3481 | `step-48.pt` `0f6a5722…` |
  | 97 | 833,579 | 368,119 | 0.100 | 0.2808 | `step-97.pt` `4f2c0e6d…` |
  | **144** | **1,243,847** | **551,316** | 0.046 | **0.2458** | **`step-144.pt` `9286cd77473f4dfbca553549219e53f79303e0b96af804d921bf00a2ccaca073`** |
  | 192 | 1,648,930 | 730,125 | 0.040 | 0.2558 | `step-192.pt` `21070fbe…` |

  - **The selected checkpoint is `step-144.pt`**, the lowest dev CE after at least one update. Dev CE rises slightly in the last quarter while train CE keeps falling, an early sign of overfitting on the second pass through the data.
  - Loss and gradients were finite throughout. Peak allocated memory was **4.31 GB**.
  - Throughput was about **7,100 input positions/s**: the 192 updates took 261 s, including three validations with checkpoint writes of about 7.5 s each.
- **Time and cost:** 290 s of container wall time, about **$0.11**.
- **Notes and decision:** The training cost is negligible, so the ablation and extra seeds are cheap. Use `step-144.pt` for development and final evaluation of this arm.

### 2026-12-07 19:23 CET · `famiglie-dev20` (quick dev check of the main run)

- **Who:** Claude, as the check after the approved main run.
- **Goal:** Check whether the trained model learned to stop and produce programs that compile. This is not the full development evaluation.
- **Where:** Modal A10G for generation, Modal CPU for scoring.
- **Revision:** `0065fb3`.
- **Command:** `modal run scripts/modal_app.py::dev_eval --checkpoint runs/famiglie --name famiglie --limit 20`, which runs `genera_cobol.py --split dev --limit 20`, then `valuta_cobol.py --split dev`.
- **Config:** `runs/famiglie` resolves to `step-144.pt`. Greedy decoding with a limit of 1,024 new tokens, on the first 20 dev prompts.
- **Outputs:** volume `runs/famiglie-dev20/dev.jsonl` and `dev.json`. Generations SHA-256 `16f42d6e…afe2`.
- **Results:** 20 received out of 260. **Passed 1, compiled 19**, 18 prompts met all four instruction checks, and 75 of 80 instruction checks passed. 18 of 20 answers ended with `assistant_end`. The other two (`ACRONYM`, `APPEND`) hit the 1,024-token limit. Compare with the pilot: 0 compiled, and 19 of 20 hit the limit.
- **Time and cost:** generation took 293 s, about $0.11, plus a few cents of scoring.
- **Notes and decision:** SFT taught the format: the model writes only the missing lines, uses the right signature, ends with `GOBACK` and `END PROGRAM`, and stops. The failures are semantic, not caused by the scorer. For example, `AVERAGE-TWO` computes `L-A * L-B` instead of `(L-A + L-B) / 2`, and `BMI` divides by height instead of height squared. Both compile and fail on wrong values. The first 20 prompts are alphabetical and include a run of similar `CMPF…RSUM` tasks, so this sample does not estimate dev Pass@1. The next steps are the full 260-prompt dev evaluation of `step-144.pt`, and of the base model as a control.

### 2026-12-07 19:38 CET · `famiglie-dev` and `base-dev` (full development evaluation)

- **Who:** Luca approved, and Claude ran the commands. The two evaluations ran in parallel on separate containers.
- **Goal:** Measure Pass@1 on all 260 development tasks (920 cases) for the selected SFT checkpoint and for the base model as the control. Development is for diagnosis and selection only. The final test was not touched.
- **Where:** Modal A10G for generation, Modal CPU for scoring.
- **Revision:** `3166d1b`. Scorer SHA-256 `cab5ef41…5e75`, MiniPLE `99aa2da`, GnuCOBOL 3.2.0.
- **Commands:**
  - `modal run scripts/modal_app.py::dev_eval --checkpoint runs/famiglie --name famiglie`
  - `modal run scripts/modal_app.py::dev_eval --checkpoint base --name base`
  - Each runs `genera_cobol.py --split dev`, then `valuta_cobol.py --split dev`.
- **Config:** greedy decoding, a limit of 1,024 new tokens, and BF16 weights for generation. `runs/famiglie` resolves to `step-144.pt` (checkpoint SHA-256 `9286cd77…`). The base model is the official 50B checkpoint (`957249a4…`), prompted zero-shot with the same chat template.
- **Outputs:** volume `runs/famiglie-dev/` and `runs/base-dev/`, each with `dev.jsonl` and `dev.json`. Generations SHA-256: SFT `d08a52d9…014b`, base `45d475a2…b443`.
- **Results:**

  | Model | Pass@1 | Compiled | All 4 instruction checks | Checks passed | Stopped with `assistant_end` | Mean tokens generated |
  |---|---:|---:|---:|---:|---:|---:|
  | Base 50B, zero-shot | **0 / 260 (0.0%)** | 0 | 0 / 260 | 0 / 1,040 | 0 / 260 | 1,024 |
  | SFT `step-144.pt` | **32 / 260 (12.3%)** | 220 (84.6%) | 250 / 260 | 1,020 / 1,040 | 255 / 260 | 205 |

  - **SFT task outcomes:** 32 pass, 188 compile but fail at least one case, 38 compile errors, and 2 answers whose code cannot be inserted into the template (`MIR-MAX-SUM-WINDOW`, `V-INVERT-CASE`). By case, 81 pass, 603 give a wrong value, and 55 give a runtime error.
  - **The SFT passes are concentrated in one family.** 26 of the 32 passes come from the 26 tasks of family `F-DEC-ADD-001`, a set of near-identical decimal-addition variants. Outside that family the model passes 6 of 234 tasks (2.6%). Only 7 of 105 families have any pass, and the mean family-level pass rate is 5.2%. The other passes are `ARRAY-SUM-FLOAT`, `CONE-VOLUME`, `FILTER-NONZERO`, `INCH-TO-CM`, `PRESSURE`, and `V-LESS-OR-EQUAL-K`.
  - **Base model:** zero-shot, the base model never produces the expected format. It echoes the instruction and then repeats a token (after an opening code fence it writes `Cobol powdobol powdobol …`) until the limit, so no answer can be inserted into the template. This is expected for a pretrained-only model that has never seen the chat markers. It shows that zero-shot is not an informative control, which is why the proposal also plans a few-shot baseline.
  - **SFT compile errors** include a broken fixed-format string continuation (`ACRONYM`), output cut off at the limit (`APPEND`), and an intrinsic function misused (`GCD-TWO`).
- **Time and cost:** generation took 3,803 s (SFT) and 3,672 s (base), about $1.45 each including CPU and memory, plus a few cents of scoring. The generator decodes all 1,024 tokens for every prompt even when the model stops early, which is why the SFT run is no faster than the base run.
- **Notes and decision:**
  - SFT reliably teaches the task format: 96% of answers meet all four instruction checks, and 85% compile. Correctness is the bottleneck, which is plausible for a 146M model.
  - Report headline dev Pass@1 together with the family-level rate, because one large family dominates the task-level number. The final test has 50 distinct tasks, so it does not have this problem.
  - The zero-shot base result is a floor, not a fair comparison. The planned few-shot base baseline (the 4 anchors in `dati/qwen-cobol/coboleval_format.py`) is the meaningful control. The generator needs a few-shot option first.
  - The next options are the row-sampling ablation (about $0.11 to train), a `--seed` flag for the extra seeds, early stopping in generation to cut evaluation cost, and the final-test evaluation once selection is settled.

### 2026-12-07 22:02 CET · Generator changes: early stopping and few-shot mode (20-prompt checks)

- **Who:** Luca approved, and Claude made the changes and ran the checks.
- **Goal:** Add a `--seed` flag to the trainer, stop generation when an answer is finished, and add a few-shot mode for the base-model baseline.
- **Where:** Modal A10G for generation, Modal CPU for scoring and tests.
- **Revision:** `664e7de` plus uncommitted changes to `genera_cobol.py`, `train_sft.py`, and `modal_app.py`. The repository verifier and all 5 CPU tests passed with the changes.
- **Changes:**
  - `train_sft.py --seed` seeds the sampler and torch. The default stays 1337.
  - `genera_cobol.py` now stops decoding once the answer is finished, checking every 32 tokens, instead of always decoding up to the limit.
  - `genera_cobol.py --few-shot N --few-shot-format plain|chat` prepends N of the 4 hand-written anchors in `dati/qwen-cobol/coboleval_format.py`, none of which appears in train, dev, or test. `plain` gives complete COBOL programs followed by the target skeleton and stops after `END PROGRAM`. `chat` puts the examples in earlier chat turns.
- **Commands:** `modal run scripts/modal_app.py::dev_eval --checkpoint <runs/famiglie|base> --name <name> --limit 20 [--few-shot N]`
- **Results, early stopping:** with the first early-stopping version (`famiglie-es-dev20`, generator `9cff4d76…`, correct stopping rule), all 20 completions are identical to those in the full dev run `famiglie-dev`. The later version (`famiglie-es2-dev20`, generator `46fa73bf…`) also gives 20 identical completions, but it has the stopping bug described in the 2026-12-08 entries, so `famiglie-es-dev20` is the valid evidence. *(Corrected in the 2026-12-08 audit.)* Generation took 105 s instead of about 293 s. A full dev evaluation should now cost roughly $0.50 instead of $1.45 (estimate, not yet measured).
- **Results, few-shot base model (first 20 dev prompts):**

  | Format | Examples | Compiled | Passed | Run folder |
  |---|---:|---:|---:|---|
  | chat | 2 | – | – | `base-fs2-dev20` (stopped after 15 of 20 prompts, `partial.jsonl` only, never scored; all 15 hit the limit) |
  | plain | 1 | 0 | 0 | `base-plain1-dev20` |
  | plain | 2 | 0 | 0 | `base-plain2-dev20` |
  | plain | 3 | 0 | 0 | `base-plain3-dev20` |

  The base model repeats comment lines or `END-IF` until the limit. A separate probe compared KV-cached and uncached greedy decoding on 4 long prompts. Two agreed on all 48 tokens, one on 37, and one differed from the first token, but both paths produced the same kind of repetitive output. So the failure is not caused by the cache. The cause of the two differences was not investigated (BF16 numerics are a guess).
- **Reproducibility caveat:** two runs of the *old* generator on the same checkpoint and prompts (`famiglie-dev20` and `famiglie-dev`) differed on 3 of 20 completions. Greedy BF16 generation is not guaranteed to be identical across containers, so small Pass@1 differences should not be over-read.
- **Time and cost:** about $0.60 in total.
- **Notes and decision:** The few-shot baseline works mechanically, but in these checks the base model scored 0 on every variant tried. The full 260-prompt few-shot run has not been done. *(Audit note, 2026-12-08: only `base-plain2-dev20` and the partial `base-fs2-dev20` were downloaded to `runs/`; `base-plain1-dev20` and `base-plain3-dev20` are only on the Modal volume.)*

### 2026-12-07 22:10 CET · `righe` (row-sampling ablation)

- **Who:** Luca approved, and Claude ran the command.
- **Goal:** Train the ablation arm (uniform row sampling) at the matched input budget.
- **Where:** Modal A10G (reported as `NVIDIA A10G`, 23,028 MiB, driver 620.70.06; the main run's container reported `NVIDIA A10`).
- **Revision:** `664e7de`, `dirty: false`. Run from a clean local clone of that commit, so the uncommitted generator changes were not included. `664e7de` was not yet pushed to GitHub.
- **Command:** `modal run scripts/modal_app.py::pilot --steps 0 --name righe --arm righe`, which runs `python scripts/train_sft.py --device cuda --arm righe --out runs/righe`
- **Config:** same as `famiglie` except the sampling. Seed 1337, **195 updates, 3,119 sequences (1,375 distinct examples, 551 families), 1,649,593 input positions, and 705,035 assistant targets**, as planned in the proposal.
- **Outputs:** volume `runs/righe/`.
- **Results:**

  | Update | Input positions | Train CE (that update) | Dev CE | Checkpoint SHA-256 |
  |---:|---:|---:|---:|---|
  | 0 | 0 | – | 1.9050 | official 50B |
  | 48 | 414,357 | 0.191 | 0.3187 | `step-48.pt` `6246a40f…` |
  | **98** | **831,379** | 0.046 | **0.2720** | **`step-98.pt` `93727280c5672dd651a9f6646389eac091f2107138e28546e5977f541b051033`** |
  | 147 | 1,246,755 | 0.058 | 0.2765 | `step-147.pt` `50875680…` |
  | 195 | 1,649,593 | 0.074 | 0.2764 | `step-195.pt` `146ea02e…` |

  - **Selected: `step-98.pt`.** Its dev CE (0.272) is higher than the family-sampling arm's selected checkpoint (0.246).
  - Peak allocated memory was 4.32 GB.
- **Time and cost:** 389 s of container wall time, about $0.15.
- **Notes and decision:** On dev CE, family sampling is ahead. Dev Pass@1 for this arm has not been measured yet.

### 2026-12-08 12:52 CET · `famiglie-s1338` and `famiglie-s1339` (extra seeds, family sampling)

- **Who:** Luca approved, and Claude ran the commands.
- **Goal:** Repeat the main training with two other seeds to see how much the result depends on the seed.
- **Where:** Modal A10G (the containers reported `NVIDIA A10` for seed 1338 and `NVIDIA A10G` for seed 1339).
- **Revision:** `d218c14`, `dirty: false`.
- **Commands:** `modal run scripts/modal_app.py::pilot --steps 0 --name famiglie-s1338 --arm famiglie --seed 1338`, and the same with `1339`.
- **Config:** same as `famiglie` except the seed, which changes the sampled sequence.
- **Outputs:** volume `runs/famiglie-s1338/` and `runs/famiglie-s1339/`.
- **Results:**

  | Seed | Updates | Input positions | Assistant targets | Dev CE at 25, 50, 75, 100% | Selected checkpoint |
  |---:|---:|---:|---:|---|---|
  | 1337 | 192 | 1,648,930 | 730,125 | 0.3481, 0.2808, **0.2458**, 0.2558 | `step-144.pt` `9286cd77…` |
  | 1338 | 195 | 1,648,565 | 709,841 | 0.3149, 0.2709, **0.2506**, 0.2565 | `step-148.pt` `0b9307ef38219ac7f07eed56c9e3bb607d770964d8910bbc91cda82a8ed518ab` |
  | 1339 | 193 | 1,649,646 | 723,017 | 0.3225, 0.2847, **0.2680**, 0.2704 | `step-145.pt` `abc722bfd026f5d1930f6858f1b1ab0d82563a237827f31b1f21e468ec2eefcf` |

  - Selected dev CE over the three seeds: mean **0.255**, sample standard deviation 0.012, range 0.246 to 0.268.
  - All three seeds select the 75% checkpoint. Peak allocated memory was 4.30 GB.
- **Time and cost:** 303 s and 354 s of container wall time, about $0.30 together.
- **Notes and decision:** The training curve is stable across seeds. Dev Pass@1 of the two new seeds has not been measured yet.

### 2026-12-08 12:52 CET · `righe-dev` (ablation dev evaluation, **superseded: wrong stopping rule**)

- **Who:** Luca approved, and Claude ran the command.
- **Goal:** Dev Pass@1 of the row-sampling model (`step-98.pt`).
- **Revision:** `d218c14`. Generator SHA-256 `46fa73bf…`.
- **Command:** `modal run scripts/modal_app.py::dev_eval --checkpoint runs/righe --name righe`
- **Problem:** a bug introduced by Claude in `f2fda5b`. `--few-shot-format` defaults to `plain`, and the generator applied the plain-text stopping rule (stop after `END PROGRAM`) even without few-shot examples, instead of stopping at `assistant_end`. The rows record `stop: end_program` while their settings say `assistant_end`. **Do not use this run.**
- **Which earlier runs were affected:** only zero-shot runs made with the `f2fda5b` generator or its uncommitted version: this one and the 20-prompt check `famiglie-es2-dev20`. The full `famiglie-dev` and `base-dev` evaluations used the earlier generator and are valid.
- **Time and cost:** 1,430 s of generation, about $0.55.

### 2026-12-08 13:19 CET · `righe-fix-dev` (ablation dev evaluation, valid)

- **Who:** Claude, rerunning the approved evaluation after fixing the bug.
- **Goal:** Same as above, with the correct stopping rule.
- **Revision:** `d218c14` plus the uncommitted fix in `genera_cobol.py` (generator SHA-256 `c656e1298eb1a2727b8f826a005c912ba141616ae80e01b0a093b93876811667`) and a new test for it in `tests/test_progetto.py`. All 6 CPU tests passed.
- **Command:** `modal run scripts/modal_app.py::dev_eval --checkpoint runs/righe --name righe-fix`
- **Config:** `step-98.pt` (`93727280…`), greedy decoding, 1,024-token limit, all 260 dev tasks.
- **Outputs:** volume `runs/righe-fix-dev/`. Generations SHA-256 `b39598b4…`.
- **Results:**

  | Model | Pass@1 | Compiled | All 4 instruction checks | Stopped with `assistant_end` | Families with a pass | Mean family pass rate |
  |---|---:|---:|---:|---:|---:|---:|
  | `famiglie` (seed 1337) | **32 / 260** | 220 | 250 | 255 | 7 / 105 | 5.2% |
  | `righe` (seed 1337) | **10 / 260** | 151 | 189 | 211 | 4 / 105 | 3.1% |

  - `righe` outcomes: 10 pass, 141 fail at least one case, 69 compile errors, 40 answers that cannot be inserted into the template.
  - `righe` passes 7 `DEC-ADD` tasks and 3 others (`AVERAGE-TWO`, `CMPFEM3FOMAF0RSUM2012`, `DOLLARS-TO-CENTS`). `famiglie` passes 26 `DEC-ADD` tasks and 6 others. Compared with `famiglie`, `righe` gains 3 tasks and loses 25.
  - The scores are the same as in the superseded run, and all 260 completions are byte-identical to it. The bug changed only the recorded stop reason.
- **Time and cost:** 1,443 s of generation, about $0.55.
- **Notes and decision:** Family sampling is clearly better on format and compilation (220 against 151 compiled). The Pass@1 gap is mostly the `DEC-ADD` family (19 of the 22-task difference), so do not present it as a broad gain in correctness. This is one seed per arm.

### 2026-12-08 13:47 CET · `famiglie-s1338-dev` and `famiglie-s1339-dev` (dev evaluation of the extra seeds)

- **Who:** Luca approved, and Claude ran the commands.
- **Goal:** Dev Pass@1 across three seeds of the main arm.
- **Where:** Modal A10G for generation, Modal CPU for scoring.
- **Revision:** `26d8105`. Generator SHA-256 `c656e129…`, the same as `righe-fix-dev`.
- **Commands:** `modal run scripts/modal_app.py::dev_eval --checkpoint runs/famiglie-s1338 --name famiglie-s1338`, and the same with `1339`.
- **Config:** each seed's selected checkpoint, greedy decoding, 1,024-token limit, all 260 dev tasks.
- **Outputs:** volume `runs/famiglie-s1338-dev/` and `runs/famiglie-s1339-dev/`. Generations SHA-256 `51002c57…` and `0823bd3e…`.
- **Results:**

  | Model | Pass@1 | Compiled | All 4 checks | Passes in `DEC-ADD` | Other passes | Families with a pass | Mean family pass rate |
  |---|---:|---:|---:|---:|---:|---:|---:|
  | `famiglie`, seed 1337 | 32 / 260 | 220 | 250 | 26 | 6 | 7 / 105 | 5.2% |
  | `famiglie`, seed 1338 | 32 / 260 | 213 | 241 | 26 | 6 | 6 / 105 | 5.2% |
  | `famiglie`, seed 1339 | 28 / 260 | 212 | 233 | 25 | 3 | 4 / 105 | 3.8% |
  | `righe`, seed 1337 | 10 / 260 | 151 | 189 | 7 | 3 | 4 / 105 | 3.1% |

  - Family sampling over three seeds: **Pass@1 mean 30.7 / 260 (11.8%)**, sample standard deviation 2.3 tasks. Compiled 212 to 220.
  - 26 tasks pass with all three seeds (25 `DEC-ADD` tasks and `PRESSURE`), and 39 pass with at least one. Outside `DEC-ADD`, which tasks pass changes a lot from seed to seed.
- **Time and cost:** 907 s and 918 s of generation, about $0.70 together.
- **Notes and decision:** The task-level result is stable across seeds. All three family-sampling seeds are well above the single row-sampling run on Pass@1 and compilation. The family-level rate (3.8% to 5.2%, against 3.1% for `righe`) shows a much smaller advantage in correctness, and the ablation has only one seed. The seed 1337 result was produced with the generator from before early stopping.

### 2026-12-08 14:07 CET · `finale` (frozen final test, 50 tasks)

- **Who:** Luca approved, and Claude ran the commands.
- **Goal:** The planned paired comparison on unseen tasks: base model, family sampling (seed 1337), and row sampling (seed 1337). Run once, after checkpoint selection.
- **Where:** Modal A10G for generation, Modal CPU for scoring.
- **Revision:** `f13d106` (not yet pushed at the time). Generator SHA-256 `c656e129…` and scorer SHA-256 `cab5ef41…` for all three models. Frozen test checksums verified beforehand.
- **Commands:** for each model, `modal run scripts/modal_app.py::generate --checkpoint <checkpoint> --out runs/finale/<name>.jsonl --split finale`, then `::score --generations runs/finale/<name>.jsonl --out runs/finale/<name>.json --split finale`, then `python scripts/confronta_esiti.py --dir runs/finale --sft famiglie` (and `righe`).
- **Config:** greedy decoding, stop at `assistant_end`, 1,024-token limit, zero-shot. Checkpoints: base `957249a4…`, `famiglie` `step-144.pt` `9286cd77…`, `righe` `step-98.pt` `93727280…`.
- **Incident:** the first `righe` launch failed before starting, with Modal's `App create rate limit exceeded`. It produced no output and was launched once more.
- **Outputs:** volume `runs/finale/`. Generations SHA-256: base `1c743bfc…`, `famiglie` `6e841ce9…`, `righe` `30fb6558…`.
- **Results:**

  | Model | Pass@1 | Compiled | Prompts with all 4 checks | Instruction checks | Stopped with `assistant_end` | Hidden cases passed |
  |---|---:|---:|---:|---:|---:|---:|
  | Base 50B | **0 / 50** | 0 | 0 / 50 | 0 / 200 | 0 | 0 / 529 |
  | `famiglie` | **0 / 50** | 32 | 46 / 50 | 195 / 200 | 49 | 70 / 529 |
  | `righe` | **0 / 50** | 27 | 42 / 50 | 185 / 200 | 46 | 79 / 529 |

  - Paired comparison, both arms against base: difference 0 percentage points, no tasks gained, no tasks lost.
  - `famiglie`: 32 programs compile and fail at least one case, 18 do not compile. `righe`: 27 compile and fail, 22 do not compile, 1 cannot be inserted into the template.
  - Hidden cases passed is a secondary count, not a planned metric. Cases run only for programs that compile, and a trivial program can match some of them, so it does not show partial correctness and does not rank the two arms.
- **Time and cost:** 734 s, 188 s, and 264 s of generation, about $0.50 with CPU and memory.
- **Notes and decision:** **The hypothesis that SFT improves Pass@1 is not supported on the final test.** SFT clearly changes instruction following and compilation (from 0 to most prompts), but no model solves any of the 50 unseen tasks. This fits the development results, where most passes came from one family of near-identical tasks. The final test has now been seen: do not change models or the generator to improve these numbers. The course retention benchmarks are still to be run.

### 2026-12-08 14:34 CET · Course retention benchmarks (base, `famiglie`, `righe`)

- **Who:** Luca approved, and Claude ran the commands.
- **Goal:** Measure whether SFT hurts the original course metrics: validation cross-entropy on the first 262,144 frozen targets, and zero-shot HellaSwag, PIQA, ARC-Easy, and ARC-Challenge.
- **Where:** Modal A10G, one container per model, with `lm_eval` at the commit pinned in `miniple-challenge/requirements-eval.txt`.
- **Revision:** `7a2f4a2` plus the uncommitted `benchmarks` function and `retention` entrypoint in `scripts/modal_app.py`.
- **Commands:** `modal run scripts/modal_app.py::retention --names famiglie --limit 5` (smoke test, written to `runs/smoke/`), then `modal run scripts/modal_app.py::retention`. Each container runs `scripts/valuta_loss.py` and `miniple-challenge/scripts/evaluate.py --batch-size 8`.
- **Config:** full benchmark sets (10,042, 1,838, 2,376, and 1,172 items), no truncated requests. Checkpoints: base `957249a4…`, `famiglie` `step-144.pt` `9286cd77…`, `righe` `step-98.pt` `93727280…`.
- **Outputs:** volume `runs/finale/<name>-ce.json` and `<name>-benchmark.json`.
- **Results** (accuracies in percent):

  | Model | Validation CE (perplexity) | HellaSwag `acc_norm` | PIQA `acc` | ARC-Easy `acc` | ARC-Challenge `acc_norm` |
  |---|---:|---:|---:|---:|---:|
  | Course's published 50B | 2.7997 | 39.23 | 67.95 | 58.38 | 27.65 |
  | Base 50B (our run) | 2.7995 (16.4) | 39.14 | 68.01 | 58.42 | 27.99 |
  | `famiglie` | 3.2912 (26.9) | 38.73 | 65.51 | 56.61 | 31.57 |
  | `righe` | 3.1944 (24.4) | 39.09 | 67.14 | 57.45 | 29.69 |

  - Our base run reproduces the published scores (all within one standard error), so the setup is sound.
  - **Validation cross-entropy rises clearly after SFT:** +0.49 for `famiglie` and +0.39 for `righe`.
  - Benchmark changes against our base run, in percentage points: `famiglie` −0.4, −2.5, −1.8, +3.6; `righe` −0.1, −0.9, −1.0, +1.7. Standard errors are about 0.5 (HellaSwag) and 1.0 to 1.4 (the others), so most differences are small relative to the noise. The largest are `famiglie` on PIQA (down) and ARC-Challenge (up).
- **Time and cost:** about 250 s per model, about $0.40 in total including the smoke test.
- **Notes and decision:** SFT costs a clear amount of general language-modeling quality (cross-entropy) but changes the multiple-choice benchmarks only a little. The model trained longer (`famiglie`, selected at 1.24M positions) lost more cross-entropy than `righe` (selected at 0.83M), so do not attribute that gap to the sampling method alone. All planned measurements of the experiment are now done.

### 2026-12-08 15:16 CET · `ce-curve` (course validation CE of every saved SFT checkpoint)

- **Who:** Luca approved, and Claude ran the commands.
- **Goal:** Measure course validation cross-entropy against SFT input positions for the report plot, on every checkpoint the four training runs saved.
- **Where:** Modal A10G, one container per run (four in parallel), same image as above.
- **Revision:** `1ad26f2` plus the uncommitted `course_ce` function and `ce_curve` entrypoint in `scripts/modal_app.py`.
- **Command:** `modal run scripts/modal_app.py::ce_curve`, then `modal volume get miniple-cobol runs/ce-curve runs/` and `python scripts/grafici.py`. Each container runs `scripts/valuta_loss.py --device cuda` on each checkpoint listed in the run's `metrics.jsonl`.
- **Config:** the first 262,144 frozen course validation targets, full vocabulary, BF16, as in the retention entry. Runs `famiglie`, `righe`, `famiglie-s1338`, `famiglie-s1339`, four checkpoints each.
- **Outputs:** volume `runs/ce-curve/<run>-step-N.json` (16 files, each with the checkpoint SHA-256, which matches the trainer's record), and `docs/grafici/5-course-ce-curve.png`, `.svg`, `.csv`.
- **Results** (base 50B: 2.7995; **bold** marks the selected checkpoint):

  | Run | Update | Input positions | Validation CE |
  |---|---:|---:|---:|
  | `famiglie` (1337) | 48 | 412,572 | 3.1333 |
  | `famiglie` (1337) | 97 | 833,579 | 3.2077 |
  | `famiglie` (1337) | **144** | **1,243,847** | **3.2912** |
  | `famiglie` (1337) | 192 | 1,648,930 | 3.3844 |
  | `famiglie-s1338` | 49 | 413,306 | 3.1431 |
  | `famiglie-s1338` | 98 | 827,226 | 3.2167 |
  | `famiglie-s1338` | **148** | **1,244,396** | **3.3178** |
  | `famiglie-s1338` | 195 | 1,648,565 | 3.3853 |
  | `famiglie-s1339` | 49 | 415,984 | 3.1508 |
  | `famiglie-s1339` | 97 | 833,330 | 3.2456 |
  | `famiglie-s1339` | **145** | **1,246,641** | **3.3164** |
  | `famiglie-s1339` | 193 | 1,649,646 | 3.4025 |
  | `righe` (1337) | 48 | 414,357 | 3.1514 |
  | `righe` (1337) | **98** | **831,379** | **3.1944** |
  | `righe` (1337) | 147 | 1,246,755 | 3.3394 |
  | `righe` (1337) | 195 | 1,649,593 | 3.3868 |

  - The selected `famiglie` and `righe` checkpoints reproduce the retention values exactly (3.2912 and 3.1944).
  - Course CE rises monotonically during SFT in every arm: from 2.80 to 3.13 to 3.15 after about 0.41M positions, then slowly to 3.38 to 3.40 at the end. It never improves.
- **Time and cost:** container wall time 61 s (`famiglie`), 62 s (`righe`), 62 s (`famiglie-s1339`), 64 s (`famiglie-s1338`); about $0.08 in total.
- **Notes and decision:** At equal input positions the four runs are close (spread about 0.02 at 0.41M and about 0.05 at 0.83M and 1.25M), and `righe` is not consistently below `famiglie` (3.19 against 3.21 at 0.83M, 3.34 against 3.29 at 1.25M). So the retention gap between the selected `famiglie` (3.29) and `righe` (3.19) checkpoints comes mostly from how long each was trained, not from the sampling method. One `modal volume get` of a checkpoint came back corrupted during this session; verify SHA-256 after every transfer (see [checkpoints](CHECKPOINTS.md)).

### 2026-12-22 20:56 CET · Stepwise metrics on the saved V2 answers

- **Who:** Claude, asked by Luca.
- **Goal:** Check the updated scorer before the metrics are frozen for V3.3. It reports six steps, a logic score and grouped views, and saves program outputs.
- **Where:** Modal CPU containers (2 cores, 2 GB), GnuCOBOL 3.2.0. No GPU and no new model output.
- **Revision:** branch `eval/v33-metrics`, commit `dc7eeee`, based on `main` at `40fb4f4`. Scorer SHA-256 `7eddefbf…fe6f`, labels SHA-256 `fdccad7c…7022`.
- **Command:** `modal run scripts/modal_app.py::check_env`, then `modal run scripts/modal_app.py::rescore --names finale/base,finale/famiglie,finale/righe,base-dev/dev,famiglie-dev/dev,righe-dev/dev,famiglie-s1338-dev/dev,famiglie-s1339-dev/dev --out replications/rescore-v2`.
- **Config:** the committed answers in `runs/`, development v2.1 (920 cases) and Final V2 (529 cases). Final V2 had already been used, so its rows are an exploratory second scoring of the same answers.
- **Outputs:** `replications/rescore-v2/` on Luca's PC (ignored by git). The command above recreates it.
- **Results** (tasks reaching each step):

  | Answers | Format | Compiles | Runs | Reacts to input | Shows logic | Pass@1 | Mean logic score |
  |---|---:|---:|---:|---:|---:|---:|---:|
  | Final V2, base | 0/50 | 0 | 0 | 0 | 0 | 0 | 0 |
  | Final V2, `famiglie` | 46/50 | 32 | 23 | 12 | 0 | 0 | 0 |
  | Final V2, `righe` | 40/50 | 27 | 18 | 7 | 0 | 0 | 0 |
  | Dev, base | 0/260 | 0 | 0 | 0 | 0 | 0 | 0 |
  | Dev, `famiglie` (1337) | 244/260 | 220 | 192 | 155 | 32 | 32 | 0.123 |
  | Dev, `famiglie-s1338` | 235/260 | 213 | 186 | 148 | 31 | 32 | 0.119 |
  | Dev, `famiglie-s1339` | 233/260 | 212 | 197 | 143 | 28 | 28 | 0.108 |
  | Dev, `righe` (1337) | 183/260 | 151 | 131 | 111 | 9 | 10 | 0.035 |

  - Compilation and Pass@1 match the published scores on every task. Case outcomes match except on `LAST-DIGIT-VAL-1` (`famiglie-s1339`), an endless loop recorded once as a timeout and now as an error. Both count as not running.
  - Format is lower than published for five files: `righe` on Final V2 (2 tasks), and on development `famiglie` (6), `righe` (9), `famiglie-s1338` (7) and `famiglie-s1339` (1). The published scores used the older scorer, which missed syntax errors past the 500-character cutoff. See the [CPU replay](#cpu-replay-of-the-archived-final-test).
  - Averaged by family, development Pass@1 is 5.2% for `famiglie`, against 12.3% by task. One family, `F-DEC-ADD-001`, gives 26 of its 32 passes.
  - By type of logic, 29 of the 32 passes of `famiglie` are straight-line tasks and 3 are single loops. It passes none of the 51 conditional tasks, although all of them run and react to the input.
  - A trivial program solves 17 development tasks completely. On Final V2 it passes more than 40% of the cases in 24 of 50 tasks.
- **Time and cost:** 619 s of container time for the scoring, plus two image builds. Estimated at under $0.10.
- **Notes and decision:** The first `check_env` failed because a fresh image installed tokenizers 1.0.0, which has no `token_to_id`. The launcher now pins 0.23.3, the version of the published runs, and all 18 tests pass. The first `rescore` stopped on an output path shared by reused containers, fixed in `dc7eeee`. Next: write and freeze the new final test.

### 2026-12-22 21:32 CET · Checks on the draft of final test V3

- **Who:** Claude, asked by Luca to write the new final test.
- **Goal:** Check the 100 draft tasks before the team reviews them. No model was run.
- **Where:** Modal CPU containers (90 with 1 core and 2 GB each), GnuCOBOL 3.2.0. No GPU.
- **Revision:** branch `eval/v33-metrics`, working tree on top of `8edefa8`, committed right after the run.
- **Command:** `modal run scripts/modal_app.py::check_final_test --out replications/test-v3/evidence.json`
- **Outputs:** `dati/test-finale/v3-bozza/`. The raw evidence is in `replications/test-v3/` on Luca's PC (ignored by git).
- **Results:** all 100 solutions compile and pass 1,200 hidden cases and 6,000 extra cases. Of 2,070 wrong versions, the hidden cases reject 1,897, 26 do not compile and 147 give the same results. No task passes the similarity limits. [Details](FINAL_TEST_V3.md)
- **Time and cost:** about one minute per run. Estimated at under $0.50 for all four runs.
- **Notes and decision:** The first run stopped because a container cannot start several sandboxes at once, so each container now runs one at a time. The second run showed 22 wrong versions that only the extra cases rejected, and a few more that no case rejected. New hidden cases now catch them. `SPIRAL-SUM` was too close to a training task and was replaced by `BOUNCE-SUM`. The checks also exposed a small scorer error, now fixed: a fixed blank text answer was not counted as a trivial program. Next: the team reviews the draft.

### 2026-12-22 21:58 CET · Baseline-adjusted pass rate on the saved V2 answers

- **Who:** Claude, asked by Luca after Alex's review of the evaluation plan.
- **Goal:** Check the scorer after its rules changed, before the metrics are frozen. No model was run.
- **Where:** Modal CPU containers, GnuCOBOL 3.2.0. No GPU.
- **Revision:** branch `eval/v33-metrics`, commit `536e6bf`. Scorer SHA-256 `8d91c5d4…4975`.
- **Commands:** `modal run scripts/modal_app.py::check_env`, `modal run scripts/modal_app.py::check_final_test --out replications/test-v3/evidence-adjusted.json`, and `modal run scripts/modal_app.py::rescore --names finale/base,finale/famiglie,finale/righe,base-dev/dev,famiglie-dev/dev,righe-fix-dev/dev,righe-dev/dev,famiglie-s1338-dev/dev,famiglie-s1339-dev/dev --out replications/rescore-v2-adjusted`.
- **What changed:** "shows logic" is now "beats the trivial baseline", and "logic score" is now "baseline-adjusted pass rate". Tasks that a trivial program solves completely have no adjusted rate and leave its mean, instead of counting as 0. "Reacts to input" compares valid outputs under the scoring rules, so a malformed number no longer counts as a different output.
- **Outputs:** `replications/rescore-v2-adjusted/` on Luca's PC (ignored by git).
- **Results:**

  | Answers | Reacts to input | Beats the trivial baseline | Pass@1 | Mean adjusted rate | Tasks left out of the mean |
  |---|---:|---:|---:|---:|---:|
  | Final V2, base | 0/50 | 0 | 0 | 0 | 0 |
  | Final V2, `famiglie` | 10/50 | 0 | 0 | 0 | 0 |
  | Final V2, `righe` | 4/50 | 0 | 0 | 0 | 0 |
  | Dev, base | 0/260 | 0 | 0 | 0 | 17 |
  | Dev, `famiglie` (1337) | 155/260 | 32 | 32 | 0.132 | 17 |
  | Dev, `famiglie-s1338` | 148/260 | 31 | 32 | 0.128 | 17 |
  | Dev, `famiglie-s1339` | 143/260 | 28 | 28 | 0.115 | 17 |
  | Dev, `righe-fix` (1337) | 111/260 | 9 | 10 | 0.037 | 17 |

  - Format, compilation, running and Pass@1 are the same as in the previous entry. "Reacts to input" drops by 2 for `famiglie` and 3 for `righe` on Final V2, because those programs printed malformed numbers.
  - `righe-dev` gives the same results as `righe-fix-dev`.
  - As a trial of `confronta_modelli.py`, V2 `famiglie` against `righe-fix` on development gives 25 wins, 3 losses and 232 ties: +8.5 points, 95% interval 4.4 to 12.4. Many of these tasks share a family, so the interval is too narrow. This is exploratory.
  - The draft of final test V3 passes all its checks again, and exporting it again gives identical files.
- **Time and cost:** 723 s of container time for the scoring and about a minute for the test checks. Estimated at under $0.25.
- **Notes and decision:** all 29 tests pass. Next: the team reviews the draft of final test V3.

### 2026-12-22 22:32 CET · Checks on final test V3 after the review

- **Who:** Claude, asked by Luca.
- **Goal:** Check the 100 tasks again after a separate Claude review. No model was run.
- **Where:** Modal CPU containers (90 with 1 core and 2 GB each), GnuCOBOL 3.2.0. No GPU.
- **Revision:** branch `eval/v33-metrics`, working tree on top of `5d5d0ae`, committed right after the run.
- **Command:** `modal run scripts/modal_app.py::check_final_test --out replications/test-v3/evidence-reviewed.json`
- **What changed:** the text of four tasks, 23 hidden cases in nine tasks, and the level of six tasks. [Details](FINAL_TEST_V3.md#who-wrote-and-reviewed-it)
- **Results:** all 100 solutions pass 1,200 hidden cases and 6,000 extra cases. The hidden cases reject 1,897 of 2,070 wrong versions and 26 do not compile. The other 147 are the same as before the review. A trivial program passes at most 4 of 12 cases, and no task passes the similarity limits.
- **Time and cost:** about one minute. Estimated at under $0.15.
- **Notes and decision:** the test is ready to freeze when Luca approves.

## Cost so far

| Date | Runs | Estimated cost |
|---|---|---:|
| 2026-12-07 | Environment check, weight download, pilot, dev check | about $0.20 |
| 2026-12-07 | Main SFT run `famiglie`, 20-prompt dev check, environment rechecks | about $0.30 |
| 2026-12-07 | Full dev evaluation of `step-144.pt` and the base model | about $2.95 |
| 2026-12-07 | Generator checks (early stopping, few-shot, probe) and the `righe` ablation | about $0.80 |
| 2026-12-08 | Two extra seeds, ablation dev evaluation and its rerun | about $1.40 |
| 2026-12-08 | Dev evaluation of seeds 1338 and 1339 | about $0.70 |
| 2026-12-08 | Final test, three models | about $0.50 |
| 2026-12-08 | Course retention benchmarks | about $0.40 |
| 2026-12-08 | Course CE curve (16 checkpoints) | about $0.08 |
| 2026-12-22 | Scorer check on the saved V2 answers (CPU) | under $0.10 |
| 2026-12-22 | Checks on the draft of final test V3 (CPU, four runs) | under $0.50 |
| 2026-12-22 | Checks after the scoring change (CPU) | under $0.25 |
| 2026-12-22 | Checks on final test V3 after the review (CPU) | under $0.15 |
| **Total** | | **about $8.30 of the $30 credit** |

## CPU replay of the archived final test

Replayed the three committed JSONL files from the original final run on Linux with GnuCOBOL 3.2.0 and Bubblewrap. This was a post-publication scoring check on the same saved responses. It used no GPU and generated no new model output.

```bash
(
  set -e
  replay=$(mktemp -d)
  # The paired comparison reads both the unchanged generations and replayed scores.
  for arm in base famiglie righe; do
    cp "runs/finale/$arm.jsonl" "$replay/"
    python3 scripts/valuta_cobol.py --split finale \
      --generazioni "$replay/$arm.jsonl" --out "$replay/$arm.json"
  done
  python3 scripts/confronta_esiti.py --dir "$replay" --sft famiglie
  python3 scripts/confronta_esiti.py --dir "$replay" --sft righe
)
```

| Model | Pass@1 | Compiled | Prompts with all checks | Instruction checks |
| --- | ---: | ---: | ---: | ---: |
| Base | 0/50 | 0/50 | 0/50 | 0/200 |
| Family sampling | 0/50 | 32/50 | 46/50 | 195/200 |
| Row sampling | 0/50 | 27/50 | 40/50 | 183/200 |

The original scorer looked for syntax errors in the 500-character diagnostic used for display. With that scorer, the local row-sampling replay counted 186/200 versus 185/200 in the original Modal output. A leading local compiler warning pushed the syntax error for `FNL-LEVEL-DEBOUNCE` past the cutoff. The maintained scorer checks the bounded compiler diagnostic before imposing the display limit. The replay restores the original result for that exercise and detects syntax errors beyond the old cutoff in `FNL-SUPPORT-SPANS` and `FNL-WEIGHTED-WINDOW`. Only the suffix-format checks for these last two tasks differ from the original Modal scores. The original reports and figures retain the original Modal measurements.
