# Working on MiniPLE COBOL

This is a team project for **Track E** of Fundamentals of Data Science. It tests whether supervised fine-tuning from the MiniPLE 50B checkpoint improves Pass@1 on GnuCOBOL subprogram completion and how it affects the original course benchmarks. The comparison covers the base model, SFT with uniform family sampling, and an ablation with uniform row sampling.

## Start here

1. Read the [README](README.md) for the current state and active paths and the [proposal](PROPOSAL.md) for the hypothesis, budget, selection criteria, and run ledger.
2. Read the [experiment guide](docs/EXPERIMENT.md) for commands and completed checks. See the [team workflow](CONTRIBUTING.md) to pick up a workstream and run `git status --short --branch` to check the current branch.
3. Initialize the submodule and verify the clone from the repository root.

   ```bash
   git submodule update --init --recursive
   python3 scripts/verifica_progetto.py
   ```

For changes to the data, read the [provenance and audit](docs/DATA.md). Follow the [course protocol](miniple-challenge/docs/PROTOCOL.md) and [Track E brief](miniple-challenge/docs/TRACKS.md#e-instruction-tune-the-50b-base-model).

## Handoff state

- The trainer, generator, and scorer are in `scripts/`. CPU checks covered assistant-only loss, one update from the actual base checkpoint, and checkpoint reloading.
- The three V3.3 models (seeds 1337, 1338 and 1339) were trained on 2026-12-22 with one pass over training V3.3. On development they solve fewer tasks than V2. The [diagnosis](docs/REPORT_V33.md#why-v33-does-worse) and two controlled tests explain why and what the next training data needs. A third test showed that the order of the exercises caused most of the drop: use `--one-pass --arm righe` (random order) with V3.3, not `--arm famiglie`. Three epochs did not help on new tasks ([test D](docs/REPORT_V33.md#test-d-three-epochs)). The published runs used training V2. Follow the [V3.3 replication guide](docs/REPLICATE_V33.md) and log every run in the [V3.3 run log](docs/RUN_LOG_V33.md). The [V3.3 report](docs/REPORT_V33.md) explains the experiment.
- Development v2.1 is in `dati/preparazione/sviluppo-v2.1/`, with 260 tasks and 920 functional cases verified against the reference solutions. Development v2.2 in `dati/preparazione/sviluppo-v2.2/` adds 1,963 cases for the same tasks.
- Final test V3 is frozen in `dati/test-finale/v3/`, with 100 prompts and 1,200 hidden cases. Its manifest also pins the generator, the scorer and the comparison script. **It was used on 2026-12-23:** five models solved 0 of 100 tasks. On 2026-12-27 two of them ran on it again with 10 sampled answers per task, as an exploratory follow-up, and still solved none. Do not use its results to change models, and disclose any new run on it. [Guide](docs/FINAL_TEST_V3.md)
- The old final test is in `dati/test-finale/v2/`, with 50 prompts and 529 hidden cases. The reference solutions have been evaluated.
- The V2 pilot, SFT arms, extra seeds, and evaluations completed on the approved Modal A10G (24 GB) by 2026-12-08. See the [run log](docs/RUN_LOG.md) and the [proposal ledger](PROPOSAL.md#run-ledger).
- **Final test V2 has been used once.** Do not change models, the generator, or the scorer to improve its numbers. Any new final-test run must be disclosed as added after the first one.
- The report, plots, filled result metadata, and primary raw results are committed. The main [report](docs/REPORT.md) and the [demo](docs/DEMO.md) include the V3.3 follow-up. The demo replays archived development responses. The [checkpoint guide](docs/CHECKPOINTS.md) includes the team’s Drive folder and verified hashes. The V3.3 checkpoints are on the Modal volume, and Luca uploaded them to the Drive folder on 2026-12-23. Rehearse the demo before the oral.

## Experiment constraints

- Write new documentation, code comments, and user-facing messages in English. Keep the existing CLI and dataset formats compatible.
- Start from the official MiniPLE 50B weights and verify their checksum. Use the same tokenizer, chat template, and stopping rule. Initialize a fresh optimizer for each SFT run and record input positions and assistant targets separately.
- Use development for diagnosis and checkpoint selection. Run the final test after selection. Supply prompts to the generator and reserve hidden cases and reference solutions for scoring.
- Preserve frozen exports and checksums. If the experiment needs a data revision, create a new export and record the reason and checks.
- Keep team code outside the `miniple-challenge/` submodule. Follow the [course agent instructions](miniple-challenge/AGENTS.md) when working in the starter. Share changes to the starter as patches in the team repository.
- Record the command, revision, seed, hashes, token counts, GPU time, and result for each run in a timestamped entry of the [V3.3 run log](docs/RUN_LOG_V33.md). The published logs are in `runs/`. Write new local outputs under `replications/` and share results and checkpoint references in the team's agreed location.
