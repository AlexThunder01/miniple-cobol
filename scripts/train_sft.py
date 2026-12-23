"""Fine-tune all MiniPLE weights on the assistant targets in a COBOL training export."""

import argparse
from collections import Counter, defaultdict
from dataclasses import asdict
import json
import math
from pathlib import Path
import random
import subprocess
import sys
import time

import torch

from miniple_sft import (
    BASE,
    BASE_SHA,
    DATA,
    DEV,
    Chat,
    examples,
    load_model,
    mean_loss,
    sha,
)
from verifica_progetto import ROOT, checksums, verify_files

BUDGET = 1_649_752
ACCUM = 16


def plan(rows, arm, seed, budget):
    rng = random.Random(seed)
    families = defaultdict(list)
    for row in rows:
        families[row.family].append(row)
    groups = list(families.values())
    result = []
    remaining = budget
    while remaining > 0:
        row = rng.choice(rng.choice(groups)) if arm == "famiglie" else rng.choice(rows)
        if row.inputs > remaining:
            break
        result.append(row)
        remaining -= row.inputs
    if not result:
        raise ValueError("Token budget is too small for the first example")
    return result


def plan_one_pass(rows, arm, seed):
    """Shuffle the rows and, for family sampling, take one per family each round."""
    if not rows or len({row.task for row in rows}) != len(rows):
        raise ValueError("One-pass training requires nonempty data with unique task IDs")
    rng = random.Random(seed)
    if arm == "righe":
        result = list(rows)
        rng.shuffle(result)
        return result

    families = defaultdict(list)
    for row in rows:
        families[row.family].append(row)
    groups = list(families.values())
    for group in groups:
        rng.shuffle(group)

    result = []
    while groups:
        rng.shuffle(groups)
        result.extend(group.pop() for group in groups)
        groups = [group for group in groups if group]
    return result


def plan_from_file(rows, path):
    """Follow a saved list of task IDs, which may repeat or leave out examples."""
    by_task = {row.task: row for row in rows}
    names = path.read_text(encoding="utf-8").split()
    unknown = sorted(set(names) - set(by_task))
    if not names or unknown:
        raise ValueError(f"Empty order or unknown tasks: {unknown[:3]}")
    return [by_task[name] for name in names]


def lr_at(step, steps):
    warmup = max(1, math.ceil(steps * 0.05))
    if step <= warmup:
        return 5e-5 * step / warmup
    progress = (step - warmup) / (steps - warmup)
    return 5e-6 + (5e-5 - 5e-6) * (1 + math.cos(math.pi * progress)) / 2


@torch.no_grad()
def validation(model, rows, device):
    model.eval()
    try:
        loss = sum(mean_loss(model, row, device).item() * row.targets for row in rows)
        result = loss / sum(row.targets for row in rows)
        if not math.isfinite(result):
            raise ValueError("Non-finite development cross-entropy")
        return result
    finally:
        model.train()


def train(model, sequence, dev, device, out, meta):
    started = time.monotonic()
    optimizer = torch.optim.AdamW(model.parameters(), lr=5e-5, weight_decay=0.01)
    total = sum(row.inputs for row in sequence)
    steps = math.ceil(len(sequence) / ACCUM)
    consumed = supervised = 0
    best = None
    grid = [math.ceil(total * n / 4) for n in range(1, 5)]

    def log(**fields):
        line = dict(
            step=step,
            inputs=consumed,
            targets=supervised,
            elapsed_s=time.monotonic() - started,
            **fields,
        )
        if device == "cuda":
            line["peak_allocated_bytes"] = torch.cuda.max_memory_allocated()
        with (out / "metrics.jsonl").open("a", encoding="utf-8") as file:
            print(json.dumps(line, allow_nan=False), file=file)
        print(json.dumps(line, allow_nan=False), flush=True)

    step = 0
    log(dev_ce=validation(model, dev, device))
    for step, offset in enumerate(range(0, len(sequence), ACCUM), 1):
        batch = sequence[offset : offset + ACCUM]
        targets = sum(row.targets for row in batch)
        optimizer.zero_grad(set_to_none=True)
        rate = lr_at(step, steps)
        optimizer.param_groups[0]["lr"] = rate
        loss_sum = 0.0
        for row in batch:
            loss = mean_loss(model, row, device)
            loss_sum += loss.detach().item() * row.targets
            (loss * (row.targets / targets)).backward()
        norm = torch.nn.utils.clip_grad_norm_(
            model.parameters(), 1.0, error_if_nonfinite=True
        )
        if not math.isfinite(loss_sum):
            raise ValueError("Non-finite training cross-entropy")
        optimizer.step()
        consumed += sum(row.inputs for row in batch)
        supervised += targets
        log(train_ce=loss_sum / targets, lr=rate, grad_norm=float(norm))
        if grid and consumed >= grid[0]:
            crossed = [target for target in grid if target <= consumed]
            grid = grid[len(crossed) :]
            ce = validation(model, dev, device)
            name = f"step-{step}.pt"
            state = {
                "model": model.state_dict(),
                "model_config": asdict(model.cfg),
                "step": step - 1,
                "schedule": {"tokens_per_step": consumed // step},
                "sft": {
                    "inputs": consumed,
                    "targets": supervised,
                    "base_sha256": BASE_SHA,
                },
            }
            temporary = out / (name + ".partial")
            torch.save(state, temporary)
            temporary.replace(out / name)
            digest = sha(out / name)
            log(
                dev_ce=ce, checkpoints_at_inputs=crossed, checkpoint=name, sha256=digest
            )
            if best is None or ce < best["dev_ce"]:
                best = dict(
                    checkpoint=name,
                    sha256=digest,
                    dev_ce=ce,
                    step=step,
                    inputs=consumed,
                    targets=supervised,
                )
    (out / "result.json").write_text(
        json.dumps(
            {**meta, "best": best, "elapsed_s": time.monotonic() - started}, indent=2
        )
        + "\n"
    )
    return best


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--arm", choices=["famiglie", "righe"], required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--train-dir", type=Path, default=DATA, help="Versioned training export")
    parser.add_argument("--device", choices=["cuda", "cpu"], required=True)
    length = parser.add_mutually_exclusive_group()
    length.add_argument("--pilot-steps", type=int)
    length.add_argument(
        "--one-pass", action="store_true", help="Train once on every row in the export"
    )
    length.add_argument(
        "--order", type=Path, help="Train on the task IDs of this file, in this order"
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=1337,
        help="Seeds both the sampler and torch; 1337 is the main experiment",
    )
    args = parser.parse_args()
    if args.pilot_steps is not None and args.pilot_steps < 1:
        parser.error("--pilot-steps must be positive")
    verify_files(args.train_dir, checksums(args.train_dir / "SHA256SUMS"))
    verify_files(DEV, checksums(DEV / "SHA256SUMS"))
    if sha(BASE) != BASE_SHA:
        parser.error("Unexpected 50B checkpoint checksum")
    seed = args.seed
    torch.manual_seed(seed)
    chat = Chat()
    rows, dev = examples(chat, "train", train_dir=args.train_dir), examples(chat, "dev")
    if args.one_pass:
        sequence = plan_one_pass(rows, args.arm, seed)
        budget = sum(row.inputs for row in sequence)
    elif args.order:
        sequence = plan_from_file(rows, args.order)
        budget = sum(row.inputs for row in sequence)
    else:
        budget = BUDGET
        plans = {arm: plan(rows, arm, seed, budget) for arm in ("famiglie", "righe")}
        counts = [sum(row.inputs for row in seq) for seq in plans.values()]
        if max(counts) - min(counts) > min(counts) * 0.001:
            parser.error("Input budget differs by more than 0.1% between arms")
        sequence = plans[args.arm]
    if args.pilot_steps:
        sequence = sequence[: args.pilot_steps * ACCUM]
    args.out.mkdir(parents=True, exist_ok=False)
    meta = dict(
        arm=args.arm,
        seed=seed,
        one_pass=args.one_pass,
        order_sha256=sha(args.order) if args.order else None,
        pilot_steps=args.pilot_steps,
        device=args.device,
        torch=str(torch.__version__),
        script_args=sys.argv[1:],
        precision="bf16 autocast" if args.device == "cuda" else "fp32",
        attention="flash" if args.device == "cuda" else "sdpa",
        loss_backend="chunked",
        git=subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
        ).strip(),
        dirty=bool(subprocess.check_output(["git", "status", "--porcelain"], cwd=ROOT)),
        base_sha256=BASE_SHA,
        data={
            "train.jsonl": sha(args.train_dir / "train.jsonl"),
            "dev.jsonl": sha(DEV / "dev.jsonl"),
        },
        budget=budget,
        inputs=sum(row.inputs for row in sequence),
        targets=sum(row.targets for row in sequence),
        examples=len(sequence),
        distinct_examples=len({row.task for row in sequence}),
        per_family=dict(Counter(row.family for row in sequence)),
        accumulation=ACCUM,
        microbatch=1,
        weight_decay=0.01,
        gradient_clip=1.0,
    )
    (args.out / "config.json").write_text(json.dumps(meta, indent=2) + "\n")
    (args.out / "ordine.txt").write_text("".join(row.task + "\n" for row in sequence))
    try:
        model = load_model(BASE, args.device)
        meta["gpu"] = torch.cuda.get_device_name() if args.device == "cuda" else None
        meta["parameters"] = sum(p.numel() for p in model.parameters())
        (args.out / "config.json").write_text(json.dumps(meta, indent=2) + "\n")
        train(model, sequence, dev, args.device, args.out, meta)
    except (Exception, KeyboardInterrupt) as error:
        (args.out / "errore.txt").write_text(repr(error) + "\n")
        raise


if __name__ == "__main__":
    main()
