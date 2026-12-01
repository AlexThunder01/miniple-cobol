# Contributing to MiniPLE COBOL

Branch from `main` and open a pull request for each change the team should review. Run the checks in the [setup guide](README.md#getting-started) on a fresh clone. Write new documentation, code comments, and pull request descriptions in English.

| Workstream | Next task | Suggested branch |
|---|---|---|
| Data and tests | Verify training v2, development v2.1, and final test v2 checksums. Document any data revision. | `dati/verifica-v2` |
| SFT trainer | Rerun the CPU checks, then measure memory, runtime, and throughput on the 20-update pilot on the allocated GPU. | `sft/trainer` |
| COBOL scorer | Inspect development generation errors, verify automatic scores, and document representative cases. | `eval/cobol` |
| Benchmarks and integration | Verify the four-benchmark environment and prepare the comparison table for general cross-entropy, COBOL scores, and base versus SFT. | `eval/benchmark-corso` |

The trainer and generator use the same chat template. Run the CPU checks before using the GPU. Use development cases linked by `task_id` or fixtures such as NET-PAY for early checks. After checkpoint selection, send only the 50 frozen final prompts to the models. The scorer uses the hidden cases and references. [Experiment guide](docs/EXPERIMENT.md) · [Development cases](dati/preparazione/sviluppo-v2.1/casi.jsonl) · [Proposal and run ledger](PROPOSAL.md)

Keep new team code in the main repository. The `miniple-challenge/` submodule pins the course code. Share starter changes as patches in the team repository and cite the starting revision in the report. [Course agent instructions](miniple-challenge/AGENTS.md)

In each pull request, record the expected result, the command you ran, and the evidence it produced. For each run, record the code revision, configuration, seed, hashes, actual input and assistant token counts, GPU and time used, outcome, and decision. Keep large raw outputs in `runs/` and store checkpoints in the location agreed with the team or course. Record their URLs and SHA-256 checksums in the ledger. [Course deliverables](miniple-challenge/docs/DELIVERABLES.md)
