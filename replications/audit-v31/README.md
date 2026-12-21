# V3.1 training data review

The local candidate in [v3.1.1](../../dati/preparazione/v3.1.1/) preserves all 3,000 task IDs, their ordering, and the 1,122 family assignments. It changes eight training pairs and augments the functional cases of 25 tasks. The original V3.1 export is unchanged. The new pairs are the 1,843 rows whose ID starts with V3-. All 1,269 additions since V3 are included.

## Findings

- **Eight reference failures with valid six-digit inputs.** V3-0583 through V3-0586 compute running sums. V3-0599 through V3-0602 compute running ranges. In V3-0583 the inputs 900000 and 900000 produced 900000 and 800000. The second answer should be 1800000. Both WS-RUN and the RESULT elements now have nine signed digits. Twelve values at magnitude 999999 have an absolute sum bounded by 11999988. The maximum possible range is 1999998.
- **Weak fixtures on 17 tasks.** Only one original example per task had a nonzero, nonblank result after normalizing table and text padding. Two independently calculated examples were added per task. The [manual checks](manual.jsonl) record all 42 additional cases and the original failures. Each of those 17 tasks now has three nonzero or nonblank examples. All other new tasks have at least two.
- **Variety.** Removing program IDs leaves 1,843 distinct prompts. Ignoring whitespace, program IDs and differences between the four ordering comparisons leaves 732 solution texts. This measures template reuse, not the number of algorithms. Many tasks intentionally contrast inclusive and strict bounds. There are 94 new tasks returning text, 281 returning tables and 1,468 returning individual numbers. Six new event-processing families contain six rows each.
- **Scope.** Original case results for unchanged references come from the checksummed V3.1 run. All 418 cases on the 25 updated tasks were rerun with GnuCOBOL 3.2 and passed. The candidate contains 33,042 fixtures for new tasks and 10 for one inherited binary search. The other 1,156 inherited rows were outside the functional review. The training loader accepted all rows and verified the stored token counts. Development and final test exports remain frozen.

## Supplementary results

All 5,529 additional cases passed on the 1,843 new references. The eight changed references also passed on replay with their wider fields. Counting each input once gives 38,571 checks on new tasks, including the original fixtures.

## Reproduction

Run from the repository root with the project's tokenizer dependencies and GnuCOBOL 3.2. The repair script creates a fresh v3.1.1 directory and refuses to overwrite an existing one. On a fresh clone the repair output goes to replications/audit-v31/v3.1.1. Compare it with the tracked export under dati/preparazione. Pass a local compiler installation prefix as the first positional argument if needed.

    python replications/audit-v31/repair.py
    python replications/audit-v31/check_stress.py

The second command replays [three supplementary cases per task](stress.jsonl) separately. It accepts --compiler-prefix for a local compiler. These additional inputs use the generator's Python oracles, so agreement with COBOL alone cannot establish that the written rule is correct. The 42 manually calculated cases provide a separate check on the specific issues above.

See the [training instructions](../../docs/DATA.md#training-with-v311) for the published dataset. No model was trained during this review.
