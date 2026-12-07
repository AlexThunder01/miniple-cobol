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

## Cost so far

| Date | Runs | Estimated cost |
|---|---|---:|
| 2026-12-07 | Environment check, weight download, pilot, dev check | about $0.20 |
| **Total** | | **about $0.20 of the $30 credit** |
