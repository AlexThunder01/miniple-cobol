# MiniPLE COBOL · Track E

This Fundamentals of Data Science project tests whether supervised fine-tuning of the **MiniPLE 50B checkpoint** improves completion of unseen GnuCOBOL subprograms and how it affects performance on the four original course benchmarks. The model has 146.5 million parameters and was pretrained on approximately 50 billion tokens. [Experiment proposal](PROPOSAL.md)

## Project status

**V3.3 does not improve Pass@1.** It has 3,500 exercises across 1,274 families. On the new final test of 100 tasks, frozen before training, all five models solve 0 tasks, and V2 family compiles the most programs. On development, V3.3 did worse than V2 with the planned order and is level with V2 in random order. [V3.3 report](docs/REPORT_V33.md) · [Run log](docs/RUN_LOG_V33.md) · [Commands to run it by hand](docs/REPLICATE_V33.md) · [Final test V3](docs/FINAL_TEST_V3.md)

**Published V2 results.** The original experiment used training V2 and development V2.1 on the approved Modal A10G (24 GB). CPU checks covered an update of the official base checkpoint and verified the development and final-test reference solutions. On the final test, the base model and both fine-tuned models passed 0 of 50 tasks. Fine-tuned programs compiled for 32 tasks with family sampling and 27 with row sampling. On the course benchmarks, fine-tuning raises validation cross-entropy from 2.80 to 3.29 (family) and 3.19 (row) and changes the four accuracies only a little. [Report](docs/REPORT.md) · [Run log](docs/RUN_LOG.md) · [Raw evidence](runs/) · [Experiment guide](docs/EXPERIMENT.md) · [Team workflow](CONTRIBUTING.md)

## Getting started

Run these commands from the root of your clone. The verification checks the course code revision, frozen data and reference artifacts, and the course starter on CPU.

```bash
git submodule update --init --recursive
python3 scripts/verifica_progetto.py
```

For Modal, follow the launch guide to prepare the official 50B checkpoint on your selected volume. For local training or evaluation, download and verify the checkpoint locally. [Modal guide for V2](docs/REPLICATE.md) · [Modal guide for V3.3](docs/REPLICATE_V33.md)

```bash
(cd miniple-challenge && python3 scripts/download_checkpoints.py --checkpoint 50b)
python3 scripts/verifica_progetto.py --checkpoint
```

The project's integration tests require Linux, Python 3.12, PyTorch, GnuCOBOL 3.2, Bubblewrap, and util-linux. Regenerating the data also requires `tokenizers`. Follow the course's Linux setup for the RTX 3090. [CPU and GPU commands](docs/EXPERIMENT.md) · [Course setup](miniple-challenge/docs/SETUP.md) · [Data verification commands](docs/DATA.md#rerun-the-checks)

To inspect the results without a GPU, run the [archived development demo](docs/DEMO.md) or compare the saved final scores with `python3 scripts/confronta_esiti.py --dir runs/finale --sft famiglie` (use `righe` for the other arm). New local runs write to `replications/`.

## Fine-tuning data

Alessandro Catania’s earlier Qwen-COBOL project supplied a corpus of 4,804 synthetic exercises and the tools used to build and check them. For Track E, our team audited that corpus, built family-disjoint training and development sets, and prepared a separate final test. Every fine-tuning run started from the course MiniPLE checkpoint. The reported results compare that base model with its fine-tuned versions. [Project contributions and sources](docs/REPORT.md#project-contributions-and-sources)

| Split | Examples | Families | Non-padding input positions | Assistant targets |
|---|---:|---:|---:|---:|
| [Training V3.3 (follow-up)](dati/preparazione/v3.3/) | 3,500 | 1,274 | 2,444,186 | 1,143,416 |
| [Training V2 (published runs)](dati/preparazione/v2/train.jsonl) | 1,567 | 594 | 824,876 | 350,416 |
| [Development v2.1](dati/preparazione/sviluppo-v2.1/dev.jsonl) | 260 | 105 | 138,944 | 58,890 |

Each example pairs an instruction with a COBOL completion. V3.3 consolidates repeated exercises, fixes min-max normalization and adds 72 text tasks and 36 median tasks. [Text results audit](docs/TEXT_AUDIT.md) · [Data audit](docs/DATA.md#training-with-v33)

Choose the checkpoint using assistant-token loss on development. The scorer also has **920 functional cases across the 260 development tasks**, at least two per task. Version 2.2 raises this to 2,883 cases and at least 10 per task, for the same tasks. Version 2.1 adds an independent input to all 227 tasks that previously had a single case and corrects the reference for maximum sliding-window average. [Development cases](dati/preparazione/sviluppo-v2.1/casi.jsonl) · [Verification and limitations](docs/DATA.md#active-development-split-v21)

<a id="split-train-e-sviluppo-provvisorio"></a>
<a id="split-train-e-sviluppo"></a>
<a id="audit-prima-del-training"></a>

The data audit records provenance, corrections, comparisons with earlier releases, and regeneration commands. [Data audit](docs/DATA.md)

## COBOL final test v2

After checkpoint selection, generate one answer per prompt with the same settings for each model. The frozen test contains **50 prompts**, **529 hidden cases**, and **200 instruction checks**. One task accounts for 2 percentage points of Pass@1. All reference programs compile and pass their cases. Final V2 has already been used for the published V2 experiment. Report any further use as a follow-up on an examined benchmark. [Prompts](dati/test-finale/v2/prompt.jsonl) · [Scoring rubric in English](docs/DATA.md#scoring-rubric) · [Manifest](dati/test-finale/v2/manifest-v2.json) · [Reference checks](dati/test-finale/v2/verifica-riferimenti.json)

## COBOL final test V3

This test was written for the V3.3 models and frozen before their training. It contains **100 prompts** and **1,200 hidden cases**. Five models ran on it once, on 2026-12-23, and none solved a task. On 2026-12-27 two of them ran on it again with 10 sampled answers per task, as an exploratory follow-up, and still solved none. Report any further use as a follow-up on an examined benchmark. [Contents and checks](docs/FINAL_TEST_V3.md) · [Results](docs/REPORT_V33.md#final-test-v3-1)

## Team documents

- Map of every folder and file, with active, frozen, and historical status. [Repository structure](docs/STRUCTURE.md)
- Instructions for agents with the current state, startup commands, and experiment constraints. [AGENTS.md](AGENTS.md)
- Operating plan and historical checks. Use the experiment guide for the current commands and data. [Operating plan](OPERATING_PLAN.docx) · [Experiment guide](docs/EXPERIMENT.md)
- Modal setup and step-by-step reproduction of the published V2 runs. [Replication guide](docs/REPLICATE.md)
- Papers and benchmark citations for the project. [Related work](docs/RELATED_WORK.md)
- Timestamped record of every GPU run and evaluation, with commands, results, and costs. Add an entry for each run. [V2 run log](docs/RUN_LOG.md) · [V3.3 run log](docs/RUN_LOG_V33.md)
- Short oral demonstration with an exact archived prompt, the answers of the base, V2 and V3.3 models, and the scoring command. [Demo](docs/DEMO.md)
- Download the V2 and V3.3 checkpoints and verify their hashes before inference. [Checkpoint folder on Google Drive](https://drive.google.com/drive/folders/17HJ5KFuS9pwh_9JUAwProc-BnqIJ7psN?usp=drive_link) · [Hashes and loading instructions](docs/CHECKPOINTS.md)
- Full write-up of the project: question, data, method, results, follow-up, interpretation, validity checks, limitations, and notes for the oral. [Report](docs/REPORT.md)
- Detailed report and commands of the V3.3 follow-up. [V3.3 report](docs/REPORT_V33.md) · [V3.3 replication guide](docs/REPLICATE_V33.md)
- Track summaries, course dates, and resources. [Course notes](docs/COURSE.md)
- Requirements for the proposal, report, artifacts, and demo. [Course deliverables](miniple-challenge/docs/DELIVERABLES.md)
