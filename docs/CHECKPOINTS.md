# Checkpoints

This page describes the two fine-tuned checkpoints selected on development and used on the frozen final test and the course benchmarks. Checkpoints are not stored in git (`*.pt` and `artifacts/` are ignored).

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
