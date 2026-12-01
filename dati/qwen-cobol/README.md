# Qwen-COBOL source dataset

This snapshot contains Claude-authored GnuCOBOL subprogram completion tasks in COBOLEval format. The original builders compiled the programs with `cobc` and screened them for overlap with COBOLEval. The downstream MiniPLE work uses separately audited and versioned exports. [MiniPLE data audit](../../docs/DATA.md)

## Authors and checks

| Component | Role |
|---|---|
| Claude | Authored tasks and solutions in [programs.py](programs.py) and the four anchors in [coboleval_format.py](coboleval_format.py). The pipeline made no calls to external model APIs. |
| GnuCOBOL | Rejected programs that failed to compile. |
| Decontamination guard | Rejected detected overlaps with COBOLEval. |

## Format and dialect

Each entry is a subprogram completion. It declares typed inputs in `LINKAGE SECTION`, under `01 LINKED-ITEMS`, and returns its result in `05 RESULT`. The docstring includes `>>>` examples and requests completion of the working-storage and procedure sections. A solution uses `PROCEDURE DIVISION USING LINKED-ITEMS.`, `GOBACK`, and `END PROGRAM <ID>`. The interface passes arguments through linkage rather than `DISPLAY` or `ACCEPT`.

The authoring pipeline uses GnuCOBOL 3.x and `cobc -w`. It omits `EXEC CICS`, `EXEC SQL`, nested programs, and `COPY`. It uses `FUNCTION INTEGER-PART` for truncation and `COMPUTE ... ROUNDED` for rounding. Variables use working storage and numeric pictures use at most 18 digits.

The original Qwen-COBOL scorer used `cobc -w -fformat=variable -c` with GnuCOBOL 3.2/4.x after `swap_sections`. The local fallback for GnuCOBOL 3.1.2 used `-fixed` after the same reordering. The `COBC_FORMAT_FLAG` default is `-fixed`. MiniPLE has a separate [scorer](../../scripts/valuta_cobol.py) that preserves the generated procedure signature.

## Diversity and overlap screening

The original authoring approach assigned one solution per task and covered business, utility, and mathematical domains including finance, payroll, geometry, arrays, text, validation, number theory, dates, and inventory. The pipeline screened program IDs, entry points, and Jaccard similarity over five-token sequences against 146 COBOLEval tasks, with threshold 0.55. It used independently authored business and utility prompts. For example, the guard rejected `triangle_area` because it matched HumanEval/71, and the author substituted `rect_perimeter`. [Overlap guard](decontam_guard.py)

The four few-shot anchors are COBOLEval-style subprograms that were compiled and checked via `CALL`. They include `sum_range(1,5)=15` and `count_char("banana","a")=3`. The source `train_dedup` examples were standalone programs with interactive I/O and `STOP RUN`. The anchors instead demonstrate the completion interface. [Anchors](coboleval_format.py)

## Files

| File | Role |
|---|---|
| [coboleval_format.py](coboleval_format.py) | Section reordering, skeleton builder, compile check, and anchors. |
| [builders.py](builders.py) | Shared program authoring helpers. |
| [decontam_guard.py](decontam_guard.py) | Overlap screening by program ID, entry point, and code similarity. |
| [harness.py](harness.py) | Builds a caller from the specification and case, runs it, and compares `RESULT` with the expected value. |
| [programs.py](programs.py) | Original task and solution pool. |
| [build_dataset.py](build_dataset.py) | Assembles, compiles, screens, and runs programs before writing the dataset. |
| [runtime_test.py](runtime_test.py) | Runtime regression for the reference programs. |
| [out/sft_coboleval.jsonl](out/sft_coboleval.jsonl) | Frozen source corpus used by the downstream audit. |
| `out/cob/*.cob` | Optional complete programs produced by `--dump-cob`. |

## Original authoring workflow

Use a separate working copy for regeneration. Run the builder, runtime tests, and guard self-tests from the generator directory.

```bash
cd dati/qwen-cobol
python3 build_dataset.py --dump-cob
python3 runtime_test.py
python3 decontam_guard.py
python3 coboleval_format.py
```

To add a task to the original pool, add an entry to `PROGRAMS` in [programs.py](programs.py) with a distinct program ID and entry point. Add a case to `CASES` in [runtime_test.py](runtime_test.py). The builder accepts tasks that pass compilation, overlap checks, and runtime checks.

The original authoring notes reported **313 subprograms in 31 domains**, with 313 passing their supplied `CALL` cases and zero compile or contamination failures. This early count describes the original pool. The downstream frozen source corpus and the active MiniPLE splits have their own counts and checks. [MiniPLE data audit](../../docs/DATA.md)
