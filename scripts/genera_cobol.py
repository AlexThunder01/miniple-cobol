"""Generate one COBOL completion per prompt with reproducible greedy decoding."""

import argparse
import json
import subprocess
from pathlib import Path

import torch

from miniple_sft import Chat, DEV, load_model, read_rows, resolve_checkpoint, sha
from verifica_progetto import ROOT


@torch.inference_mode()
def generate(model, chat, prompt, device, limit, cached=None):
    prefix = chat.prompt(prompt)
    n = min(limit, model.cfg.max_seq_len - len(prefix))
    if n < 1:
        raise ValueError("Prompt exceeds the context window")
    x = torch.tensor([prefix], device=device)
    if cached is not None:
        tokens = cached.generate(x, n)[0].tolist()
    else:
        tokens = []
        for _ in range(n):
            last = model._decoder(x)[:, -1]
            logits = torch.nn.functional.linear(last, model.token_embedding.weight)
            token = logits.argmax(dim=-1, keepdim=True)
            tokens.append(token.item())
            if tokens[-1] == chat.end:
                break
            x = torch.cat((x, token), dim=1)
    stopped = chat.end in tokens
    if stopped:
        tokens = tokens[: tokens.index(chat.end)]
    return dict(
        completion=chat.tokenizer.decode(tokens, skip_special_tokens=False),
        tokens=len(tokens),
        stop="assistant_end" if stopped else "limit",
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkpoint", type=Path, required=True)
    parser.add_argument("--split", choices=["dev", "finale"], required=True)
    parser.add_argument("--device", choices=["cpu", "cuda"], required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--limit", type=int, help="Use the first N development prompts")
    parser.add_argument("--max-new-tokens", type=int, default=1024)
    args = parser.parse_args()
    if args.split == "finale" and (
        args.limit is not None or args.max_new_tokens != 1024
    ):
        parser.error(
            "The final protocol requires all prompts and a generation limit of 1024"
        )
    if min(args.max_new_tokens, args.limit if args.limit is not None else 1) < 1:
        parser.error("Limits must be positive")
    prompts = (
        DEV / "dev.jsonl"
        if args.split == "dev"
        else ROOT / "dati/test-finale/v2/prompt.jsonl"
    )
    rows = read_rows(prompts)[: args.limit]
    checkpoint = resolve_checkpoint(args.checkpoint)
    model = load_model(checkpoint, args.device).eval()
    generator = None
    if args.device == "cuda":
        from inference import KVGenerator

        model.to(dtype=torch.bfloat16)
        generator = KVGenerator(
            model, temperature=0, compile_decode=False, cuda_graph=False
        )
    chat = Chat()
    conditions = dict(
        checkpoint_sha256=sha(checkpoint),
        generator_sha256=sha(Path(__file__)),
        chat_sha256=sha(Path(__file__).with_name("miniple_sft.py")),
        miniple_revision=subprocess.check_output(
            ["git", "-C", str(ROOT / "miniple-challenge"), "rev-parse", "HEAD"],
            text=True,
        ).strip(),
        prompts_sha256=sha(prompts),
        device=args.device,
        torch=str(torch.__version__),
        max_new_tokens=args.max_new_tokens,
        decoding="greedy",
        dtype=str(model.token_embedding.weight.dtype),
    )
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("x", encoding="utf-8") as file:
        for row in rows:
            text = (
                row["prompt"]
                if args.split == "finale"
                else row["messages"][0]["content"]
            )
            output = generate(
                model, chat, text, args.device, args.max_new_tokens, generator
            )
            print(
                json.dumps({"task_id": row["task_id"], **output, **conditions}),
                file=file,
                flush=True,
            )


if __name__ == "__main__":
    main()
