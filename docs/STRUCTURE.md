# Repository structure

This page maps every folder and top-level file in `miniple-cobol`, says what it contains, and marks whether it is part of the **active** pipeline or kept as a **historical** record. Paths are relative to the repository root. For commands, see the [experiment guide](EXPERIMENT.md). For data provenance and checks, see the [data audit](DATA.md).

Status labels:

- **Active**: read or written by the current pipeline, including training V3.3, development V2.1 and V2.2, and final test V3. Final V2 is available for historical reproduction and disclosed follow-up evaluation.
- **Frozen**: must not be edited. Files are pinned by `SHA256SUMS` or manifests and checked by `scripts/verifica_progetto.py`.
- **Historical**: superseded, but still read by regeneration scripts or cited in `docs/DATA.md`. Keep in place.
- **Reference**: third-party or course material, vendored as-is.

## Overview

```text
miniple-cobol/
├── README.md, AGENTS.md, CONTRIBUTING.md, PROPOSAL.md   Team entry points
├── OPERATING_PLAN.docx                                   Historical operating plan
├── docs/                    Team documentation (course notes, data audit, experiment guide, this page)
├── scripts/                 Active pipeline: train, generate, score, compare, verify
├── tests/                   CPU tests for the team pipeline
├── dati/                    All COBOL data, from source corpus to frozen splits
│   ├── qwen-cobol/          Source corpus and its generators (Claude-authored tasks)
│   ├── preparazione/        Inventory, family map, frozen training exports and development splits
│   └── test-finale/         Frozen final tests (v1, v2, v3) and their builders
├── verifiche-preliminari/   Early audits plus a helper module the data scripts import
├── riferimenti/coboleval/   Vendored COBOLEval benchmark (for decontamination)
├── miniple-challenge/       Git submodule: the course starter code (pinned, do not edit)
└── runs/                    Archived run outputs and metrics
```

## Top-level files

| File | What it is | Status |
|---|---|---|
| `README.md` | Project summary, current status, data tables, links. | Active |
| `AGENTS.md` | Handoff state and constraints for anyone (human or AI agent) picking up the work. | Active |
| `CONTRIBUTING.md` | Branching rules, workstreams, and what to record in each PR and run. | Active |
| `PROPOSAL.md` | Experiment proposal: hypothesis, control vs. SFT vs. ablation, budget, stopping rule, run ledger. | Active |
| `OPERATING_PLAN.docx` | Earlier operating plan and historical checks. `docs/EXPERIMENT.md` supersedes its commands. | Historical |
| `.gitmodules` | Declares the `miniple-challenge` submodule (`spindro/miniple-challenge`). | Active |
| `.gitignore` | Ignores `.venv/`, `replications/`, `artifacts/`, checkpoints (`*.pt`, `*.ckpt`, `*.safetensors`), caches, and some course PDFs. | Active |
| `.gitattributes` | LF line endings for text, `.docx` as binary. | Active |

## `docs/`: team documentation

| File | What it is |
|---|---|
| `CHECKPOINTS.md` | The two selected V2 checkpoints and the V3.3 checkpoints: SHA-256, location, format, loading commands. |
| `COURSE.md` | Course notes: tracks A–F, dates (orals Dec 14/17/18/23, report Dec 29), resources. |
| `DATA.md` | Full data audit: v1 split, v1 audit findings, v2 fixes, v2.1 development revision, final test v2, scoring rubric, provenance, regeneration commands. |
| `EXPERIMENT.md` | V2 reproduction commands, the metrics, and a link to the V3.3 commands. |
| `RELATED_WORK.md` | References for training data, COBOL specialization, and functional evaluation. |
| `REPLICATE.md` | Modal setup and step-by-step V2 reproduction, with a link to the V3.3 launch guide. |
| `REPORT.md` | Full project write-up: V2 experiment, summary of the V3.3 follow-up, interpretation, validity checks, limitations, notes for the oral. |
| `DEMO.md` | Oral demo with archived answers of the base, V2 and V3.3 models. |
| `RUN_LOG.md` | Timestamped log of the V2 runs and of the preparation for V3.3. New runs go in `RUN_LOG_V33.md`. |
| `FINAL_TEST_V3.md` | Final test V3: contents, checks, and what is frozen. Used on 2026-12-23 and, for Pass@k, on 2026-12-27. |
| `RUN_LOG_V33.md`, `REPLICATE_V33.md`, `REPORT_V33.md` | The V3.3 experiment: log of every run, commands to repeat it by hand, and detailed report. |
| `risultati/` | Course result metadata of the two V2 models and the two V3.3 models of the final test, written by `scripts/compila_result.py`, and the domain table. |
| `grafici/` | Report figures (PNG, SVG) and their data (CSV), written by `scripts/grafici.py`. |
| `STRUCTURE.md` | This page. |

## `scripts/`: active pipeline

All scripts run from the repository root. `miniple_sft.py` is a shared module, the rest are command-line tools.

| Script | Role | Used in |
|---|---|---|
| `modal_app.py` | Runs training, generation, scoring, and the course benchmarks (`retention`) on Modal (approved A10G, 24 GB). | GPU runs |
| `miniple_sft.py` | Shared module: chat template, checkpoint loading and SHA check, data loading, masked loss. Imported by the others. | All |
| `verifica_progetto.py` | Verifies a clone without GPU: submodule revision, frozen data checksums, course starter checks. `--checkpoint` also verifies the 50B weights. | Setup |
| `train_sft.py` | Full-weight SFT from the 50B checkpoint. `--arm famiglie` (family sampling, main) or `--arm righe` (row sampling, ablation). `--pilot-steps N` for the pilot. Writes `config.json`, `metrics.jsonl`, `ordine.txt`, `result.json`, checkpoints. | Training |
| `genera_cobol.py` | Greedy generation of one completion per prompt for `--split dev`, `--split finale` or `--split finale-v3`. | Evaluation |
| `valuta_cobol.py` | Compiles and runs completions with GnuCOBOL in an isolated sandbox, and scores Pass@1, the 4 instruction checks and the [stepwise metrics](EXPERIMENT.md#read-the-stepwise-metrics). Saves program outputs. | Evaluation |
| `confronta_modelli.py` | Paired comparison of two score reports, such as V3.3 vs. V2 family: wins, losses, ties, 95% interval and exact p-value. | Evaluation |
| `confronta_esiti.py` | Paired comparison base vs. SFT on the 50 final prompts: tasks gained and lost. | Evaluation |
| `valuta_loss.py` | Runs the course validation loss with exact token counts, for the retention comparison. | Retention |
| `dettaglio_sviluppo.py` | Compares V3.3 with V2 family on development v2.2 for the three seeds, and counts unneeded loops. | Evaluation |
| `ordini_prova.py`, `confronta_prove.py` | Training orders of controlled tests A and B, and the comparison of tests A, B, C and D with V2 and V3.3. | Test |
| `ordini_epoche.py` | Training orders of test D, three epochs of V3.3 in random order. | Test |
| `campiona_cobol.py`, `calcola_pass_k.py` | Sample several answers per task on a GPU, and compute Pass@k from their scores. | Evaluation |
| `esercizi_visti.py` | Picks 200 exercises that V2 family and V3.3 in random order trained on, builds their cases in `dati/preparazione/esercizi-visti/`, and compares the results with development. | Evaluation |
| `vicinanza_training.py` | Compares the solved tasks with how close they are to the training solutions, from saved results. | Evaluation |
| `analisi_semi.py` | Prints how the seeds differ, the intervals by family and the order of the exercises, from saved results. | Evaluation |
| `diagnosi_v33.py` | Prints the numbers behind the diagnosis of V3.3, from saved results. | Evaluation |
| `perdita_per_esercizio.py`, `prova_apertura.py` | Diagnosis tests: loss on each task, and answers continued from a given first line. | Evaluation |
| `compila_result.py` | Fills the course result template for the V2 and V3.3 models. | Report |
| `grafici.py` | Draws the report figures (training and dev CE curves, dev and final-test results, retention) from `runs/`, with one CSV of plotted values per figure. Needs matplotlib. | Report |

## `tests/`

| File | What it covers |
|---|---|
| `test_progetto.py` | CPU tests: masked loss and gradients vs. a padded reference, message boundaries, checkpoint reload after one update, the zero-shot stopping rule of the generator, the settings check of the paired comparison, scorer edge cases (wrong result, wrong signature, `GOBACK` inside a literal). Run with `python -m unittest discover -s tests -v`. |
| `test_finale_v3.py` | The frozen final test V3 matches its sources and follows its rules. |
| `test_sviluppo_v22.py` | The frozen development v2.2 cases match their sources, are new, and defeat programs without logic. |
| `test_pass_k.py` | Pass@k: the formula against a full count, known outcomes, and reports that do not belong together. Needs neither GnuCOBOL nor PyTorch. |
| `test_vicinanza.py` | Closeness to training: names do not count, and closer programs get higher values. Needs neither GnuCOBOL nor PyTorch. |
| `test_metriche.py` | Stepwise metrics: trivial programs, baseline-adjusted pass rate, grouped views, paired comparison, and the V2 counts reproduced from the published scores. Needs neither GnuCOBOL nor PyTorch. |

## `dati/`: COBOL data

The data flows in one direction: **`qwen-cobol/` (source corpus) → `preparazione/` (inventory, families, splits) → training and development files**, while **`test-finale/`** is built separately and checked against everything else for overlap.

### `dati/qwen-cobol/`: source corpus and generators

Claude-authored GnuCOBOL subprogram tasks in COBOLEval format, copied from the original Qwen-COBOL working directory. See its own `README.md`.

| Content | What it is | Status |
|---|---|---|
| `out/sft_coboleval.jsonl` (27 MB) | The frozen source corpus: 4,804 rows. Everything downstream starts from it. | Frozen |
| `programs.py`, `programs_ext.py` | Original hand-authored task and solution pool. | Historical |
| `gen_*.py` (13 files) | Programmatic generators by domain: strings, lists, records, compound pipelines, stats, decimals, matrices, hard algorithms, text, mirrors, idiom variants, numeric extras. | Historical (read by `inventaria.py`) |
| `gen_*_cache.json` | Cached generator outputs, needed to reproduce the corpus and the v1 audit. | Historical |
| `build_dataset.py`, `builders.py`, `coboleval_format.py` | Assemble, compile, and format tasks. `coboleval_format.py` also holds the 4 few-shot anchors. | Historical (imported by test builders) |
| `decontam_guard.py` | Overlap screening against COBOLEval. Imported by the final-test builders. | Active as a library |
| `harness.py`, `runtime_test.py`, `spot_check*.py`, `test_prototypes.py`, `style_variants.py`, `summarize_mirrors.py` | Run and spot-check reference programs, misc. utilities from the authoring phase. | Historical |

### `dati/preparazione/`: from corpus to train/dev splits

| Content | What it is | Status |
|---|---|---|
| **`v3.3/`** | **Training export of the V3.3 runs**, with 3,500 examples across 1,274 families, regression cases, a ledger, and checksums. | **Active, frozen** |
| `genera_v33.py`, `specifiche_v33.py`, `casi-ereditati-v33.jsonl` | V3.3 generator, replacement tasks and inherited fixtures. | Regeneration only |
| `analizza_testo.py` | Reproduce the [text task audit](TEXT_AUDIT.md) from frozen inputs and V2 results. | Analysis |
| `v3.2.1/` | Parent of V3.3 with overflow corrections. | Frozen |
| `v3.2/`, `genera_v32.py`, `specifiche_v32.py` | Parent export and the generator for its 500 added examples. | Frozen parent and regeneration sources |
| `genera_v321.py`, `casi-overflow-v321.jsonl` | V3.2.1 repair generator and its regression cases. | Regeneration only |
| `v2/train.jsonl` | Training export used in the published runs and kept as the CLI default. Contains 1,567 examples across 594 families. | Historical, frozen |
| `v2/registro.jsonl`, `v2/riepilogo.json`, `v2/SHA256SUMS` | Per-ID ledger of changes and collapses, summary with counts and hashes. | Historical, frozen |
| `v2/dev.jsonl` | Development v2. Superseded by v2.1 (only HA-SLIDE-03 differs). | Historical |
| **`sviluppo-v2.1/dev.jsonl`** | **Development set used for checkpoint selection**: 260 examples, 105 families. | **Active, frozen** |
| **`sviluppo-v2.1/casi.jsonl`** | **920 functional cases for the 260 dev tasks**, read by `valuta_cobol.py --split dev`. | **Active, frozen** |
| `sviluppo-v2.1/riepilogo.json`, `SHA256SUMS` | Summary and checksums. | Active, frozen |
| **`sviluppo-v2.2/`** | **2,883 functional cases for the same 260 dev tasks**: the 920 of v2.1 and 1,963 new ones. Read by `valuta_cobol.py --split dev-v2.2`. Prompts stay in v2.1. | **Active, frozen** |
| `prove-v3.3/` | Training orders of the two controlled tests on V3.3, with checksums. Made by `scripts/ordini_prova.py`. | Test |
| `epoche-v3.3/` | Training orders of test D, with checksums. Made by `scripts/ordini_epoche.py`. | Test |
| `esercizi-visti/` | 200 training exercises with 1,885 cases, to test what the models learned. Made by `scripts/esercizi_visti.py`. | Evaluation |
| `oracoli_v22.py`, `amplia_sviluppo.py` | Python functions and input generators for the new cases, and the script that builds, checks and exports them. | Frozen |
| `etichette-valutazione.jsonl` | Type of logic for the 260 dev and 50 final tasks, plus dev family IDs. Groups the scores. | Active |
| `etichetta_valutazione.py` | Writes the labels with the V3.3 training rules. | Regeneration only |
| `oracoli-sviluppo.jsonl` | Independent expected results used to add the second case per dev task in v2.1. | Active (input to v2.1) |
| `split-provvisorio/` | v1 split (4,100 train / 704 dev) and its manifest. Input to `prepara_v2.py` and the v1 audit. | Historical |
| `casi-sviluppo-v2.jsonl`, `SHA256SUMS-sviluppo` | First dev fixture export (v2). Input to `aggiorna_sviluppo.py`. | Historical |
| `inventario.jsonl` | Links each corpus row to its generator spec, with token counts. | Historical (input) |
| `mappa-famiglie/` | Family map: `famiglie.jsonl` (699 families), `collegamenti.jsonl`, `riepilogo.json`, and an empty `coppie-da-rivedere.jsonl`. | Historical (input) |
| `revisione-coppie.jsonl` | Manual review of 96 similar pairs. | Historical |
| `inventaria.py` → `raggruppa_famiglie.py` → `assegna_split.py` → `prepara_v2.py` → `esporta_casi_sviluppo.py` → `aggiorna_sviluppo.py` | The regeneration chain, in that order. | Regeneration only |
| `confronta_test_finale.py` | Overlap check between final-test specs and all known families. | Regeneration only |

### `dati/test-finale/`: frozen final test

| Content | What it is | Status |
|---|---|---|
| **`v2/prompt.jsonl`** | **The 50 prompts sent to the V2 models after checkpoint selection.** Used once. | **Active, frozen** |
| `v2/casi-nascosti.jsonl`, `v2/riferimenti.jsonl` | 529 hidden cases and reference solutions. Read only by the scorer. | Active, frozen |
| `v2/rubrica.json` | Frozen scoring rubric. | Active, frozen |
| `v2/manifest-v2.json`, `v2/SHA256SUMS`, `v2/verifica-riferimenti.json`, `v2/confronto-con-corpus.json`, `v2/revisione-sovrapposizioni.json` | Hashes, reference checks, and overlap checks. | Active, frozen |
| `v1/` | First 19-task version. Input to `prepara_v2.py`. | Historical |
| `esercizi.py` | Task specs and Python oracles. | Regeneration only |
| `valida_ed_esporta.py`, `estensione_v2.py`, `esporta_v2.py`, `revisione_v2.json` | Build, verify, and freeze v1 and v2. | Regeneration only |
| **`v3/`** | **Final test for the V3.3 models**: 100 tasks, 1,200 hidden cases, labels, pages for reading them, and a manifest that also pins the scoring scripts. Used on 2026-12-23 and, for Pass@k, on 2026-12-27. [Guide](FINAL_TEST_V3.md) | **Active, frozen** |
| `casi_revisione_v3.jsonl` | The 23 cases that replaced others after the review of the V3 tasks. | Frozen |
| `base_v3.py`, `esercizi_v3_facili.py`, `esercizi_v3_medi.py`, `esercizi_v3_difficili.py` | Task builder, and the V3 tasks with their solutions and Python functions. | Frozen |
| `verifica_v3.py` | Checks the V3 tasks and writes the frozen export. | Frozen |

## `verifiche-preliminari/`: early audits and a helper module

Despite the name ("preliminary checks"), this folder is **not** disposable. `verifica_preliminare.py` is imported as a library by `inventaria.py`, `prepara_v2.py`, `confronta_test_finale.py`, `valida_ed_esporta.py`, and `esporta_v2.py`, and its hash appears in the final-test manifest.

| File | What it is |
|---|---|
| `verifica_preliminare.py` | CPU audit of the source corpus, and shared helpers (fingerprints, compile and run). Output: `esito_preliminare.json`. |
| `verifica_accumulo.py` | Checks that gradient accumulation matches a full batch. Output: `esito_accumulo.json`. |
| `audit_training.py` | The v1 training audit that led to v2. Output: `audit-training-v1.json` (540 KB). |
| `starter-tests.log` | Log of the course starter tests. |

## `riferimenti/coboleval/`: vendored benchmark

COBOLEval at revision `0bb96c3` (BloopAI): `data/CobolEval.jsonl`, `data/HumanEval.jsonl`, its Python evaluation scripts, and a Rust runner. Used only to screen our data and final test for overlap. **Reference**, do not edit.

## `miniple-challenge/`: course submodule

The official course repository (`spindro/miniple-challenge`), pinned at `99aa2da`. It contains the model (`model.py`), pretraining (`train.py`), data and checkpoint downloaders, the benchmark evaluator (`scripts/evaluate.py`), course docs (`docs/TRACKS.md`, `PROTOCOL.md`, `DELIVERABLES.md`, `SETUP.md`), report templates, and the 3B/50B baselines. The 50B weights (`baselines/50b/final_l3_mix.pt`) are downloaded here and git-ignored.

**Do not edit or reorganize it.** Team code stays outside. Share any starter changes as patches.

## `runs/` and `replications/`

The committed `runs/` folders contain the evidence from the original experiment. The evidence of the V3.3 experiment is in `runs/v33/`. New local training, scoring, and downloads use `replications/`. The Modal volume still uses its own `runs/` path. Store the checkpoint files separately and record their URL and SHA-256 in [CHECKPOINTS.md](CHECKPOINTS.md).

## Where to look for…

| I want to… | Go to |
|---|---|
| Repeat the V3.3 runs | [V3.3 replication guide](REPLICATE_V33.md) |
| Reproduce the published V2 runs | [Experiment guide](EXPERIMENT.md) and [Modal reproduction guide](REPLICATE.md) |
| See the V3.3 dataset | [Training V3.3](../dati/preparazione/v3.3/) |
| See dev data and cases | `dati/preparazione/sviluppo-v2.1/`, and `sviluppo-v2.2/` for the larger set of cases |
| See the V2 final-test prompts | `dati/test-finale/v2/prompt.jsonl` |
| Read final test V3 | [Final test V3](FINAL_TEST_V3.md) |
| Understand why the data looks like it does | `docs/DATA.md` |
| Check deadlines and track rules | `docs/COURSE.md`, `miniple-challenge/docs/TRACKS.md` |
| Know what to submit | `miniple-challenge/docs/DELIVERABLES.md`, `miniple-challenge/templates/REPORT.md` |

## Notes for reorganizing

- Many scripts use hard-coded relative paths (for example `dati/preparazione/split-provvisorio`, `verifiche-preliminari`, `dati/qwen-cobol/out/sft_coboleval.jsonl`, `riferimenti/coboleval`), and the final-test manifest records source paths and hashes. Moving or renaming these folders breaks regeneration and `verifica_progetto.py`.
- `dati/qwen-cobol/gen_records_cache.json` and `gen_records_validated_cache.json` are byte-identical (SHA-256 `dd2728df…`).
- Folder and script names are in Italian, while new documentation and code comments are in English, as `AGENTS.md` requires. Keep existing names for compatibility.
