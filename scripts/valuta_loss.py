"""Run the frozen course loss and report exact token counts for variable SFT batches."""

import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile

import torch

from miniple_sft import UPSTREAM, resolve_checkpoint

# Pretraining tokens of the official 50B checkpoint, as the course evaluator
# reports them for final_l3_mix.pt (step 305,175).
INHERITED_TOKENS = 49_999_872_000


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkpoint", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--device", choices=["cpu", "cuda"], required=True)
    parser.add_argument("--batch-size", type=int, default=4)
    args = parser.parse_args()
    if args.out.exists():
        parser.error("The output file already exists")
    path = resolve_checkpoint(args.checkpoint).resolve()
    state = torch.load(path, map_location="cpu", mmap=True, weights_only=False)
    sft = state.get("sft")
    del state
    with tempfile.TemporaryDirectory() as directory:
        raw = Path(directory) / "validation.json"
        subprocess.run(
            [
                sys.executable,
                "scripts/evaluate_loss.py",
                "--checkpoint",
                str(path),
                "--out",
                str(raw),
                "--device",
                args.device,
                "--batch-size",
                str(args.batch_size),
            ],
            cwd=UPSTREAM,
            check=True,
            stdout=subprocess.DEVNULL,
        )
        report = json.loads(raw.read_text())
    if sft is not None:
        # The course evaluator derives training_tokens from the update count,
        # which does not fit variable-length SFT batches. Keep the inherited
        # pretraining tokens and the new SFT exposures apart, as the protocol asks.
        report.update(
            training_tokens=INHERITED_TOKENS + sft["inputs"],
            inherited_training_tokens=INHERITED_TOKENS,
            sft_input_positions=sft["inputs"],
            assistant_targets=sft["targets"],
            base_sha256=sft["base_sha256"],
        )
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("x") as file:
        print(json.dumps(report, indent=2), file=file)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
