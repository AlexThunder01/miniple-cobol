# MiniPLE COBOL · Track E: what we did, results, and why

8 December 2026, follow-up added on 23 December 2026 · MiniPLE COBOL team

This report covers the V2 experiment and summarizes the [V3.3 follow-up](#follow-up-training-v33), which has its own [detailed report](REPORT_V33.md). The V2 numbers have not changed since 8 December. [Related work](RELATED_WORK.md)

## Summary

Full-weight supervised fine-tuning (SFT) of the 146.5M-parameter MiniPLE 50B checkpoint taught the model the GnuCOBOL completion format, but it solved none of the 50 unseen final-test tasks. The hypothesis that SFT improves Pass@1 is therefore not supported.

- **What we ran:** a base-model control, a main SFT arm with uniform family sampling, and an ablation with uniform row sampling. Each SFT arm used the same input-token cap (about 1.65M positions, roughly two passes by volume). The base control received zero SFT updates. The main arm was repeated with three seeds.
- **Format learned:** on the final test, base 0/50 programs compile; SFT 32/50 (family) and 27/50 (row). Prompts meeting all 4 instruction checks go from 0/50 to 46/50 and 42/50.
- **Correctness not learned:** final-test Pass@1 is 0/50 for all three models. Development Pass@1 is 32/260 for the main arm, but 26 of those 32 come from one family of near-identical tasks.
- **Sampling ablation:** family sampling beats row sampling on development (Pass@1 32 vs 10; compiled 220 vs 151). The gap in real correctness is small once the dominant family is removed.
- **Retention:** course validation CE rises from 2.80 to 3.29 (family) and 3.19 (row). It rises steadily during SFT in every run. The four multiple-choice benchmarks move by at most 3.6 percentage points in either direction.
- **Cost:** about 5 A10G GPU-hours and $7.35 on Modal for the V2 experiment, including failed and superseded runs. The follow-up cost about $20 more.
- **Follow-up (V3.3):** we trained on 3,500 more varied exercises and wrote a new final test of 100 tasks. All five models solve 0 of 100, so more varied data did not improve Pass@1 either.

## Research question and hypothesis

We asked whether SFT on verified instruction-completion pairs makes MiniPLE 50B complete unseen GnuCOBOL subprograms correctly on the first attempt.

- **Track:** E, instruction tuning of the 50B checkpoint. The brief allows "a carefully defined task domain". We chose COBOL subprogram completion because every answer can be checked automatically by compiling it and running hidden test cases, with no model judge.
- **Primary hypothesis:** SFT raises final-test Pass@1 over the unmodified base model, by teaching the required format and producing programs that run correctly.
- **Secondary hypothesis:** sampling families uniformly (then a row inside the family) generalizes better than sampling rows uniformly. Some families have many near-identical rows, and row sampling would over-train on them.
- **Primary metric:** Pass@1, the share of the 50 final tasks whose single greedy answer compiles and passes all hidden cases. One task equals 2 percentage points. We report the paired difference, plus tasks gained and lost.
- **Secondary metrics:** instruction adherence at prompt level (out of 50) and instruction level (out of 200), compilation rate, development assistant-token CE, course validation CE and the four course benchmarks for retention.

## Model and data

### Project contributions and sources

Alessandro Catania brought an existing resource from his earlier Qwen-COBOL fine-tuning project. It comprised 4,804 synthetic GnuCOBOL instruction–completion pairs, their generators, and tools for compiling, running and screening the examples. This gave the team a working corpus and experience with the dialect at the start of Track E. The repository preserves the source snapshot, including the generator revisions and caches used to reproduce it. [Original corpus and tools](../dati/qwen-cobol/README.md) · [Snapshot revision and checksum](DATA.md#provenance)

For MiniPLE, we checked what those examples actually tested. For instance, one group of reference programs computed variance using an integer mean. On inputs 0, 1, 0, 1, 0, 1 they returned 50 for population variance times 100, although the expected answer is 25. We corrected the references, added independent test cases, and kept related exercise variants together when constructing the training and development splits. We also prepared a separate 50-task final test and froze it before training. [Data audit and corrections](DATA.md#pre-training-audit-of-v1) · [Final-test manifest](../dati/test-finale/v2/manifest-v2.json)

The course supplied the pretrained MiniPLE weights, tokenizer, and four retention benchmarks. For Track E we implemented response-only supervised fine-tuning for MiniPLE, trained with two example-sampling strategies, and scored the generated programs against hidden cases. The control was the original MiniPLE checkpoint. Every COBOL score in the comparison comes from that checkpoint or one of its MiniPLE fine-tunes. [Training and evaluation record](RUN_LOG.md)

### Model

- MiniPLE, 146,496,016 parameters: 18 layers, width 640, 8 query and 2 KV heads, mixed global and local attention, per-layer embeddings, tied input and output embeddings, vocabulary 32,768, context 2,048.
- Starting point: the official 50B checkpoint `final_l3_mix.pt` (SHA-256 `957249a4…7898`), pretrained on about 50 billion tokens. It never saw the chat markers before SFT.
- No added parameters (no adapters, no extra heads), so the model stays at exactly the reference size, inside the ±10% band.

### Training and development data

The tasks and solutions were written by Claude in COBOLEval format: a skeleton with `LINKAGE SECTION` and a docstring, and a completion with working storage, `PROCEDURE DIVISION USING LINKED-ITEMS.`, `GOBACK` and `END PROGRAM`. Every program was compiled with GnuCOBOL and screened against COBOLEval.

| Stage | What happened | Result |
| --- | --- | --- |
| Source corpus | 4,804 rows, grouped into 699 families (variants, identical bodies, same template) | Family-disjoint split v1: 4,100 train, 704 dev |
| Audit of v1 | Found 411 broken descriptions, 1,843 examples with missing arguments, and wrong references for ranking (90), variance (60) and top-k (18) | All fixed in v2 |
| v2 | Fixed the above, then collapsed 2,533 train rows that repeated the same family, interface, instruction and code | **Train v2: 1,567 examples, 594 families, 824,876 input positions, 350,416 assistant targets** |
| Dev v2.1 | Added an independent second case to the 227 single-case tasks, fixed one wrong reference (HA-SLIDE-03) | **Dev: 260 examples, 105 families, 920 functional cases** |

Collapsing duplicates mattered: two domains (compound pipelines and records) held 80.1% of assistant targets in v1 and 24.2% in v2.

### Corpus sources and composition

The MiniPLE training and development examples come from one frozen export of the Qwen-COBOL project. All 4,804 original rows carry the source label `claude_authored_coboleval`. Claude authored the exercises and reference code, and the project builders generated related variants. COBOLEval supplied the task format and a benchmark for overlap screening. Each example is one English instruction with a fixed-format GnuCOBOL skeleton and one reference completion. This corpus covers short, self-contained subprograms. Production applications with copybooks, embedded SQL or CICS fall outside its scope. [Source snapshot and builders](../dati/qwen-cobol/README.md) · [Data audit](DATA.md)

The original export covers 55 domain labels. Training retains 52 after splitting by family and collapsing equivalent examples. The five largest training domains by example count are shown below. The two percentage columns use different denominators because the reference completions vary in length. [All training and development domains (CSV)](risultati/domain-composition.csv)

| Training domain | Examples | Share of examples | Share of assistant targets |
| --- | ---: | ---: | ---: |
| string | 219 | 14.0% | 20.8% |
| list | 149 | 9.5% | 8.4% |
| record | 115 | 7.3% | 9.3% |
| decimal.conversion | 100 | 6.4% | 2.1% |
| math | 96 | 6.1% | 5.7% |
| Other 47 domains | 888 | 56.7% | 53.7% |

A training example has a median of **501 input positions** and **183 supervised assistant targets**. Over one pass, the loss mask covers 350,416 of 824,876 target positions (42.5%). These counts use the frozen MiniPLE tokenizer and the one-position shift for next-token prediction. The longest training sequence occupies 1,294 tokens including its boundary tokens, within the 2,048-token context. Training-run exposure counts include repeated draws and are reported separately under Method.

Development contains 260 exercises across 105 held-out families and 31 domain labels, with 138,944 input positions, 58,890 assistant targets and 920 executable cases. A domain such as string processing can occur in both splits. Related variants sharing a family stay together. The final set was authored separately and has its own descriptive labels, one per exercise. Its 529 cases test 50 generated programs.

### Final test

- 50 tasks with 529 hidden cases (8 to 12 per task). 19 come from v1, and 31 new ones cover scheduling, capacity allocation, text analysis, FIFO processing, obstacle paths and simulation.
- Expected values come from Python oracles written independently of the COBOL references. All 50 references compile and pass all cases.
- Automated overlap checks against training, development, the source corpus and COBOLEval found no matches. Manual review replaced one candidate (trapped rainwater) that training already covered.

## Method

The two SFT arms share everything except how training examples are sampled. The control is the base checkpoint with zero updates.

### SFT pipeline

1. **Chat template:** `BOS, user_start, instruction, user_end, assistant_start, completion, assistant_end`, using the special tokens already in the course tokenizer. A message that contains a role token is rejected.
2. **Loss mask:** next-token cross-entropy only on the completion and the final `assistant_end`. The prompt is context, not a target.
3. **No padding:** each sequence is processed at its own length (microbatch 1). Gradients are accumulated over up to 16 sequences per update, each weighted by its number of assistant targets, so an update equals one token-weighted mean over the batch.
4. **Optimizer:** fresh AdamW, peak learning rate 5e-5, 5% linear warmup, cosine decay to 5e-6, weight decay 0.01 on all parameters, gradient clipping at 1.0. BF16 autocast, FlashAttention, full-vocabulary loss.
5. **Budget:** 1,649,752 non-padding input positions per arm, about two passes over training v2 by volume. Sampling is with replacement and stops before the first sequence that would exceed the cap.
6. **Checkpoint selection:** development CE on all 260 examples at step 0 and at the first update reaching 25, 50, 75 and 100% of the budget. Each check saves a checkpoint, and we select the lowest development CE after at least one update.

### Conditions

| Condition | Sampling | Updates | Sequences (distinct) | Families seen | Input positions | Assistant targets |
| --- | --- | --- | --- | --- | --- | --- |
| Control | none (base 50B, zero updates) | 0 | 0 | 0 | 0 | 0 |
| Main, seed 1337 | uniform family, then uniform row | 192 | 3,059 (964) | 592 | 1,648,930 | 730,125 |
| Ablation, seed 1337 | uniform row | 195 | 3,119 (1,375) | 551 | 1,649,593 | 705,035 |
| Main, seed 1338 | uniform family | 195 | 3,118 (961) | 586 | 1,648,565 | 709,841 |
| Main, seed 1339 | uniform family | 193 | 3,082 (992) | 592 | 1,649,646 | 723,017 |

The two seed-1337 arms differ by 663 input positions (0.040%), inside the planned 0.1% tolerance. Family sampling sees fewer distinct examples but almost every family. Row sampling sees more distinct examples but skips 43 families, and it repeats the large families more.

### Hardware

All GPU work ran on the approved Modal A10G (24 GB, Ampere). Peak allocated memory was 4.3 GB and training throughput about 7,000 input positions per second, so a full arm took about 5 minutes.

## Evaluation protocol

Every model gets the same prompts, template and decoding, and is scored by compiling and running its program. The final test ran once, after selection.

### Generation

- Greedy decoding, one answer per prompt, stop at the first `assistant_end`, at most 1,024 new tokens.
- The base model uses the same chat template, zero-shot. A few-shot variant (1 to 4 hand-written anchor programs) was added and checked on 20 development prompts only.
- On GPU the model runs in BF16 with a KV cache. The generator checks for the stop every 32 tokens; on 20 prompts this gave completions identical to the earlier full-length generator.

### Scoring

1. **Instruction checks on the raw answer**, 4 per prompt: completion only (fixed-format COBOL, no Markdown, no repeated skeleton sections); exactly one `PROCEDURE DIVISION USING LINKED-ITEMS.`; a `GOBACK` outside comments and literals; and a final `END PROGRAM <id>.`. Comments and string literals are ignored when matching.
2. **Assembly:** the answer is inserted into the frozen skeleton (sections reordered, signature preserved).
3. **Compile and run:** GnuCOBOL 3.2 in fixed format with runtime checks, inside a Bubblewrap sandbox with no network and CPU, memory, file and process limits. A generated caller runs each hidden case in a fresh process with a timeout.
4. **Pass@1:** a task passes only if it compiles and every case returns exactly the expected value.

The scorer accepts all 260 development references (920 cases) and all 50 final references (529 cases), and rejects deliberately wrong results, wrong signatures and a `GOBACK` hidden in a literal.

### Retention

- Course validation CE: full-vocabulary next-token CE on the first 262,144 frozen validation targets, using the course evaluator unchanged.
- The four course benchmarks, zero-shot, full sets, no `--limit`: HellaSwag `acc_norm`, PIQA `acc`, ARC-Easy `acc`, ARC-Challenge `acc_norm`.

### Test discipline

- Development data was used for checkpoint selection and diagnosis only.
- The final test files were last changed on 2026-12-01, before any training. The generator only reads the prompts; hidden cases and references are read only by the scorer.
- The final test ran once, on 2026-12-08, after selection, with the same generator and scorer for all three models. Nothing was changed afterwards to improve its numbers.

## Results: training and development CE

Training was stable in every run, and development CE dropped from 1.905 to 0.25–0.27 at the selected checkpoints.

![Development CE during SFT](grafici/1-sft-curves.png)

*Source: `runs/<run>/metrics.jsonl` · 4 training runs, 16 scheduled checks.*

- **Selection:** all three family seeds select the 75% checkpoint (steps 144, 148, 145); row sampling selects the 50% checkpoint (step 98). In the last quarter, dev CE rises slightly while training CE keeps falling: the first sign of overfitting on the second pass.
- **Seeds:** selected dev CE over the three family seeds has mean 0.255, sample standard deviation 0.012, range 0.246 to 0.268.
- **Arms:** at its selected checkpoint, family sampling (0.246) is ahead of row sampling (0.272). Row sampling starts lower at 25% (0.319 vs 0.348) and then stalls.
- **Training CE** (10-update mean) falls from about 2.0 to below 0.1 for all four runs, with overlapping curves. Loss and gradients stayed finite; the gradient norm before clipping fell from about 15 to 1–2.

Figure files with both curves: `docs/grafici/1-sft-curves.png` (data in the matching CSV).

## Results: development Pass@1

On development, family sampling solves 28–32 of 260 tasks against 10 for row sampling and 0 for the base model, but most of those passes come from one family of near-identical tasks.

![Development Pass@1, compilation and prompt adherence by sampling method and seed](grafici/2-dev-results.png)

*Of the 32 tasks solved by the main run (seed 1337), 26 belong to the same decimal-addition family. The table breaks down the remaining passes.*

| Model | Pass@1 (of 260) | of which F-DEC-ADD-001 | Other passes | Compiles | All 4 checks | Families with a pass (of 105) | Mean family pass rate |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Base 50B, zero-shot | 0 | 0 | 0 | 0 | 0 | 0 | 0.0% |
| Family, seed 1337 | 32 (12.3%) | 26 | 6 | 220 | 250 | 7 | 5.2% |
| Family, seed 1338 | 32 (12.3%) | 26 | 6 | 213 | 241 | 6 | 5.2% |
| Family, seed 1339 | 28 (10.8%) | 25 | 3 | 212 | 233 | 4 | 3.8% |
| Row, seed 1337 | 10 (3.8%) | 7 | 3 | 151 | 189 | 4 | 3.1% |

- **Base model:** zero-shot it never produces the format. It echoes the instruction and repeats tokens until the 1,024 limit, so no answer can even be inserted into the template. Few-shot variants (1, 2 and 3 examples) on 20 prompts also scored 0: the model repeats comment lines or `END-IF` until the limit.
- **The family effect:** family F-DEC-ADD-001 holds 26 near-identical decimal-addition tasks, 10% of development. Family sampling solves almost all of them in every seed. Outside it, the main arm solves 6 of 234 tasks (2.6%).
- **Seeds:** mean Pass@1 over the three family seeds is 30.7/260 (11.8%), standard deviation 2.3 tasks. 26 tasks pass in all three seeds (25 DEC-ADD tasks and PRESSURE), and 39 pass in at least one. Outside DEC-ADD, which tasks pass changes a lot from seed to seed.
- **Ablation:** compared with family seed 1337, row sampling gains 3 tasks and loses 25. 19 of the 22-task gap is the DEC-ADD family. The clear, robust advantage of family sampling is in format and compilation (212–220 compile vs 151), not in correctness.
- **Failure types (family, seed 1337):** 32 pass, 188 compile but fail at least one case, 38 compile errors, 2 cannot be assembled. By case: 81 pass, 603 wrong values, 55 runtime errors. Typical semantic errors: `AVERAGE-TWO` computes `L-A * L-B` instead of `(L-A + L-B) / 2`; `BMI` divides by height instead of height squared.

## Results: frozen final test

No model solves any of the 50 unseen tasks, so the paired Pass@1 difference is 0 points for both arms, with no tasks gained or lost. SFT does change behavior: most answers now have the right form and compile.

![Final-test Pass@1, compilation, prompt-level and instruction-level adherence](grafici/3-final-test.png)

*Original final evaluation. Each of the 50 prompts has four instruction checks, giving 200 individual checks. The diagnostic replay is documented below.*

| Model | Pass@1 (of 50) | Compiles (of 50) | Prompts with all 4 checks | Instruction checks (of 200) | Stopped at `assistant_end` | Hidden cases passed (of 529) |
| --- | --- | --- | --- | --- | --- | --- |
| Base 50B | 0 | 0 | 0 | 0 | 0 | 0 |
| Family sampling (step-144) | 0 | 32 | 46 | 195 | 49 | 70 |
| Row sampling (step-98) | 0 | 27 | 42 | 185 | 46 | 79 |

- **Outcomes:** family sampling has 32 programs that compile and fail at least one case and 18 that do not compile. Row sampling has 27 that compile and fail, 22 that do not compile, and 1 that cannot be assembled.
- **Scorer replication:** the published row-sampling run scored 185/200 instruction checks. A Linux replay of the archived responses with the original scorer gave 186/200 because compiler warnings pushed the syntax error for `FNL-LEVEL-DEBOUNCE` past the 500-character diagnostic excerpt. The maintained scorer checks the longer bounded diagnostic before shortening it for display. Its replay gave 183/200 instruction checks and 40/50 prompts with all four checks for row sampling. It detected two additional syntax errors. Compilation and functional results matched the original for all three models. See the [run log](RUN_LOG.md#cpu-replay-of-the-archived-final-test) for details.
- **Hidden cases passed** is a secondary count, not a planned metric. Cases only run for programs that compile, and a trivial program can match some expected values by chance, so it does not show partial correctness and does not rank the two arms.
- **Consistency with development:** outside the DEC-ADD family the main arm solved only 2.6% of development tasks, so a near-zero result on 50 new and harder tasks is what development predicted. The final test has no large family of near-copies to inflate the score.

## Results: retention

SFT clearly costs general language modelling: course validation CE rises from 2.80 to 3.29 (family) and 3.19 (row), and it climbs at every checkpoint. The four multiple-choice benchmarks barely move.

![Course validation loss and changes in accuracy on the four retention benchmarks](grafici/4-retention.png)

*Benchmark bars show the change from the base model in percentage points. Whiskers combine the two reported standard errors in quadrature. This approximation omits the correlation between models evaluated on the same questions.*

![Course validation CE during SFT](grafici/5-course-ce-curve.png)

*Source: `runs/ce-curve` and `runs/finale/base-ce.json` · 16 SFT checkpoints and the base model.*

- **The curve:** every run jumps about 0.34 nats within the first 0.4M SFT positions, then climbs slowly to 3.38–3.40 by the end. Course CE never improves during SFT.
- **Family vs row is not the cause of the gap:** at the same number of positions the four runs are within 0.02–0.05 of each other, and row sampling is not consistently lower (3.19 vs 3.21 at 0.83M; 3.34 vs 3.29 at 1.25M). The retention gap between the two selected checkpoints comes from training length: row sampling was selected at 0.83M positions, family sampling at 1.24M.
- **Our base run reproduces the course:** CE 2.7995 vs the published 2.7997, and all four benchmarks within one standard error of the published values.

| Model | Validation CE (perplexity) | HellaSwag `acc_norm` | PIQA `acc` | ARC-Easy `acc` | ARC-Challenge `acc_norm` |
| --- | --- | --- | --- | --- | --- |
| Course's published 50B | 2.7997 | 39.23 | 67.95 | 58.38 | 27.65 |
| Base 50B (our run) | 2.7995 (16.4) | 39.14 | 68.01 | 58.42 | 27.99 |
| Family sampling (step-144) | 3.2912 (26.9) | 38.73 (−0.4) | 65.51 (−2.5) | 56.61 (−1.8) | 31.57 (+3.6) |
| Row sampling (step-98) | 3.1944 (24.4) | 39.09 (−0.1) | 67.14 (−0.9) | 57.45 (−1.0) | 29.69 (+1.7) |

Changes in brackets are percentage points against our base run. The largest are family sampling on PIQA (down 2.5) and ARC-Challenge (up 3.6). We did not estimate uncertainty for the paired differences, so the benchmark table describes the observed scores.

## Follow-up: training V3.3

After V2, we asked whether more varied training data would teach the model to solve new tasks. It did not: **no model solves any of the 100 tasks of the new final test.** [Detailed report](REPORT_V33.md) · [Run log](RUN_LOG_V33.md)

### What changed

- **Training data:** 3,500 exercises in 1,274 families, against 1,567 in 594. Each exercise is read exactly once, for 2,444,186 input positions and 1,143,416 assistant targets.
- **New final test:** 100 tasks with 1,200 hidden cases, frozen before V3.3 training together with the scoring rules. We had studied the results of the old test, so it could not judge V3.3. Claude wrote the new tasks and a separate Claude review checked them. No person or independent reviewer has checked every task. [Details](FINAL_TEST_V3.md)
- **Development v2.2:** the same 260 tasks with 2,883 cases instead of 920. V2 answers were scored again on these cases, so V2 numbers here can differ slightly from the sections above.

Data, order and amount of training all changed, so the comparison with V2 is between whole recipes.

### Results

The first V3.3 runs took one exercise per family in each round. They did much worse than V2 on development. Three more recipes, trained on the same exercises, looked for the reason. Development values are means over seeds 1337, 1338 and 1339, with the lowest and highest seed in brackets. The final test uses seed 1337 only.

| Recipe | Development: solved, of 260 | Development: compiles, of 260 | Final test V3: solved, of 100 | Final test V3: compiles, of 100 |
| --- | --- | --- | --- | --- |
| Base 50B | 0 | 0 | 0 | 0 |
| V2, family sampling | 29.7 (28 to 31) | 215 (212 to 220) | 0 | 73 |
| V2, row sampling (one seed) | 10 | 151 | 0 | 25 |
| V3.3, planned order | 9.3 (2 to 23) | 145 (141 to 147) | 0 | 32 |
| V3.3, random order (test C) | 26.0 (17 to 31) | 205 (199 to 215) | 0 | 29 |
| Test A, more short exercises | 16.0 (6 to 29) | 184 (156 to 203) | not run | not run |
| Test B, only older exercises | 21.3 (16 to 31) | 200 (176 to 221) | not run | not run |

- **Main comparison:** V3.3 in random order minus V2 family is 0 points on the final test, with a 95% interval from -2.7 to +2.7. We added the random-order model after the development results and before any model ran on the test. The original plan compared V3.3 in the planned order, which also ties at 0.
- **The order of the exercises caused most of the drop on development.** The planned order put most short exercises early in training. With the same data in random order, V3.3 is level with V2 there, but not better.
- **Three epochs of V3.3 do not help on new tasks.** The development loss is lowest after 1.5 to 2.25 epochs, and those checkpoints solve 15, 16 and 24 of 260 tasks. The full three epochs of seed 1337 solve 56 of 200 training exercises instead of 18, but still 6 of 234 new tasks without the additions. [Details](REPORT_V33.md#test-d-three-epochs)
- **V2 family compiles the most programs on the final test,** 73 against 29 and 32 for V3.3. We looked at this after seeing the results and have one seed per recipe, so it is an observation and not a general rule. Development did not predict it.
- **The seeds differ mainly through one family.** The 26 near-identical additions of `F-DEC-ADD-001` are solved almost all together or not at all. Outside them, every family-sampled or V3.3 run solves 2 to 7 of 234 tasks.
- **Programs that compile are still wrong.** The best answer of the final test passes 7 of 12 cases. V2 family passes 56 of all 1,200 cases, and the best programs without logic would pass 198.

### Pass@5 and Pass@10

We also let two models try each development task 10 times (temperature 0.8, top-p 0.95, seed 1337). Pass@k counts a task as solved if at least one of k answers passes every case. This was an extra measurement, made after the final tests. The table shows development.

| Model | Pass@1, sampled | Pass@5 | Pass@10 | Pass@10 without the 26 additions |
| --- | --- | --- | --- | --- |
| V2 family | 6.7% | 14.6% | 17.3% | 8.1% |
| V3.3, random order | 3.0% | 10.4% | 14.6% | 6.4% |

More tries help mostly on tasks with one formula or one short loop. V3.3 is not better than V2 at any k, and the differences are within chance.

We then ran the same two models again on final test V3, also with 10 answers per task. This second run is exploratory. Both still solve 0 of 100 tasks. At least one of the 10 programs compiles for 94% of the tasks with V2 and 83% with V3.3. [Details](REPORT_V33.md#pass5-and-pass10)

### Retention

V3.3 moves further from the base model than V2 on general text, while the four benchmarks change little. Both V3.3 models use seed 1337.

| Model | Validation CE (perplexity) | HellaSwag `acc_norm` | PIQA `acc` | ARC-Easy `acc` | ARC-Challenge `acc_norm` |
| --- | --- | --- | --- | --- | --- |
| Base 50B | 2.7995 (16.4) | 39.14 | 68.01 | 58.42 | 27.99 |
| V2 family | 3.2912 (26.9) | 38.73 | 65.51 | 56.61 | 31.57 |
| V3.3, planned order | 3.4814 (32.5) | 39.01 | 66.65 | 56.99 | 29.78 |
| V3.3, random order | 3.5563 (35.0) | 39.10 | 66.49 | 57.41 | 30.55 |

The benchmarks stay within 2.6 points of the base model for both V3.3 models. The random-order model has the highest CE. Its selected checkpoint was also trained the longest, 2,444,186 input positions against 1,842,372 for the planned order, so we cannot attribute the gap to the order.

### Checks

A second Claude review recalculated the token counts, training orders, learning rates and checkpoint choices, and scored the V3.3 answers again with separate code. It found no error that changes a result. The reference solutions pass all 1,200 cases of the new test with the same scorer, so the zeros are not a scoring error.

## Interpretation

SFT taught the model the form of a COBOL answer, which every training example repeats, but not how to turn a specification into a correct algorithm. The points below are our reading of the evidence; the ones marked as hypotheses were not tested directly.

1. **Format is easy to learn; correctness is not.** The signature, `GOBACK`, `END PROGRAM`, fixed-format columns and the stop token appear in every one of the 3,000+ sequences, so the model learns them within the first quarter of training. Correctness needs the model to read a natural-language specification and compose the right operations, which no surface pattern provides.
2. **Low token loss does not mean correct programs.** Dev CE of 0.25 sounds good, but most completion tokens are predictable boilerplate (declarations, keywords, layout). One wrong operator or variable makes a program fail, and those few tokens weigh little in the average. This is why dev CE kept improving while Pass@1 stayed low.
3. **The development passes are one learned pattern.** 26 of 32 passes come from one family of near-identical decimal-addition tasks: solving one solves them all. The family-level pass rate (3.8–5.2%) and the 2.6% outside that family are the honest measure, and they match the 0/50 on the final test.
4. **The model is small and saw little COBOL.** *Hypothesis.* A 146M model pretrained on general web text, then given about 350,000 assistant tokens per pass of COBOL, may lack the capacity or prior knowledge for algorithmic code. The base model fails even with few-shot examples, which suggests the ability is missing, not only the format.
5. **Overfitting sets in early.** Training CE falls below 0.1 while dev CE stalls at 0.25–0.27 and rises slightly in the last quarter. More epochs on the same 1,567 examples would probably not help. The follow-up tried more varied exercises instead, and Pass@1 on new tasks stayed at zero.
6. **Why family sampling does better on format.** It covers 592 of 594 training families, while row sampling covers 551 and repeats the large families. Broader coverage of interfaces plausibly explains 220 vs 151 compiled dev programs. On correctness the two arms are close once the DEC-ADD family is set aside.
7. **Retention.** Updating all weights on a narrow domain shifts the model away from general text, so course CE rises with every update (classic forgetting). The benchmarks compare the likelihood of a few fixed answer choices, which is more robust; their changes are mostly within one or two standard errors. We do not read the ARC-Challenge gain (+3.6 points) as a real improvement.

## Validity checks

A full audit on 2026-12-08 matched every reported number to its result file and found no leakage. One generator bug was found and shown to change no result.

- **Correctness tests (CPU):** the masked, unpadded, accumulated loss and its gradients match a padded reference batch; message boundaries are exact; a checkpoint reloads with the same dev CE; one real FP32 update from the 50B checkpoint runs. The generator's stopping rule and the comparison script's settings check have their own tests. The original six tests pass. The current suite also checks that compiler warnings before a syntax error do not change the format score.
- **Token accounting:** non-padding input positions and assistant targets are logged per update and reported separately, and the 50B inherited pretraining tokens are kept apart from the new SFT positions. Repeats are counted as new exposures.
- **Splits:** training, development and the final test share no families, normalized prompts or normalized code bodies. The final test was checked against the source corpus and COBOLEval too.
- **One code version per comparison:** the trainer is identical across all runs except for the seed flag. All three final-test generations used the same generator and scorer files, and the comparison script refuses files made with different settings.
- **Reproduction of the course baseline:** our evaluation of the official checkpoint reproduces the published CE and benchmarks, so the retention setup is sound.
- **The stopping bug:** when early stopping was added, zero-shot generation briefly used the few-shot stop rule (stop after `END PROGRAM`) instead of `assistant_end`. It affected two development runs. The rerun produced byte-identical completions on all 260 tasks, so only the recorded stop reason was wrong. It was fixed and tested before the final test.
- **Numerical repeatability:** greedy BF16 generation is not bit-identical across GPU containers. Two runs of the same checkpoint differed on 3 of 20 completions. Small Pass@1 differences should not be over-read.

## Limitations and next steps

The negative result is solid for this setup, but the comparisons between arms rest on one seed and the control is weak.

- **Used tests:** we have seen the results of both final tests. Neither can guide a new model, and any new run on them must be disclosed.
- **Seeds:** both final comparisons and the row-sampling ablation use seed 1337 only, so they are preliminary. Seeds 1338 and 1339 of the main arm were evaluated on development only.
- **Weak control:** the zero-shot base model cannot produce the format, so "SFT beats base" on compilation is almost guaranteed. A full few-shot base run was planned as a fairer control but only tried on 20 development prompts.
- **Synthetic data:** every task and solution was written by Claude. Its style and difficulty may differ from real COBOL code.
- **Hardware:** the approved A10G runs provide A10G-specific speed and cost figures. The comparison used the same GPU class across the three conditions.
- **Small test:** with 50 tasks one task equals 2 points, so only large differences could have been detected.
- **Next steps tried in the follow-up:** more varied tasks instead of more epochs, and partial-credit metrics. Neither showed a gain on new tasks.
- **Next steps we would still try** (not run): a larger or code-pretrained base model; mixing general text into SFT to limit the CE loss; and a lower learning rate or adapters to protect the base model.

## Reproducibility, artifacts and cost

The V2 experiment used about 5 A10G GPU-hours and $7.35 of Modal credit. The follow-up used about 10.5 GPU-hours and $20, including CPU checks. The commands to repeat every run are in `docs/REPLICATE.md` for V2 and `docs/REPLICATE_V33.md` for V3.3. This table covers V2, and the V3.3 costs are in its [run log](RUN_LOG_V33.md#cost-of-the-v33-experiment).

| Work | A10G hours | Approximate cost |
| --- | --- | --- |
| Training: pilot, 2 arms, 2 extra seeds | 0.40 | $0.60 |
| Development evaluation (incl. checks and one superseded run) | about 3.6 | $5.00 |
| Generator checks (early stopping, few-shot) | not recorded | $0.60 |
| Final test, 3 models | 0.32 | $0.50 |
| Retention benchmarks and course CE curve | about 0.3 | $0.50 |
| Environment checks and weight download (CPU) | 0 | a few cents |

Generation, not training, dominated cost: a full arm trains in about 5 minutes, while the base model needs about an hour for 260 dev prompts because it never stops before 1,024 tokens.

**Where things are**

- Code: `scripts/` (trainer `train_sft.py`, generator `genera_cobol.py`, scorer `valuta_cobol.py`, comparison `confronta_esiti.py`, loss wrapper `valuta_loss.py`, Modal launcher `modal_app.py`, figures `grafici.py`, result metadata `compila_result.py`) and CPU tests in `tests/`.
- Data: training v2, development v2.1 and final test v2 in `dati/`, all pinned by SHA-256 and checked by `scripts/verifica_progetto.py`.
- Follow-up data: training V3.3, development v2.2 and final test V3, also in `dati/` and checked by the same script. Its raw outputs are in `runs/v33/`.
- Run logs: `docs/RUN_LOG.md` for V2 and `docs/RUN_LOG_V33.md` for V3.3, one entry per run with command, revision, outputs, results and cost; ledger in `PROPOSAL.md`.
- Figures: `docs/grafici/` (PNG, SVG, CSV). Course result metadata: `docs/risultati/`, with `result-famiglie.json` and `result-righe.json` for V2, and `result-famiglie-v33-s1337.json` and `result-prova-random-s1337.json` for the two V3.3 models of the final test.
- Checkpoints: `step-144.pt` (family, SHA-256 `9286cd77…a073`) and `step-98.pt` (row, `93727280…1033`), 586 MB each, on the original Modal volume and shared with all four team members. [Checkpoint folder on Google Drive](https://drive.google.com/drive/folders/17HJ5KFuS9pwh_9JUAwProc-BnqIJ7psN?usp=drive_link) · [Exact hashes and loading commands](CHECKPOINTS.md) The V3.3 checkpoints were uploaded to the same folder on 23 December, and the same page lists their hashes.
- The committed [raw outputs](../runs/) include the training curves, generated responses, evaluation JSON, and retention measurements. The original final test and its diagnostic replay are documented in the [run log](RUN_LOG.md).

## For the oral

The story to tell is a controlled negative result: SFT changed how the model answers, not whether it can solve the task, and we can show exactly why we believe that.

### Storyline (about 11 minutes)

1. **Question** (1 min): can SFT make the 50B MiniPLE solve unseen COBOL tasks? Why COBOL: answers are checked by compiling and running them, with no judge.
2. **Data** (2 min): Claude-authored corpus, family map, the v1 audit (wrong references, broken prompts) and the collapse to v2. A test frozen before training.
3. **Method** (2 min): chat template and mask, unpadded token-weighted accumulation, matched budgets, family vs row sampling, selection on dev CE.
4. **Results** (3 min): format learned (0 to 46/50 prompts with all checks, 0 to 32/50 compiling), Pass@1 0/50; the DEC-ADD family explains the dev passes; course CE rises, benchmarks barely move.
5. **Lessons** (2 min): token loss is not correctness; check what dominates a metric; family coverage helps format; full-weight SFT costs general CE.
6. **Follow-up** (1 min): more varied data also gives 0/100 on a new test; the order of the exercises alone changed the development score a lot.

### Demo

- Follow the [oral demo](DEMO.md) to show a development prompt answered by the base model and by the SFT model.
- Score it live with `valuta_cobol.py` to show compile, run and the per-case result.
- Failure case to discuss: `AVERAGE-TWO`, which compiles and has the right form but computes `L-A * L-B` instead of `(L-A + L-B) / 2`.

### Likely questions

- **"Is 0/50 a bug in your scorer?"** No: the scorer accepts all 50 reference solutions on all 529 cases and rejects deliberate mutations, and the same scorer gives 32/260 on development.
- **"Why is the base model at zero? Isn't the comparison unfair?"** Yes, zero-shot is a floor because the base model never saw the chat markers. We tried few-shot on 20 prompts and it also scored 0, but a full few-shot control was not run; we state this as a limitation.
- **"Did you tune on the test?"** No. The V2 test was frozen on 2026-12-01, selection used dev CE only, the test ran once after selection, and the V2 models were not changed afterwards. Its results did influence the V3 data, so we froze a new test before training V3.3 and ran it once.
- **"Did more data help?"** No. V3.3 has more than twice the exercises and families, and every model still solves 0 of 100 new tasks.
- **"Why not more epochs?"** We tried three epochs of V3.3 with three seeds. Overfitting starts after 1.5 to 2.25 epochs. The model then remembers more training exercises (28% instead of 9%), but it does not solve more new tasks.
- **"Do the models generalize?"** Very little, and they also fail on most exercises they trained on. V2 solves 35 of 200 seen exercises (17.5%) and V3.3 solves 18 (9%), against 2.1% and 2.6% of new development tasks without the additions. So the first limit is that they did not learn the exercises well. On the 88 development tasks whose solution is far from every training solution, V2 and V3.3 solve none, even with 10 tries. On the 32 tasks whose code matches a training solution apart from the names, they solve 31 and 25 within 10 tries. We cannot say that the small size is the cause, because we did not train a larger model. [Details](REPORT_V33.md#do-the-models-generalize)
- **"Did you check Pass@5 or Pass@10?"** Yes, with 10 answers per task. On development, V2 goes from 6.7% at Pass@1 to 17.3% at Pass@10, and V3.3 from 3.0% to 14.6%. Without the near-identical additions, Pass@10 is 8.1% and 6.4%. On final test V3 both stay at 0 of 100. That was a second, exploratory run on a test we had already used.
- **"Why did V3.3 first look so much worse?"** The planned order put most short exercises early. The same data in random order recovered most of the drop on development.
- **"Why did you add a fifth model to the final test?"** We found the order problem on development. We added the random-order model before any model ran on the test, wrote the change down first, and report the original comparison too.
- **"Is family sampling better?"** For format and compilation, yes (220 vs 151 dev programs compile). For correctness the evidence is weak: most of the Pass@1 gap is one family, and the ablation has one seed.
- **"Why did validation CE get worse?"** Full-weight updates on a narrow domain shift the model away from general text; it rises at every checkpoint, and the row arm looks better only because it was selected earlier.
- **"How do you know the seeds don't change the story?"** Three family seeds give dev Pass@1 of 32, 32 and 28 and select the same 75% checkpoint, with dev CE 0.246–0.268.
- **"Why an A10G?"** The A10G was approved for the project. Every compared condition used that GPU class, and the timing and cost figures refer to it.
