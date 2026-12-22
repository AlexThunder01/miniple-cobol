# Contributing to MiniPLE COBOL

Branch from `main` and open a pull request for each change the team should review. Run the checks in the [setup guide](README.md#getting-started) on a fresh clone. Write new documentation, code comments, and pull request descriptions in English.

| Workstream | Next task | Suggested branch |
|---|---|---|
| Data and tests | Verify the frozen V3.2.1 training export. Development V2.1 and Final V2 remain the documented evaluation splits. [Data guide](docs/DATA.md) | `dati/verifica-v321` |
| SFT trainer | Run the V3.2.1 follow-up when approved and record the results. V2 curves are in `docs/grafici/`. [Launch guide](docs/DATA.md#launch-the-next-run) | `sft/trainer` |
| COBOL scorer | Development and final scores are archived. Rehearse the [scoring demo](docs/DEMO.md). | `eval/cobol` |
| Benchmarks and integration | Retention results and filled metadata are committed. Both selected checkpoints were verified. The [checkpoint guide](docs/CHECKPOINTS.md) links to the shared folder. | `eval/benchmark-corso` |

The trainer and generator use the same chat template. Run the CPU checks before using the GPU. Use development cases linked by `task_id` or fixtures such as NET-PAY for early checks. The scorer uses the hidden cases and references. For any follow-up evaluation on Final V2, use the selected checkpoint and disclose the previous evaluation. [Experiment guide](docs/EXPERIMENT.md) · [Development cases](dati/preparazione/sviluppo-v2.1/casi.jsonl) · [Proposal and run ledger](PROPOSAL.md)

Keep new team code in the main repository. The `miniple-challenge/` submodule pins the course code. Share starter changes as patches in the team repository and cite the starting revision in the report. [Course agent instructions](miniple-challenge/AGENTS.md)

In each pull request, record the expected result, the command you ran, and the evidence it produced. For each run, record the code revision, configuration, seed, hashes, actual input and assistant token counts, GPU and time used, outcome, and decision. Write new outputs under `replications/` and store checkpoints in the location agreed with the team or course. Record their URLs and SHA-256 checksums in the ledger. [Course deliverables](miniple-challenge/docs/DELIVERABLES.md)
