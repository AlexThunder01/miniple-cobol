# Checkpoints

This page describes the two V2 checkpoints selected on development and used on both final tests and the course benchmarks, and lists the [V3.3 checkpoints](#v33-checkpoints). Checkpoints are not stored in git (`*.pt` and `artifacts/` are ignored).

## The selected checkpoints

| Arm | File | Seed | SFT input positions | Assistant targets | Size (bytes) | SHA-256 |
|---|---|---:|---:|---:|---:|---|
| Main, family sampling (`famiglie`) | `step-144.pt` | 1337 | 1,243,847 | 551,316 | 586,074,293 | `9286cd77473f4dfbca553549219e53f79303e0b96af804d921bf00a2ccaca073` |
| Ablation, row sampling (`righe`) | `step-98.pt` | 1337 | 831,379 | 356,506 | 586,074,048 | `93727280c5672dd651a9f6646389eac091f2107138e28546e5977f541b051033` |

Both start from the official MiniPLE 50B checkpoint `final_l3_mix.pt`, SHA-256 `957249a427b31e4237063cdc70d789551da6971c3da106a27a8c623d043a7898`, which is recorded in each file as `sft.base_sha256`. Selection, development results, final-test results, and retention are in the [run log](RUN_LOG.md) and the [proposal ledger](../PROPOSAL.md#run-ledger).

## Where they are

- **Modal volume** `miniple-cobol`: `runs/famiglie/step-144.pt` and `runs/righe/step-98.pt`, next to the other checkpoints, `metrics.jsonl`, and `config.json` of each run.
- All four team members have both selected checkpoints. The shared ZIP contains `checkpoints/famiglie-step-144.pt` and `checkpoints/righe-step-98.pt`. Extract the ZIP under `artifacts/` from the repository root. Both files matched the SHA-256 values above on 8 December 2026.
- The team supplied this folder for the course hand-in. Both files were visible from the team member’s signed-in account on 8 December 2026. A signed-out check redirected to Google sign-in. [Checkpoint folder on Google Drive](https://drive.google.com/drive/folders/17HJ5KFuS9pwh_9JUAwProc-BnqIJ7psN?usp=drive_link)
- The original Modal workspace also holds `runs/famiglie-ambiente.txt` and `runs/righe-ambiente.txt` with the historical dependency snapshots.

If recovering the files directly from the original Modal volume, use the commands below. Verify SHA-256 after every transfer. On 2026-12-08 one `modal volume get` returned a file of the right size but the wrong hash; a second download matched.

```bash
mkdir -p artifacts/checkpoints
modal volume get miniple-cobol runs/famiglie/step-144.pt artifacts/checkpoints/famiglie-step-144.pt
modal volume get miniple-cobol runs/righe/step-98.pt artifacts/checkpoints/righe-step-98.pt
sha256sum artifacts/checkpoints/*.pt
```

On Windows PowerShell use `Get-FileHash -Algorithm SHA256 artifacts\checkpoints\*.pt`.

## V3.3 checkpoints

These are the selected checkpoints of the [V3.3 follow-up](REPORT_V33.md). The first two ran on final test V3. All of them are on the Modal volume `miniple-cobol`, under `runs/<run>/`. On 23 December 2026 we downloaded them and checked their SHA-256, and Luca uploaded them to the team's [Google Drive folder](https://drive.google.com/drive/folders/17HJ5KFuS9pwh_9JUAwProc-BnqIJ7psN?usp=drive_link). The folder needs a Google sign-in, and the uploaded copies have not been checked again, so verify the SHA-256 after downloading. They are not in the shared ZIP.

| Recipe | Seed | File on the volume | SFT input positions | Assistant targets | SHA-256 |
|---|---:|---|---:|---:|---|
| V3.3, planned order | 1337 | `famiglie-v33-s1337/step-168.pt` | 1,842,372 | 856,285 | `d70bfce3a7368438141f1b39e6f7c11a7f2a1d6faf1f1f83b1fa22f4fd942447` |
| V3.3, random order (test C) | 1337 | `prova-random-s1337/step-219.pt` | 2,444,186 | 1,143,416 | `1a6ecb8ecf5790264937a55038b7cc724943a7ca9e6b25e52d023e4b9b1e70b5` |
| V3.3, planned order | 1338 | `famiglie-v33-s1338/step-219.pt` | 2,444,186 | 1,143,416 | `a39a8b82521b799d9c6d8db2ad6f344e13a4ab0f82f9e9e0cdace8541aacb4d9` |
| V3.3, planned order | 1339 | `famiglie-v33-s1339/step-168.pt` | 1,843,308 | 856,096 | `463b2647f72c541a6a4a36d4bbc6e708eb704a5ca39414790f556048a88b207a` |
| V3.3, random order (test C) | 1338 | `prova-random-s1338/step-219.pt` | 2,444,186 | 1,143,416 | `b46389f1db054e0ef0395c74cb32e6ccc399a63146e346f799d9c6baae3986ae` |
| V3.3, random order (test C) | 1339 | `prova-random-s1339/step-219.pt` | 2,444,186 | 1,143,416 | `5f6827ced0237743241bcd2a3cfa6eac251701f3fa26acd2ee8d52e60b011621` |

These are the selected checkpoints of test D, three epochs in random order. They are only on the Modal volume, not in the Drive folder:

| Seed | File on the volume | SFT input positions | Assistant targets | SHA-256 |
|---:|---|---:|---:|---|
| 1337 | `prova-epoche3-s1337/step-328.pt` | 3,670,616 | 1,719,351 | `8782a0a350a31851246cb45b1dad9694298afa1914e99988c8ed0b0c3c7b6db6` |
| 1338 | `prova-epoche3-s1338/step-329.pt` | 3,676,719 | 1,719,746 | `a28eac7dcffe864be51ab2b08c5a5e1764bfc1f9929e35a87580f572d8aa0d34` |
| 1339 | `prova-epoche3-s1339/step-493.pt` | 5,505,418 | 2,573,677 | `bbff8d77d61ae76c6a0ba0b880c2b72c8aee94d035214e443fc84cfae425cf6c` |

The hashes of tests A and B are in the `result.json` of each run, under `runs/v33/prova-short-s<seed>/` and `runs/v33/prova-older-s<seed>/`.

The uploaded copies are named `famiglie-v33-s<seed>-step-<n>.pt` and `random-v33-s<seed>-step-<n>.pt`, with a `SHA256SUMS` file. To download the two that ran on the final test from Modal instead, use these commands and check their SHA-256:

```bash
modal volume get miniple-cobol runs/famiglie-v33-s1337/step-168.pt artifacts/checkpoints/famiglie-v33-s1337-step-168.pt
modal volume get miniple-cobol runs/prova-random-s1337/step-219.pt artifacts/checkpoints/random-v33-s1337-step-219.pt
```

## Format

Each file is a `torch.save` dictionary with these keys:

- `model`: the state dict, 146,496,016 parameters, same MiniPLE architecture as the base model (architecture version 2, 18 layers, `d_model` 640, vocabulary 32,768, context 2,048).
- `model_config`: the architecture settings, read by `MiniPLEConfig.from_checkpoint`.
- `step`: the zero-based update index (97 in `step-98.pt`, 143 in `step-144.pt`; the file name counts completed updates).
- `schedule`: `tokens_per_step`.
- `sft`: `inputs` (SFT input positions), `targets` (assistant targets), and `base_sha256`.

Use the same tokenizer, chat template, and stopping rule as the base model; see the [experiment guide](EXPERIMENT.md).

## Loading and inference

Generate a completion for the first development prompt (prompts only; the scorer reads hidden cases separately):

```bash
python scripts/genera_cobol.py --device cuda --checkpoint artifacts/checkpoints/famiglie-step-144.pt --split dev --limit 1 --out replications/demo/dev.jsonl
```

Load the model in Python from the repository root (the files are trusted team checkpoints, loaded with `weights_only=False`):

```python
import sys
from pathlib import Path

sys.path.insert(0, "scripts")
from miniple_sft import load_model

model = load_model(Path("artifacts/checkpoints/famiglie-step-144.pt"), "cuda").eval()
```

`load_model` uses FlashAttention on CUDA and SDPA on CPU.
