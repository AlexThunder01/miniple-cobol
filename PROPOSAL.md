# MiniPLE COBOL experiment proposal

**Track E · Fundamentals of Data Science · Draft dated December 1, 2026 · Run ledger updated December 23, 2026**

We test whether supervised fine-tuning of MiniPLE 50B increases the number of unseen GnuCOBOL subprograms the model completes correctly. The original plan called for a pilot on an RTX 3090. The completed runs used the approved Modal A10G. The run ledger below records the measurements.

## Team and hypothesis

- **Team.** The four registered members are listed in the Track E entry numbered 4 on 17 December. [Course presentation roster](https://docs.google.com/spreadsheets/d/1dOEmscPeH5CLTYdn_r71z-vE0Xj9QGYZ9vmF53f98KQ/edit?gid=134142656#gid=134142656)
- **Research question.** How many unseen GnuCOBOL tasks does MiniPLE solve on its first attempt after SFT?
- **Hypothesis.** SFT on verified instruction–completion pairs improves Pass@1 by helping the model follow the required COBOL format and produce executable solutions. Uniform family sampling may improve generalization beyond heavily represented families.
- **Primary metric.** Pass@1 is the share of the 50 final tasks that compile and pass all their hidden cases on the first generation. A positive paired difference between the main SFT run and the control supports the primary hypothesis. Report counts, the difference in percentage points, and the tasks gained and lost. One task accounts for 2 percentage points.

## Control and intervention

| Condition | Configuration |
|---|---|
| Control | Official MiniPLE 50B weights, evaluated at step zero. |
| Main SFT | Update all weights. Sample families uniformly, then sample a row uniformly within each selected family. |
| Ablation | Apply the same SFT procedure with uniform row sampling. |

Keep the starting checkpoint, splits, chat format, optimizer initialization, schedule, and input-token budget aligned across the two SFT runs. Compare assistant targets and family exposure as well, since sampling affects sequence lengths and repetition. Use the same prompts, tokenizer, stopping criteria, and decoding settings when evaluating the models.

The SFT model has **146,496,016 total, trainable, and deployed parameters**, with zero auxiliary parameters. The control has the same parameter inventory and receives zero weight updates. With full-vocabulary projection, all dense weights participate in prediction and the PLE lookup reads one row per position. This convention gives an estimated **108,748,432 active parameters per token**. Input embeddings and the output projection share weights. The pilot will measure peak VRAM against an initial target of 22 GiB on a 24 GiB GPU.

## Checkpoint and data

- **Starting checkpoint.** `baselines/50b/final_l3_mix.pt` in the course repository, SHA-256 `957249a427b31e4237063cdc70d789551da6971c3da106a27a8c623d043a7898`. Record the **50 billion inherited pretraining tokens** separately from new SFT exposures and GPU-hours. Load the weights and initialize a fresh AdamW optimizer and schedule.
- **Frozen tokenizer.** 32,768 entries and a maximum context of 2,048. SHA-256 `78025606dd6a505cd74f4b187866bf5540ee83239131aa2f1ddefdfd2e104272`. Serialize BOS, user start, instruction, user end, assistant start, COBOL completion, and assistant end. Shift by one token and compute loss on the completion and assistant end marker. The trainer processes one unpadded sequence at a time.
- **Data.** The COBOL exports come from the Qwen-COBOL specifications and generators. Training v2 contains **1,567 examples from 594 families**, with **824,876 input positions and 350,416 assistant targets** per full pass. Development v2.1 contains **260 examples from 105 families**, with **138,944 input positions**, **58,890 assistant targets**, and **920 functional cases**. The splits share zero families and the SFT mix consists of COBOL. Record actual exposures and repetitions for each arm. [Training hashes](dati/preparazione/v2/SHA256SUMS) · [Development hashes](dati/preparazione/sviluppo-v2.1/SHA256SUMS)
- **Final test.** Version 2 contains 50 tasks and 529 hidden cases. The scorer compares program output with expected values from independent oracles. [Scoring rubric](docs/DATA.md#scoring-rubric) · [Final test manifest](dati/test-finale/v2/manifest-v2.json)

## Budget and stopping rule

Confirm the proposed configuration in the pilot. Use seed 1337, BF16, and AdamW with a peak learning rate of `5e-5`, warmup over the first 5% of updates, and cosine decay to `5e-6`. Use a microbatch of one and accumulate gradients over up to 16 sequences. This gives more updates on the small SFT corpus. Sequence lengths make the input count per update variable. Sampling is seeded, and a final partial batch is allowed.

The proposed cap is **1,649,752 non-padding input positions per arm**, roughly two passes through the corpus by volume. The current seed and sampler give 1,648,930 input positions and 730,125 assistant targets for family sampling, and 1,649,593 positions and 705,035 targets for row sampling. The difference in input budget is 663 positions (0.0402%). The trainer records the entire exposure order. Allow an ablation input-budget difference of at most 0.1% and report the exact counts. Validate at step zero, upon completing the first update that reaches or exceeds 25%, 50%, or 75% of the budget, and at the end. Record actual consumption, any overshoot, and assistant-token cross-entropy.

Save a checkpoint at each SFT validation. Select the checkpoint with the lowest assistant-token cross-entropy on the 260 development examples after at least one update. Keep step zero as the control. Break ties in favor of fewer consumed tokens. Stop at the fixed token cap or when the allocated GPU budget runs out. Record memory errors and non-finite loss. Report the actual budget difference if the arms end up misaligned.

### GPU and pilot

Use one 24 GB RTX 3090 according to the course allocation. These are planning estimates. Update them using observed throughput, evaluation time, and checkpoint saving time.

| Activity | Estimated GPU time |
|---|---:|
| Pilot and short checks | 0.25 h |
| Main SFT run | 0.5–1.0 h |
| Ablation | 0.5–1.0 h |
| Final evaluation and benchmarks | 0.75–1.5 h |
| Estimated total | 2.0–3.75 h |

The CPU checks cover role boundaries, shifting, masking, padding, normalization across microbatches, and checkpoint save and reload. The GPU pilot is planned for 20 updates. Check that the loss and gradients are finite, and measure throughput, peak memory, and validation time. Verify that the scorer accepts a correct solution and catches an incorrect signature and an incorrect result. Record failed trials as well. [CPU checks and run commands](docs/EXPERIMENT.md)

## Final evaluation

After development selection, compare models on the same 50 prompts with greedy decoding, logical stop at `<|assistant_end|>`, and a cap of 1,024 new tokens within the context. Report Pass@1, prompt-level instruction adherence out of 50, and instruction-level adherence out of 200. The automated scoring checks completion-only output, the procedure signature, `GOBACK`, and the correct closing identifier. Report compilation and execution outcomes per task.

For general capabilities, measure cross-entropy on the first 262,144 frozen validation targets and run the complete zero-shot suite. Report HellaSwag `acc_norm`, PIQA `acc`, ARC-Easy `acc`, and ARC-Challenge `acc_norm`. Keep training and development loss, raw metrics, GPU-hours, actual commands, and checkpoint hashes.

**Limitations.** The experiment tests instruction following in GnuCOBOL. A single seed provides preliminary evidence. Interpret the paired Pass@1 difference with the counts of gains and losses. When comparing sampling strategies, account for actual assistant-token exposures. Record the assigned GPU, peak memory, actual budget, and trainer revision before the final runs.

**Revisions.** The pinned course source is `99aa2da1d91f8873be886a2662cdc4d8d21f2547`. Record trainer and scorer revisions and effective configuration for each run. [Track E](miniple-challenge/docs/TRACKS.md#e-instruction-tune-the-50b-base-model) · [Course protocol](miniple-challenge/docs/PROTOCOL.md) · [Proposal template](miniple-challenge/templates/PROPOSAL.md)

## Changes to the plan

Recorded after the runs, as the [course deliverables](miniple-challenge/docs/DELIVERABLES.md) ask.

- **GPU.** Modal offers no RTX 3090, so every GPU run used an approved Modal A10G (24 GB, Ampere). Containers reported either `NVIDIA A10` or `NVIDIA A10G`. Timing is not a claim of this track, but throughput and cost figures are A10G figures.
- **Budget.** The pilot measured about 7,000 input positions/s at 4.3 GB peak, so a full arm took about 5 minutes instead of the planned 0.5–1.0 h.
- **Extra seeds.** The main arm was repeated with seeds 1338 and 1339 and evaluated on development. The ablation has one seed, and the final comparison uses seed 1337 only, so both are preliminary.
- **Few-shot control.** A few-shot base baseline was added to the generator. It was tried only on 20 development prompts (0 passes for every variant), not on the full development split or the final test.
- **Generator.** Early stopping was added before the extra evaluations. A bug in that change applied the few-shot stopping rule to zero-shot prompts. It affected two development runs and changed no completion. It was fixed before the final test.

### Follow-up with training V3.3

This follow-up was not in the proposal of December 1. We planned it after seeing the V2 results. [Report](docs/REPORT_V33.md)

- **Question.** Does a larger and more varied training set (3,500 exercises, each read once) improve Pass@1 over V2 family sampling?
- **New final test.** 100 tasks with 1,200 hidden cases, frozen with the scoring rules on December 22, before V3.3 training. The V2 test had already been examined.
- **Three extra recipes.** V3.3 did worse than V2 on development. Tests A and B changed the mix of exercises, and test C trained on the same data in random order. Test D, added after all other results, repeated that data for three epochs.
- **Fifth model on the final test.** The plan had four models: base, V2 family, V2 row and V3.3. On December 23, after the development results and before any model ran on the test, we added V3.3 in random order and made it the main comparison with V2 family.
- **Outcome.** Every model solves 0 of 100 tasks. The follow-up does not support the idea that more varied data improves Pass@1.

## Run ledger

The [V2 run log](docs/RUN_LOG.md) and the [V3.3 run log](docs/RUN_LOG_V33.md) have a timestamped entry for every run, with commands, outputs, costs, and notes.

Retention after SFT, measured 2026-12-08 (accuracies in percent):

| Model | Validation CE (perplexity) | HellaSwag `acc_norm` | PIQA `acc` | ARC-Easy `acc` | ARC-Challenge `acc_norm` |
|---|---:|---:|---:|---:|---:|
| Course's published 50B | 2.7997 | 39.23 | 67.95 | 58.38 | 27.65 |
| Base 50B (our run) | 2.7995 (16.4) | 39.14 | 68.01 | 58.42 | 27.99 |
| `famiglie` | 3.2912 (26.9) | 38.73 | 65.51 | 56.61 | 31.57 |
| `righe` | 3.1944 (24.4) | 39.09 | 67.14 | 57.45 | 29.69 |
| `famiglie-v33-s1337`, measured 2026-12-22 | 3.4814 (32.5) | 39.01 | 66.65 | 56.99 | 29.78 |
| `prova-random-s1337`, measured 2026-12-23 | 3.5563 (35.0) | 39.10 | 66.49 | 57.41 | 30.55 |

GPU-hours are A10G container wall time from the run logs. Training covers the trainer function. Evaluation covers generation and the course benchmarks; CPU scoring is not included.

| Run | Condition | Seed | New input positions and assistant targets | Training GPU-hours | Evaluation GPU-hours | Status | Decision |
|---|---|---:|---|---:|---:|---|---|
| Control | 50B checkpoint | 1337 | 0 and 0 | 0 | 1.29 (dev 1.02, final 0.20, benchmarks 0.07) | Done 2026-12-08 | Dev Pass@1 0/260: zero-shot never produces the format. Few-shot checked on 20 dev prompts only (0 passes). Final test: 0/50. [Run log](docs/RUN_LOG.md) |
| Pilot | Trainer check, 20 updates on Modal A10G | 1337 | 175,819 and 79,546 | 0.03 | 0.09 (20 dev prompts) | Done 2026-12-07 | Peak 4.3 GB, about 6,900 positions/s, dev CE 1.905 to 0.488. [Run log](docs/RUN_LOG.md) |
| Main | Family sampling, 192 updates on Modal A10G | 1337 | 1,648,930 and 730,125 | 0.08 | 1.26 (dev 1.14, final 0.05, benchmarks 0.07) | Done 2026-12-08 | Selected `step-144.pt` (dev CE 0.2458, at 1,243,847 positions). Dev Pass@1 32/260 (12.3%), 26 of them in one family; 220/260 compile. Final test: 0/50, 32 compile. [Run log](docs/RUN_LOG.md) |
| Ablation | Row sampling, 195 updates on Modal A10G | 1337 | 1,649,593 and 705,035 | 0.11 | 0.94 (dev 0.80 incl. the superseded run, final 0.07, benchmarks 0.07) | Done 2026-12-08 | Selected `step-98.pt` (dev CE 0.2720). Dev Pass@1 10/260, 151 compile. Final test: 0/50, 27 compile. [Run log](docs/RUN_LOG.md) |
| Repeat | Family sampling | 1338 | 1,648,565 and 709,841 | 0.08 | 0.25 (dev) | Done 2026-12-08 | Selected `step-148.pt` (dev CE 0.2506). Dev Pass@1 32/260, 213 compile. Not run on the final test. [Run log](docs/RUN_LOG.md) |
| Repeat | Family sampling | 1339 | 1,649,646 and 723,017 | 0.10 | 0.26 (dev) | Done 2026-12-08 | Selected `step-145.pt` (dev CE 0.2680). Dev Pass@1 28/260, 212 compile. Not run on the final test. [Run log](docs/RUN_LOG.md) |
| Generator checks | Early stopping and few-shot, 20 dev prompts each | – | 0 and 0 | 0 | not recorded (about $0.60) | Done 2026-12-07 | Early stopping gives the same completions as the old generator on 20 prompts. [Run log](docs/RUN_LOG.md) |
| CE curve | Course CE on all saved checkpoints | – | 0 and 0 | 0 | about 0.07 | Done 2026-12-08 | Course CE rises from 2.80 to 3.13–3.15 after 0.4M positions and to 3.38–3.40 at the end; never improves. [Run log](docs/RUN_LOG.md) |

Total estimated spend for V2: about $7.35 (see the cost table in the run log).

### Follow-up runs

Each row covers seeds 1337, 1338 and 1339. Positions and targets are per seed. Development results are on the v2.2 cases, where V2 family solves 31, 30 and 28 tasks and compiles 220, 213 and 212.

| Run | Condition | New input positions and assistant targets | Training GPU-hours | Evaluation GPU-hours | Status | Result |
|---|---|---|---:|---:|---|---|
| V3.3 | 3,500 exercises once, one per family in each round | 2,444,186 and 1,143,416 | 0.27 | 1.94 (dev 1.87 incl. 0.69 lost to interruptions, benchmarks 0.07) | Done 2026-12-23 | Dev Pass@1 2, 23 and 3 of 260; 147, 141 and 147 compile |
| Test A | Short exercises repeated to 30% of the examples | about 2.11 million and 0.91 million | 0.27 | 0.81 (dev) | Done 2026-12-23 | Dev Pass@1 13, 6 and 29; 203, 193 and 156 compile |
| Test B | Only the 1,049 older exercises, repeated | about 1.92 million and 0.86 million | 0.27 | 0.80 (dev) | Done 2026-12-23 | Dev Pass@1 17, 16 and 31; 176, 221 and 203 compile |
| Test C | V3.3 data in random order | 2,444,186 and 1,143,416 | 0.26 | 0.84 (dev 0.77, benchmarks 0.07) | Done 2026-12-23 | Dev Pass@1 17, 31 and 30; 215, 199 and 200 compile |
| Final test V3 | Base, V2 family, V2 row, V3.3 and test C, seed 1337 | 0 and 0 | 0 | 1.12 (incl. 0.11 lost to interruptions) | Done 2026-12-23 | 0/100 for every model; 0, 73, 25, 32 and 29 compile |
| Pass@k on development | V2 family and test C, seed 1337, 10 sampled answers per task | 0 and 0 | 0 | 1.02 (incl. 0.08 of trials) | Done 2026-12-27 | Pass@10 17.3% and 14.6%; 8.1% and 6.4% without the 26 additions |
| Pass@k on final test V3, exploratory second run | V2 family and test C, seed 1337, 10 sampled answers per task | 0 and 0 | 0 | 0.51 | Done 2026-12-27 | Pass@10 0/100 for both; at least one program compiles for 94 and 83 tasks |
| Test on 200 training exercises | V2 family and test C, seed 1337 | 0 and 0 | 0 | 0.39 | Done 2026-12-27 | 35 and 18 of 200 solved |
| Test D | V3.3 data in random order, three epochs | 7,332,558 and 3,430,248 | 0.71 | 1.33 | Done 2026-12-27 | Dev Pass@1 15, 16 and 24; 155, 199 and 228 compile. Last checkpoint of seed 1337: 31 on dev, 56 of 200 seen exercises |

Total spend for the follow-up: about $20, including CPU checks and the diagnosis. [Cost table](docs/RUN_LOG_V33.md#cost-of-the-v33-experiment)
