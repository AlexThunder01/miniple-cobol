# COBOL data and verification

This guide records corpus provenance, revisions, and commands for reproducing the checks. Run commands from the repository root. See the [README](../README.md) for active exports.

Alessandro Catania’s earlier Qwen-COBOL project supplied the source exercises, generators, and initial validation tools archived under `dati/qwen-cobol/`. The family map, versioned splits, corrections, and separate final test documented below were prepared for the MiniPLE experiment. [Source snapshot](../dati/qwen-cobol/README.md) · [Model and experiment attribution](REPORT.md#project-contributions-and-sources)

## Initial split preparation

The initial inventory links each corpus row to the specification that reproduces its exact prompt, completion, and reference program. It includes per-row MiniPLE token counts. The family map assigns a `family_id` to all 4,804 examples. Version 1 uses the split below. [Inventory](../dati/preparazione/inventario.jsonl) · [Family map](../dati/preparazione/mappa-famiglie/famiglie.jsonl)

The map identifies 699 families. It groups declared variants, identical normalized completions, and exercises from the same template. The pair review documents 96 similarities and explains each merge or decision to keep examples separate. The summary records counts, hashes, and the sole example whose original specification was absent from the source JSONL. The near-duplicate scan covers the source corpus using text and code 5-grams. [Pair review](../dati/preparazione/revisione-coppie.jsonl) · [Family summary](../dati/preparazione/mappa-famiglie/riepilogo.json)

Install `tokenizers` and choose unused output paths to reproduce the inventory and map.

```bash
python dati/preparazione/inventaria.py --out /tmp/miniple-inventario.jsonl
python dati/preparazione/raggruppa_famiglie.py --inventory /tmp/miniple-inventario.jsonl --out-dir /tmp/miniple-mappa-famiglie
```

<a id="split-train-e-sviluppo-provvisorio"></a>

### Training and development v1

| Split | Examples | Families | Input positions | Assistant targets |
|---|---:|---:|---:|---:|
| [Training](../dati/preparazione/split-provvisorio/train.jsonl) | 4,100 | 594 | 3,148,815 | 1,808,962 |
| [Development](../dati/preparazione/split-provvisorio/dev.jsonl) | 704 | 105 | 564,754 | 325,457 |

The split uses seed 1337. From 512 family samples, it selects the closest to 15% in row count, input positions, assistant targets, and domain distribution. Checks confirmed disjoint normalized prompts, normalized bodies, and families. Each row pairs a user instruction with an assistant COBOL completion. [Split summary and hashes](../dati/preparazione/split-provvisorio/riepilogo.json)

### Pre-training audit of v1

Track E allows a focused domain and calls for removing near duplicates, fixing a development split, and reserving the final test. It specifies no minimum SFT token count. The hypothesis concerns GnuCOBOL subprogram completion in English. Each training example contains one user–assistant exchange and uses the same opening instruction.

The frozen tokenizer reproduces the per-row counts. Training examples have a median of 745 input positions after the shift, a 95th percentile of 1,223, and a maximum of 1,314. All fit the 2,048-token context. Training and development share no IDs, families, exact prompts, or normalized bodies. The family review helps address semantic similarity. Development covers 31 domains, 28 of which appear in training. All 50 median examples are in development.

Training has 1,037 normalized bodies across 4,100 rows. In 271 groups, the extra 2,505 rows share field declarations, the description before the example, and the normalized body. IDs and illustrative examples can vary. The `compound` and `record` domains contain 2,446 rows (59.7%) and 1,448,585 of 1,808,962 assistant targets (80.1%), which directly affects token-weighted loss.

| Training audit finding | Revision |
|---|---|
| 411 descriptions use one character per line, plus 86 in development. The affected generators are `gen_decimal` and `gen_hard_algos`. | Pass descriptions to the builder as lists of lines, including when the source provides a string. Regenerate and check both splits. |
| 1,843 example calls show `(...)` and the result with no arguments, plus 294 in development. | Recover arguments from the specification, distinguish actual values from array padding, and verify illustrative examples. Keep the complete instruction alone if the example is too long. |
| 90 ranking references return one plus the requested count. On five values with a tie, one reference gives `[2,2,4,1,5]` where the count is `[1,1,3,0,4]`. | Define one-based ranks and shared ranks for ties, or implement the literal count. Align the test with the chosen contract. |
| 60 variance references use an integer mean. On `[0,1,0,1,0,1]`, a reference returns 50 for population variance times 100. The correct result is 25. Another 70 histogram instructions omit thresholds. | Preserve precision until the final result and add an independent oracle. Specify the four histogram bins with boundaries at 10, 20, and 30 and include negatives in the first bin. |
| 18 top-k references use a sentinel within the valid range. One top-1 task returns key 0 instead of 11 on five valid values below −999,999. | Start with the first available candidate and check extreme values and ties. |

Of 4,100 references run on their source cases, 4,095 passed. Each case used a fresh GnuCOBOL 3.2.0 process, fixed format, runtime checks, and section reordering alone. The comparison checks the full returned array and preserves leading spaces. `CENTER` and `V-CENTER` add one leading space where the example shows two. `ID-REV-STR-ALT1` reverses the padding and leaves 47 spaces before `cba`. `INDENT-STR` and `V-INDENT-STR` insert the required two spaces and needed corrected expected results. The historical comparison used `strip()`, which concealed these differences. Fixed-point values use exact comparison and COMP-2 uses an absolute tolerance below 0.001. The four targeted checks for ranking, variance, top-k, and centering were counted separately.

The revision starts from the original IDs and family assignments, tracks changes and exclusions by ID, collapses equivalent items, and keeps variants that add meaningful edge cases. Recount tokens, refresh hashes, check overlap, and freeze the export before comparing models. Use assistant loss and verified development cases for the pilot. Record results for families and the two dominant domains. Use the final test after checkpoint selection.

Run the historical audit with `tokenizers`, GnuCOBOL, and the generator caches in place. The complete result includes flagged IDs, outcomes per task, and counterexample outputs. [Audit script](../verifiche-preliminari/audit_training.py) · [Complete v1 audit](../verifiche-preliminari/audit-training-v1.json)

```bash
LC_ALL=C.UTF-8 python verifiche-preliminari/audit_training.py > /tmp/audit-training-v1.json
```

## Fine-tuning data v2

| Split | Examples | Families | Input positions after shift | Assistant targets | Longest serialized example |
|---|---:|---:|---:|---:|---:|
| [Training v2](../dati/preparazione/v2/train.jsonl) | 1,567 | 594 | 824,876 | 350,416 | 1,294 |
| [Development v2](../dati/preparazione/v2/dev.jsonl) | 260 | 105 | 138,889 | 58,870 | 1,256 |

V2 repairs broken descriptions, removes example calls that lack arguments, and requests the COBOL completion only. Ranking uses one-based ranks with explicit tie handling. Histograms state their thresholds. Scaled population variance truncates after multiplication by 100 and admits values between −99,999,999 and 99,999,999 to fit `RESULT`. Top-k starts with the first available candidate and handles extreme values and ties. The revision also repairs centering, reversal, and indentation cases.

We collapsed 2,533 training rows and 444 development rows that share the same family, domain, and normalized interface, instruction, and code. Among equivalent rows, we prefer a complete example call, then the shorter token sequence. Pipeline and record tasks decreased from 80.1% to 24.2% of the training assistant targets. All families retained their v1 assignment.

GnuCOBOL verified 4,804 source cases and 580 additional cases, including rows later collapsed. The frozen tokenizer recounted all examples. Training and development share zero families, normalized prompts, and normalized bodies. The final v2 verification compared all 50 references with the active splits. Fixed-format execution uses runtime checks and a fresh process per case. Scoring checks the full output array and preserves leading spaces.

The per-ID ledger tracks changes, collapsed rows, and verification. The summary records domain counts, checksums, test overlap checks, and the compiler version. To regenerate, use `tokenizers`, GnuCOBOL, and the generator caches and choose a new output directory. [Per-ID ledger](../dati/preparazione/v2/registro.jsonl) · [Summary](../dati/preparazione/v2/riepilogo.json) · [Preparation script](../dati/preparazione/prepara_v2.py)

~~~bash
LC_ALL=C.UTF-8 python dati/preparazione/prepara_v2.py --out-dir /tmp/miniple-dati-v2
(cd /tmp/miniple-dati-v2 && sha256sum -c "$OLDPWD/dati/preparazione/v2/SHA256SUMS")
~~~

### First development fixture export

The v2 fixture export has one row for each of the 260 development `task_id` values, with the corresponding COBOL result declaration and a list of cases. Each case contains inputs, the expected result, and source row IDs. The 704 source cases yield 692 distinct inputs after merging within each task. The exporter detects conflicting expected results and runs each case against the matching v2 reference with GnuCOBOL. [Historical development fixtures](../dati/preparazione/casi-sviluppo-v2.jsonl)

There were 227 tasks with a single case. Some inputs are visible in prompt examples. Treat these cases as development diagnostics. The 529 final cases are reserved for the comparison after checkpoint selection.

~~~bash
LC_ALL=C.UTF-8 python dati/preparazione/esporta_casi_sviluppo.py --out /tmp/miniple-casi-sviluppo-v2.jsonl
cmp dati/preparazione/casi-sviluppo-v2.jsonl /tmp/miniple-casi-sviluppo-v2.jsonl
~~~

## Active development split v2.1

The trainer uses 260 development examples from 105 families, totaling 138,944 input positions and 58,890 assistant targets. The longest serialized example has 1,256 tokens. Training uses v2. The scorer loads 920 cases. Each of the 227 previously single-case tasks has a new input with a different expected result. The expected values come from the specifications and may be shared across equivalent variants. Each case was run against its corresponding reference subprogram. [Development data](../dati/preparazione/sviluppo-v2.1/dev.jsonl) · [Cases](../dati/preparazione/sviluppo-v2.1/casi.jsonl) · [Independent expected results](../dati/preparazione/oracoli-sviluppo.jsonl)

A check caught an error in **HA-SLIDE-03**. The instruction asks for the maximum window average multiplied by 100. The old reference returned the sum. In the original case, the best window sums to 8 and K equals 2, so the correct result is 400. Version 2.1 makes the input range and truncation explicit, fixes the completion, and tests results 550 and 433 on two new inputs. This is the only changed instruction–completion pair in development.

**CMPFEM3FOMAF0RSUM2012** always returns zero. Filtering for even values and tripling them leaves even values, all of which the subsequent odd filter removes. The cases verify this behavior but cannot rule out a constant-zero solution. Two cases also give limited coverage on other tasks. Use development for diagnosis and selection, then compare models on the final test.

Regeneration checks all cases and verifies disjoint IDs, families, normalized prompts, and normalized bodies across training and development. It then compares the 50 final references with the updated development split. [Development summary and source hashes](../dati/preparazione/sviluppo-v2.1/riepilogo.json)

```bash
LC_ALL=C.UTF-8 python dati/preparazione/aggiorna_sviluppo.py --out-dir /tmp/miniple-sviluppo-v2.1
(cd /tmp/miniple-sviluppo-v2.1 && sha256sum -c "$OLDPWD/dati/preparazione/sviluppo-v2.1/SHA256SUMS")
```

## COBOL final test v2

The frozen test has **50 tasks and 529 hidden cases**. The 31 new tasks cover scheduling, capacity allocation, text analysis, FIFO processing, obstacle paths, and simulation. The first 19 retain the original prompts, references, and cases. [V1 manifest](../dati/test-finale/v1/manifest-v1.json)

| File | Purpose |
|---|---|
| [Prompts](../dati/test-finale/v2/prompt.jsonl) | Model inputs after checkpoint selection. |
| [References](../dati/test-finale/v2/riferimenti.jsonl) and [hidden cases](../dati/test-finale/v2/casi-nascosti.jsonl) | Solutions and expected results for the scorer. |
| [Frozen rubric](../dati/test-finale/v2/rubrica.json) | Scoring rules recorded when the test was frozen. See the English reference below. |
| [Reference verification](../dati/test-finale/v2/verifica-riferimenti.json) | Outcomes per task, token counts, and three checks on deliberately incorrect solutions. |
| [Overlap checks](../dati/test-finale/v2/confronto-con-corpus.json) and [review](../dati/test-finale/v2/revisione-sovrapposizioni.json) | Comparisons with training v2, development v2, the source corpus, COBOLEval, and other final tasks. |
| [V2 manifest](../dati/test-finale/v2/manifest-v2.json) | Hashes of the frozen files and their regeneration inputs. |

All 50 references compile in fixed format with GnuCOBOL 3.2.0 and runtime checks. They pass all 529 cases, with 8 to 12 cases per task and expected values from Python oracles independent of the COBOL code. The longest prompt and reference use 891 serialized tokens. The negative controls catch an incorrect output, an incorrect signature, and a sliding-window boundary error.

Automated comparison found no matches with training v2, development v2, the source corpus, or other final tasks. Manual review replaced a candidate on trapped rainwater because training already covered it. The review ledger explains the four lexical matches with COBOLEval, which involve different operations.

### Scoring rubric

Use one raw generation per task and the same chat template, greedy decoding, stop, token cap, and scoring environment for all models.

| Metric or check | Rule |
|---|---|
| Functional Pass@1 | The completion can be assembled and compiled, and all hidden cases execute successfully and return the exact expected integer. Missing output, errors, and timeouts count as failures. Score out of 50. |
| `suffix_only` | A fixed-format COBOL completion with no Markdown, prose outside code, or repeated sections from the skeleton. |
| `procedure_signature` | Exactly one `PROCEDURE DIVISION USING LINKED-ITEMS.` with that signature before reordering. |
| `return_instruction` | A `GOBACK` instruction in the procedure body, outside comments and literals. |
| `end_program_id` | The last effective statement is `END PROGRAM` followed by the prompt's program ID and a period. |

Score instruction checks on the raw completion. Assembly reorders sections while preserving the original signature. Report the count of prompts passing all checks out of 50, and the count of individual checks passed out of 200. One solved task accounts for 2 percentage points of Pass@1. Report the paired change in points and the tasks gained and lost. [Frozen rubric](../dati/test-finale/v2/rubrica.json)

The regeneration command also runs overlap comparisons and requires a review entry for each flagged match. Use `cobc`, `tokenizers`, and an unused output directory.

~~~bash
LC_ALL=C python dati/test-finale/esporta_v2.py --out-dir /tmp/miniple-test-finale-v2
(cd /tmp/miniple-test-finale-v2 && sha256sum -c "$OLDPWD/dati/test-finale/v2/SHA256SUMS")
~~~

## Provenance

- The course submodule pins MiniPLE at revision [99aa2da](https://github.com/spindro/miniple-challenge/tree/99aa2da1d91f8873be886a2662cdc4d8d21f2547).
- `final_l3_mix.pt` is from [release v1.1.0](https://github.com/spindro/miniple-challenge/releases/tag/v1.1.0). SHA-256 `957249a427b31e4237063cdc70d789551da6971c3da106a27a8c623d043a7898`.
- The source dataset and generators were copied from the audited Qwen-COBOL working directory, based on commit `e0e639df039e83b760f1c24f7c3903ba76b1efa3`. The snapshot includes local generator revisions and caches. The source JSONL has SHA-256 `3b493c51cade24b8e9940d1bd5b939ef237be0f13156a051b38e313f0007d634`.
- COBOLEval is vendored at revision [0bb96c3](https://github.com/BloopAI/COBOLEval/tree/0bb96c3114bb2bb28e221e9d6000614781f8609d).

## Rerun the checks

Install GnuCOBOL and activate the MiniPLE Python environment before running these commands.

```bash
LC_ALL=C python3 verifiche-preliminari/verifica_preliminare.py dati/qwen-cobol/out/sft_coboleval.jsonl
python verifiche-preliminari/verifica_accumulo.py miniple-challenge
(cd miniple-challenge && python3 scripts/verify_artifacts.py --checkpoints 50b)
```

## V3 training expansion

V3 is a separate export at `dati/preparazione/v3/`. It expands the range of
operations available for training. A deterministic catalog in
`dati/preparazione/specifiche_v3.py` combines seven kinds of exercises,
including conditional arithmetic, transformations of fixed-width text,
matching across two tables, and window and stateful sequence calculations.
Related exercises use the same family ID.

The exporter starts from training V2. In its 16 largest families it retains
one representative for each matching pair of linkage declarations and
normalized completion. It also retains a corrected general binary search in
place of two references that could repeat the same iteration after a match.
The export ledger records each decision by task ID.

For the new and corrected references, Python computes expected outputs and the
repository scorer compiles each program in fixed format with GnuCOBOL runtime
checks. Each input runs in a separate sandboxed process. The exporter excludes
repeated bodies, candidates that its fixtures cannot distinguish, constant
fixture outputs, and candidates meeting its similarity thresholds against
development V2.1 or final test V2. Similarity screening is based on normalized
text and COBOL token groups. `casi.jsonl` contains training fixtures and
`registro.jsonl` identifies candidates and outcomes. `riepilogo.json` records
the actual counts, compiler version, tokenizer hash and source hashes.

With Python 3.12, `tokenizers`, GnuCOBOL 3.2, Bubblewrap and util-linux, use an
unused directory to rebuild the export.

```bash
python dati/preparazione/genera_v3.py --out replications/v3 --workers 4
(cd dati/preparazione/v3 && sha256sum -c SHA256SUMS)
cmp dati/preparazione/v3/train.jsonl replications/v3/train.jsonl
```

### Expanded V3.1 export

V3.1 keeps the retained rows and cases from V3 and adds keyed records, interval
sets, calendar rules, invoices and tariffs, buffers, subsequences, text runs,
inventory transfers and grid regions. The additional catalog is in
`dati/preparazione/specifiche_v3_estese.py`. The export limit is 3,000 rows.
When there are more candidates, the exporter takes one row per family per round
to give each family representation before taking additional variants.

To reproduce the expanded export, use the checked first-lot V3 export and the
same GnuCOBOL version. A reused reference must match both the complete JSONL
row and its independent cases. New cases run as fresh processes with individual
timeouts inside an isolated sandbox for each reference.

```bash
python dati/preparazione/genera_v3.py --out replications/v3.1 --expanded \
  --reuse-verified dati/preparazione/v3 --target-rows 3000 --batch-runtime --workers 4
(cd dati/preparazione/v3.1 && sha256sum -c SHA256SUMS)
cmp dati/preparazione/v3.1/train.jsonl replications/v3.1/train.jsonl
```

All exports share the original JSONL schema and MiniPLE tokenizer. To select the
expanded export, pass `--train-dir dati/preparazione/v3.1` to
`scripts/train_sft.py` or `--dataset v3.1` to `scripts/modal_app.py::train`.
Both entry points default to V2. The run configuration records the hash of the
selected training file.

### Training with V3.1.1

The [V3.1.1 export](../dati/preparazione/v3.1.1/) is retained for reproduction. The V3.3 runs used [V3.3](#training-with-v33).
It fixes eight numeric overflows in V3.1 and adds 42 targeted cases.
The [audit](../replications/audit-v31/README.md) includes the reproduction
steps and separate stress checks. The trainer reads only the training pairs
for SFT. The development and final test exports remain frozen.

From the repository root with an authenticated Modal CLI, run the following
commands. The last command starts a paid A10G run from the official base
checkpoint with a fresh optimizer. Use a unique run name if the output
already exists on the volume.

```bash
git submodule update --init --recursive
(cd dati/preparazione/v3.1.1 && sha256sum -c SHA256SUMS)
modal run scripts/modal_app.py::fetch_weights
modal run scripts/modal_app.py::pilot --steps 0 --one-pass --dataset v3.1.1 --arm famiglie --seed 1337 --name famiglie-v311-one-pass
```

With `--one-pass`, the scheduler shuffles the families each round and draws
one unused example per family that still has rows. All 3,000 task IDs appear
exactly once in `ordine.txt`. A full pass processes 1,970,603 input
positions and 864,139 assistant targets in 188 optimizer steps. Compared
with the V2 run, the dataset, sampling procedure and token budget differ.
`--steps 0` without `--one-pass` requests the original fixed budget.

For a local run, pass `--one-pass --train-dir dati/preparazione/v3.1.1`
to `scripts/train_sft.py`. Record the revision, command, seed, checksums,
token counts, GPU time and outcome in the [run log](RUN_LOG.md). Any
subsequent final-test results must disclose the previous use of that test.

### Training with V3.2

[V3.2](../dati/preparazione/v3.2/) extends V3.1.1 by 500 training rows in 125 families. The original 3,000 rows are copied byte for byte. Each new family has four variants, and each pair of variants has at least one shared test input with different expected results. The allocations below follow the curriculum gaps identified in the data review.

| New area | Rows | Families |
| --- | ---: | ---: |
| Parsing with state | 84 | 21 |
| Event simulation and stopping rules | 80 | 20 |
| Fixed-point calculations | 80 | 20 |
| Search, sorting, and two pointers | 72 | 18 |
| Dynamic programming and greedy allocation | 64 | 16 |
| Stacks and queues | 60 | 15 |
| Grid paths and propagation | 44 | 11 |
| Circular intervals | 16 | 4 |

The generator checks new prompts and code against the frozen evaluation splits, verifies the length limits, and compiles and tests each new reference with independent Python fixtures. The local validation
ran GnuCOBOL 3.2 directly with per-case timeouts after Bubblewrap's namespace
quota was exhausted. See the [catalog](../dati/preparazione/specifiche_v32.py), [generation script](../dati/preparazione/genera_v32.py), and [summary with token totals](../dati/preparazione/v3.2/riepilogo.json). The difficulty percentages in the original proposal were planning estimates. The export validates behavioral diversity within each family and does not assign empirical difficulty ratings.

Run the following command on a host with GnuCOBOL and the project's sandbox tools to reproduce the export in a new directory.

```bash
python dati/preparazione/genera_v32.py --out replications/v3.2 --workers 4
(cd dati/preparazione/v3.2 && sha256sum -c SHA256SUMS)
cmp dati/preparazione/v3.2/train.jsonl replications/v3.2/train.jsonl
```

### Training with V3.2.1

[V3.2.1](../dati/preparazione/v3.2.1/) is the frozen parent of [V3.3](#training-with-v33). It widens COBOL numeric fields in 11 inherited exercises. Four of those also need wider result fields in their prompt. The other 3,489 rows, family assignments, training order for a given seed and token counts are unchanged. V3.2 and both evaluation splits remain frozen.

The [regression cases](../dati/preparazione/casi-overflow-v321.jsonl) cover absolute differences, sums of pairs, container areas and trapped water. The original programs failed 26 of 176 cases. The revised programs passed all 176. This brings the [exported checks](../dati/preparazione/v3.2.1/riepilogo.json) to 44,204 cases for 2,355 programs, including 44,028 cases reused from V3.2. The remaining 1,145 inherited rows have no fixtures in this export. The local replay used GnuCOBOL 3.2 with runtime checks and process limits because the Bubblewrap namespace quota was still exhausted.

#### Reproduce V3.2.1

To reproduce the corrections on a host with GnuCOBOL 3.2 and Bubblewrap, run the [generator](../dati/preparazione/genera_v321.py) from the repository root.

```bash
python dati/preparazione/genera_v321.py --out replications/v3.2.1
(cd dati/preparazione/v3.2.1 && sha256sum -c SHA256SUMS)
cmp dati/preparazione/v3.2.1/SHA256SUMS replications/v3.2.1/SHA256SUMS
```

The 500 rows added in V3.2 account for 14.3% of all rows and approximately
24.3% of assistant targets. They raise the number of fixed-point outputs from
14 to 94.

### Training with V3.3

[Training V3.3](../dati/preparazione/v3.3/) keeps 3,500 examples and changes the mix within that budget. Development V2.1, Final V2 and all earlier exports remain frozen. The models trained on it do not improve Pass@1. [V3.3 report](REPORT_V33.md)

| Measure | V3.2.1 | V3.3 |
|---|---:|---:|
| Families | 1,247 | 1,274 |
| Families above five examples | 25 | 17 |
| Largest family | 34 | 10 |
| Text results | 370 | 426 |
| References with exported tests | 2,355 | 2,476 |
| Input positions per epoch | 2,442,583 | 2,444,186 |
| Assistant targets per epoch | 1,142,159 | 1,143,416 |

#### How the 108 replacements were chosen

We reviewed families with more than five rows. Within each family, we grouped matching field layouts and reference bodies after normalizing spacing and program IDs. We retired 74 repetitions, merged four example-specific binary searches into a general search, and replaced 34 normalization variants with one corrected task. The [ledger](../dati/preparazione/v3.3/registro.jsonl) maps retired IDs to representatives. This is a selective reduction. The 17 larger families retain different interfaces or implementations. The procedure does not detect every semantic duplicate.

The old normalization answers initialized the extrema with a literal taken from the example. For each of the 34 programs we tested an ascending sequence of the specified length starting 100 above that literal. All 34 gave wrong answers. The corrected program initializes the bounds from the first input when present. It passed 114 cases including those 34 regressions, empty and constant arrays, mixed signs and extreme values.

The [new catalog](../dati/preparazione/specifiche_v33.py) adds 27 families of four. Each family shares a layout and varies the rule. For each pair of variants at least one shared input produces different expected results. Each new reference has a distinct normalized body. The generator screens new and consolidated rows against development and final-test prompts and solutions.

| New exercises | Families | Rows |
|---|---:|---:|
| Character filters | 6 | 24 |
| Comparing two strings by position | 4 | 16 |
| Processing delimited sections | 4 | 16 |
| Encoding runs of equal characters | 4 | 16 |
| Lower and upper median, twice the median and central gap | 9 | 36 |
| Total | 27 | 108 |

The [text audit](TEXT_AUDIT.md) explains the focus on alphanumeric output. Removing 16 redundant capitalization rows accounts for the difference between 72 additions and 56 net new text tasks. These allocations are project choices. Their effect on model performance remains unmeasured.

#### Labels and checks

Each family has one domain. For 69 families with mixed labels, the generator prefers a substantive domain over `mirror` or `idiom`, then chooses the most frequent label and breaks ties alphabetically. Rows whose label changed keep `source_domain`. Each row also has a `logic_category`. The [summary](../dati/preparazione/v3.3/riepilogo.json) reports counts for all 15 categories. The generator uses known algorithms first, then classifies the reference by loop structure and branching. These are heuristic descriptions of the implementation. The trainer reads only the messages, task and family IDs and token counts.

The [generator](../dati/preparazione/genera_v33.py) pools earlier fixtures, including [cases reconstructed from inherited examples and additional edge cases](../dati/preparazione/casi-ereditati-v33.jsonl), by input and rejects conflicting expectations. It checks for at least eight distinct inputs and two distinct expected outputs per new or consolidated reference.

GnuCOBOL 3.2 passed all 2,719 cases on the 108 new and 20 consolidated references. We ran these team-authored programs locally with runtime checks, timeouts and process limits because the Bubblewrap namespace quota was exhausted. The committed generator retains the standard sandbox. The export also reuses 44,093 checks on 2,348 unchanged programs, for **46,812 cases across 2,476 references**. The other 1,024 inherited rows lack exported fixtures. These counts describe the reference programs, not the models. [Model results](REPORT_V33.md#results)

<a id="launch-the-next-run"></a>

#### Train on V3.3

The team's V3.3 runs are finished. They follow the [V3.3 replication guide](REPLICATE_V33.md), which trains three seeds and uses development v2.2 and final test V3. The commands below show a single run in random order (`--arm righe`). The first V3.3 runs used `--arm famiglie`, which puts most short exercises early and gives a lower development score. [Why](REPORT_V33.md#the-order-of-the-exercises)

Start from an up-to-date checkout of `main`. From the repository root, initialize the course submodule and verify the project, including V3.3 checksums, family labels and token totals.

```bash
git submodule update --init --recursive
python scripts/verifica_progetto.py
```

Sign in to the team's intended Modal workspace and use the same volume for the base weights, training, and evaluation. The launcher defaults to `miniple-cobol`. If you select a different volume, set `MINIPLE_MODAL_VOLUME` before running any Modal commands. Follow the [Modal setup and checkpoint instructions](REPLICATE.md#1-install-the-tools) through step 5.

Use a fresh run name. This command starts the paid A10G run from the official MiniPLE 50B checkpoint with a fresh optimizer.

```bash
modal run scripts/modal_app.py::pilot --steps 0 --one-pass --dataset v3.3 --arm righe --seed 1337 --name random-v33-one-pass
```

The scheduler shuffles the 3,500 examples and visits each one once. The plan totals 2,444,186 input positions and 1,143,416 assistant targets. The trainer checks the dataset and base checkpoint hashes. Look for `config.json`, `ordine.txt`, `metrics.jsonl`, and `result.json` under `runs/random-v33-one-pass/` on the selected Modal volume. Use `ordine.txt` to confirm exposure and `result.json` to identify the selected checkpoint.

For a Linux GPU with the official checkpoint installed locally, follow the [experiment setup](EXPERIMENT.md#2-run-a-gpu-pilot) and use the same dataset and schedule.

```bash
python scripts/train_sft.py --device cuda --train-dir dati/preparazione/v3.3 --one-pass --arm righe --seed 1337 --out replications/random-v33-one-pass
```

#### Evaluate the selected checkpoint

On Modal, pass the run folder to the development evaluator and the same run name to the retention evaluator. Use your actual run name if you changed it at launch.

```bash
modal run scripts/modal_app.py::dev_eval --checkpoint runs/random-v33-one-pass --name random-v33-one-pass
modal run scripts/modal_app.py::retention --names random-v33-one-pass
```

These commands score the selected checkpoint on development v2.1 and v2.2 and measure course validation loss, HellaSwag, PIQA, ARC-Easy, and ARC-Challenge. Compare retention with the archived [base validation loss](../runs/finale/base-ce.json) and [base benchmark scores](../runs/finale/base-benchmark.json) using the same evaluator settings. For a local run, use the [local evaluation commands](EXPERIMENT.md#5-measure-general-capability-retention) with the V3.3 run folder.

Record the actual configuration, token totals, GPU time, and results in the [V3.3 run log](RUN_LOG_V33.md). Relative to the published V2 runs, the corpus, sampling schedule, and token budget differ. V3.2 priorities were informed by the team's previous analysis of Final V2. Final test V3 has also been used. Report any further evaluation on either test as a follow-up on an examined benchmark.

#### Reproduce V3.3

On Linux with GnuCOBOL 3.2, Bubblewrap, the course submodule and the Python dependencies installed, choose a fresh output directory and compare the manifests.

```bash
python dati/preparazione/genera_v33.py --out replications/v3.3
(cd dati/preparazione/v3.3 && sha256sum -c SHA256SUMS)
cmp dati/preparazione/v3.3/SHA256SUMS replications/v3.3/SHA256SUMS
```
