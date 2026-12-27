# Run the MiniPLE COBOL experiment

For the V3.3 follow-up, which is finished, use its own guide. [V3.3 commands](REPLICATE_V33.md) · [V3.3 report](REPORT_V33.md)

Run the commands below from the repository root to reproduce the published V2 experiment. They use the original training budget and write to `replications/`. The committed files in `runs/` contain the original evidence. In the V2 experiment, the pilot used development data. After checkpoint selection, the team compared the models on 50 held-out COBOL tasks and the four course benchmarks. Any further evaluation on Final V2 is a follow-up on an already examined split. [Research question and success criteria](../PROPOSAL.md)

## 1. Run the CPU checks

Use Linux x86-64, Python 3.12, PyTorch, `tokenizers`, GnuCOBOL 3.2, Bubblewrap with namespaces available, and `prlimit` from util-linux. The team's test only needs PyTorch and `tokenizers` on the Python side. Install the course requirements to run both test suites.

```bash
git submodule update --init --recursive
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r miniple-challenge/requirements.txt
python3 scripts/verifica_progetto.py
python -m unittest discover -s tests -v
(cd miniple-challenge && python -m unittest discover -s tests -v)
```

The team tests compare loss and gradients with a padded reference batch, verify message boundaries, and reload a checkpoint after one update. The scorer tests cover a valid reference, a wrong result that compiles, a wrong signature, and `GOBACK` inside a literal. The repository verifier checks development fixture hashes.

In a local test with Python 3.12, PyTorch 2.12.1, and GnuCOBOL 3.2.0, one FP32 update from the real checkpoint on `HA-BASE-04` used 309 input positions and 51 assistant targets. Cross-entropy on development example `NTH-EVEN` matched before and after checkpoint reload. The scorer accepted all 260 development references on 920 cases and all 50 final references on 529 cases and 200 instruction checks. These are pipeline checks. Model results are in the [run log](RUN_LOG.md).

## 2. Run a GPU pilot

The team's actual runs used the approved Modal A10G (24 GB), through `scripts/modal_app.py`. The [replication guide](REPLICATE.md) gives those commands. This section runs the same scripts directly on a Linux machine.

Check the GPU allocation and free memory on the assigned machine. The course installer uses Python 3.12, PyTorch 2.8, and FlashAttention. Use the same environment for all experiment arms. [Course setup](../miniple-challenge/docs/SETUP.md)

```bash
nvidia-smi
bash miniple-challenge/scripts/install.sh
source miniple-challenge/.venv/bin/activate
(cd miniple-challenge && python scripts/download_checkpoints.py --checkpoint 50b)
python scripts/verifica_progetto.py --checkpoint
mkdir -p replications
python -m pip freeze > replications/ambiente.txt
python scripts/train_sft.py --device cuda --arm famiglie --pilot-steps 20 --out replications/pilot
```

Use a new output directory for each run. Check that cross-entropy and gradients are finite. Use `metrics.jsonl` to calculate input positions per second between updates and read peak allocated memory. The elapsed time in `result.json` includes validation and checkpoint writes during training. Record total machine occupancy separately and compare it with the allocation before launching the two full runs.

Run generation and scoring on one development prompt to check the full pipeline.

```bash
python scripts/genera_cobol.py --device cuda --checkpoint replications/pilot --split dev --limit 1 --out replications/pilot/dev.jsonl
python scripts/valuta_cobol.py --split dev --generazioni replications/pilot/dev.jsonl --out replications/pilot/dev.json
```

The report records the number of responses received and retains the full split denominator for a partial check. Inspect the corresponding entry in `exercises` to review an individual task. You can transfer the generated responses to a Linux scoring machine and use one GnuCOBOL version for all arms.

## 3. Train and select on development

```bash
python scripts/train_sft.py --device cuda --arm famiglie --out replications/famiglie
python scripts/train_sft.py --device cuda --arm righe --out replications/righe
```

Each run starts from the official weights and initializes AdamW with weight decay 0.01, gradient norm clipping at 1, and seed 1337. The chat template is `BOS user_start instruction user_end assistant_start completion assistant_end`. Supervision starts at the first completion token and ends at `assistant_end`. The trainer processes one sequence at its actual length and accumulates gradients across up to 16 sequences, weighting each loss by its number of assistant targets. The loss and token counts therefore exclude padding.

| Arm | Sampling with replacement | Planned exposures | Input positions | Assistant targets |
|---|---|---:|---:|---:|
| Main | Uniform family, then uniform example within the family | 3,059 | 1,648,930 | 730,125 |
| Ablation | Uniform example across the training set | 3,119 | 1,649,593 | 705,035 |

Sampling stops before the first full sequence that would exceed the cap. The arms differ by 663 input positions (0.0402%). The selected checkpoint can precede the end of the run. Each arm writes example IDs in order to `ordine.txt`, run conditions to `config.json`, and per-update training cross-entropy and scheduled development checks to `metrics.jsonl`. `result.json` identifies the lowest-development-CE checkpoint after at least one update and records its hash. If a run is interrupted, start a new one from the official weights and log the compute already spent.

## 4. Compare the selected checkpoints

To reproduce the published paired comparisons from archived outputs, run the two comparison commands below with `--dir runs/finale`. Running the full sequence is a new post-publication replication. Record it as such.

For the base-model baseline, `genera_cobol.py` also accepts `--few-shot N` (0 to 4 hand-written examples) with `--few-shot-format plain` or `chat`. Decoding stops once an answer is finished. `train_sft.py --seed` sets a different seed for repeat runs (default 1337).

The generator reads the frozen final prompts. It uses greedy decoding, stops logically at the first `assistant_end`, and limits responses to 1,024 new tokens. On GPU, the cached generator computes a block and discards tokens after the first end-of-turn marker. Retain the raw JSONL. The scorer compiles in fixed format with runtime checks and runs each case in an isolated process with a timeout.

```bash
mkdir -p replications/finale
(
set -e
for nome in base famiglie righe; do
  pesi="replications/$nome"
  if [ "$nome" = base ]; then pesi=miniple-challenge/baselines/50b/final_l3_mix.pt; fi
  python scripts/genera_cobol.py --device cuda --checkpoint "$pesi" --split finale --out "replications/finale/$nome.jsonl"
  python scripts/valuta_cobol.py --split finale --generazioni "replications/finale/$nome.jsonl" --out "replications/finale/$nome.json"
done
)
python scripts/confronta_esiti.py --dir replications/finale --sft famiglie
python scripts/confronta_esiti.py --dir replications/finale --sft righe
```

Report Pass@1 as `passed / total`, prompt-level adherence as `prompts_all_checks / total`, and instruction-level adherence as `checks_passed / checks_total`. Read the tasks gained and lost in the paired comparison. Each task report records compilation status and case outcomes. The completion-only check uses fixed-format columns, structure, and syntax diagnostics. The scorer checks the raw signature, `GOBACK`, and the closing statement while ignoring comments and literals. Keep representative failures and discuss ambiguous cases in the report. [Scoring rubric](DATA.md#scoring-rubric)

### Read the stepwise metrics

Pass@1 stays the main metric. The scorer also reports where each answer stops, under `metrics` for the split and `steps` for each task.

| Step | A task counts when |
|---|---|
| `format` | The answer passes all four instruction checks |
| `compiles` | The assembled program compiles |
| `runs` | Every case finishes without a crash or timeout |
| `reacts_to_input` | At least two valid outputs differ under the scoring rules |
| `beats_trivial` | It passes more cases than the best trivial program (beats the trivial baseline) |
| `passed` | It passes every case (Pass@1) |

A trivial program returns one fixed answer or copies one whole input to `RESULT`. The scorer picks the single program that passes the most cases of the task. An answer can beat this baseline by learning a shortcut, so the step does not prove that it solves the task.

The **baseline-adjusted pass rate** (`adjusted_pass_rate`) is the share of the gap between the trivial baseline and a perfect solution that the answer closes: `max(0, (passed - trivial) / (all - trivial))`. With 10 cases, a baseline that passes 4 and an answer that passes 7, it is 0.50. An answer that cannot be assembled or compiled gets 0, and crashes and timeouts count as failed cases.

When a trivial program passes every case, the rate is undefined and stored as `null` for every model. The mean covers only the other tasks, which are the same for all models. Report `adjusted_excluded`, the number of tasks left out, next to the mean. These tasks still count in Pass@1 and in the totals of the six steps.

Report each step as a count out of all tasks. They are not a strict sequence: an answer can compile and still fail the format checks. `views` groups the same numbers by family, type of logic and, when the label file has them, level, logic group and both together. Compare trained and new kinds of logic within a level, because the new kinds are more common among the hard tasks. `family_pass_rate` and `family_adjusted_pass_rate` average the family results, so large families do not dominate. The labels come from [etichette-valutazione.jsonl](../dati/preparazione/etichette-valutazione.jsonl) and are used only after scoring.

Each case record keeps up to 2,000 characters of program output, or the error message of a failed run. To score committed answers again without a GPU, pass their paths under `runs/`.

```bash
modal run scripts/modal_app.py::rescore --names finale/famiglie,famiglie-dev/dev --out replications/rescore
```

`--split dev-v2.2` scores development answers on the larger set of cases. `--split finale-v3` is for [final test V3](FINAL_TEST_V3.md), with its own labels. That test was used on 2026-12-23 and again for Pass@k on 2026-12-27, so disclose any new run on it.

These metrics were chosen after the V2 results were known. Applied to the V2 answers, they are exploratory.

### Compare two models

`confronta_modelli.py` compares two score reports task by task. The main comparison was V3.3 in random order against V2 family on final test V3. [Results](REPORT_V33.md#final-test-v3-1)

```bash
python scripts/confronta_modelli.py --new <V3.3 report>.json --old <V2 family report>.json
```

It reports wins (tasks only the new model solves), losses, ties, the Pass@1 difference with a 95% paired interval, and the two-sided exact McNemar p-value. The interval is the Wald interval with the Bonett-Price adjustment, checked against [a published example](https://cran.r-project.org/web/packages/ratesci/vignettes/paired_contrasts.html). The script stops if the scorer, cases, prompts or decoding settings differ.

Both the interval and the p-value assume independent tasks. Many development tasks share a family, so read them there with caution. Results by group are exploratory. Attribute a difference to the whole training recipe, since the data, the sampling and the token budget all changed.

### Pass@k

Pass@k is the chance that at least one of k answers passes every case. `campiona_cobol.py` samples 10 answers per task, and `valuta_cobol.py` scores each one as usual. `calcola_pass_k.py` then estimates Pass@k for every task as `1 - C(n-c, k) / C(n, k)`, with n answers and c correct ones, and takes the mean over the tasks. The [paper of Chen et al.](https://arxiv.org/abs/2107.03374) introduces this formula. The intervals draw whole families again.

```bash
modal run --detach scripts/modal_app.py::pass_k --checkpoint runs/famiglie --name famiglie --parts 5
modal volume get miniple-cobol runs/pass-k/famiglie/dev replications/pass-k/famiglie
python scripts/calcola_pass_k.py --split dev-v2.2 --scores replications/pass-k/famiglie/dev
```

For final test V3, add `--split finale-v3` to the first command and use `finale-v3` in place of `dev` and `dev-v2.2` in the others. Its tasks have no families, so each one counts on its own.

Add `--minus` with the folder of a second model to get the paired difference. Sampled Pass@1 is not comparable with the published Pass@1, which uses the most likely answer. [Results](REPORT_V33.md#pass5-and-pass10)

## 5. Measure general capability retention

Install evaluation dependencies in the same environment and run the full suite with identical batch sizes for the three checkpoints. The loss wrapper calls the course evaluator on the first 262,144 targets and records the exact token counts for variable-length SFT batches. The original course command's `training_tokens` field assumes a fixed number of tokens per update. For SFT checkpoints the wrapper now writes `inherited_training_tokens` (49,999,872,000), `sft_input_positions`, `assistant_targets`, and `training_tokens` as their sum. The archived files in `runs/finale/` were written before this change: there, `training_tokens` of an SFT checkpoint holds only the SFT input positions.

```bash
python -m pip install -r miniple-challenge/requirements-eval.txt
(
set -e
for nome in base famiglie righe; do
  pesi=miniple-challenge/baselines/50b/final_l3_mix.pt
  if [ "$nome" != base ]; then
    pesi=$(python -c 'import json, pathlib, sys; d=pathlib.Path(sys.argv[1]); print(d/json.loads((d/"result.json").read_text())["best"]["checkpoint"])' "replications/$nome")
  fi
  python scripts/valuta_loss.py --device cuda --checkpoint "$pesi" --out "replications/finale/$nome-ce.json"
  python miniple-challenge/scripts/evaluate.py --checkpoint "$pesi" --data-dir miniple-challenge/baselines/validation --batch-size 8 --out "replications/finale/$nome-benchmark.json"
done
)
```

Report HellaSwag and ARC-Challenge using `acc_norm`, and PIQA and ARC-Easy using `acc`. Add checkpoint hashes, actual exposures, GPU-hours, and decisions to the ledger. Submit the raw results, plots, selected checkpoint, and a reproducible failure example with the report. [Course deliverables](../miniple-challenge/docs/DELIVERABLES.md)
