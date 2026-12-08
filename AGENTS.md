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
- Training v2 is in `dati/preparazione/v2/train.jsonl`. Development v2.1 is in `dati/preparazione/sviluppo-v2.1/`, with 260 tasks and 920 functional cases verified against the reference solutions.
- The frozen final test is in `dati/test-finale/v2/`, with 50 prompts and 529 hidden cases. The reference solutions have been evaluated.
- All planned runs are done (as of 2026-12-08), on the approved Modal A10G (24 GB): pilot, the two SFT arms, two extra seeds of the main arm, development evaluations, the final test, and the course benchmarks. See the [run log](docs/RUN_LOG.md) and the [proposal ledger](PROPOSAL.md#run-ledger).
- **The final test has been used once.** Do not change models, the generator, or the scorer to improve its numbers. Any new final-test run must be disclosed as added after the first one.
- The report, plots, filled result metadata, and primary raw results are committed. The [demo](docs/DEMO.md) replays an archived development response. The [checkpoint guide](docs/CHECKPOINTS.md) includes the team’s Drive folder and verified hashes. Rehearse the demo before the oral.

## Experiment constraints

- Write new documentation, code comments, and user-facing messages in English. Keep the existing CLI and dataset formats compatible.
- Start from the official MiniPLE 50B weights and verify their checksum. Use the same tokenizer, chat template, and stopping rule. Initialize a fresh optimizer for each SFT run and record input positions and assistant targets separately.
- Use development for diagnosis and checkpoint selection. Run the final test after selection. Supply prompts to the generator and reserve hidden cases and reference solutions for scoring.
- Preserve frozen exports and checksums. If the experiment needs a data revision, create a new export and record the reason and checks.
- Keep team code outside the `miniple-challenge/` submodule. Follow the [course agent instructions](miniple-challenge/AGENTS.md) when working in the starter. Share changes to the starter as patches in the team repository.
- Record the command, revision, seed, hashes, token counts, GPU time, and result for each run in a timestamped entry of the [run log](docs/RUN_LOG.md). The published logs are in `runs/`. Write new local outputs under `replications/` and share results and checkpoint references in the team's agreed location.
