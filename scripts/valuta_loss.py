"""Run the frozen course loss and report exact token counts for variable SFT batches."""

import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile

import torch

from miniple_sft import UPSTREAM, resolve_checkpoint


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
        report.update(
            training_tokens=sft["inputs"],
            assistant_targets=sft["targets"],
            base_sha256=sft["base_sha256"],
        )
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("x") as file:
        print(json.dumps(report, indent=2), file=file)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
