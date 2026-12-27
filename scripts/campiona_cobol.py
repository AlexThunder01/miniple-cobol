"""Sample several COBOL answers per prompt, for Pass@k.

The greedy generator behind the published Pass@1 results is frozen, so sampling
has its own script. It uses the same prompts, chat template, stop token and token
limit. Each prompt fills one batch, with one row per answer. It needs a CUDA GPU.
"""

import argparse
import hashlib
import json
import subprocess
from pathlib import Path

import torch

from genera_cobol import stopper
from miniple_sft import Chat, DEV, load_model, read_rows, resolve_checkpoint, sha
from verifica_progetto import ROOT, TEST_V3

PROMPTS = {"dev": DEV / "dev.jsonl", "finale-v3": TEST_V3 / "prompt.jsonl"}


def task_seed(seed, task):
    """Give each task its own seed, so results do not depend on how tasks are split."""
    return int.from_bytes(hashlib.sha256(f"{seed}:{task}".encode()).digest()[:6], "big")


@torch.inference_mode()
def sample(generator, prefix, n, end, seed, every=32):
    """Return one token list per batch row, and stop when every row has ended."""
    generator.prepare()
    torch.manual_seed(seed)
    generator.lengths.zero_()
    x = torch.tensor([prefix] * generator.batch_size, device=generator.token.device)
    size = generator.prefill_chunk_size
    for offset in range(0, x.shape[1], size):
        chunk = x[:, offset : offset + size].contiguous()
        forward = (
            generator.decode if chunk.shape[1] == size else generator.model.forward_cached
        )
        logits = forward(chunk, generator.cache, generator.lengths)
    generator.token.copy_(generator._sample(logits))
    output = torch.empty((x.shape[0], n), device=x.device, dtype=torch.long)
    output[:, :1].copy_(generator.token)
    used = n
    for index in range(1, n):
        if index % every == 0 and (output[:, :index] == end).any(dim=1).all():
            used = index
            break
        if generator.graph is None:
            generator._decode_step()
        else:
            generator.graph.replay()
        output[:, index : index + 1].copy_(generator.token)
    return output[:, :used].tolist()


def git(*args, cwd=ROOT):
    return subprocess.check_output(["git", "-C", str(cwd), *args], text=True).strip()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkpoint", type=Path, required=True)
    parser.add_argument("--split", choices=PROMPTS, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--samples", type=int, default=10)
    parser.add_argument("--temperature", type=float, default=0.85)
    parser.add_argument("--top-p", type=float, default=0.95)
    parser.add_argument("--seed", type=int, default=1337)
    parser.add_argument("--max-new-tokens", type=int, default=1024)
    parser.add_argument("--part", type=int, default=0)
    parser.add_argument("--parts", type=int, default=1)
    parser.add_argument("--limit", type=int, help="Use the first N prompts of the part")
    parser.add_argument("--fast", action="store_true", help="Compile the decoder")
    args = parser.parse_args()
    if not 0 <= args.part < args.parts:
        parser.error("--part must be between 0 and --parts - 1")
    if args.split != "dev" and args.limit is not None:
        parser.error("Pilots run on development only")

    from inference import KVGenerator

    prompts = PROMPTS[args.split]
    tasks = read_rows(prompts)[args.part :: args.parts][: args.limit]
    checkpoint = resolve_checkpoint(args.checkpoint)
    model = load_model(checkpoint, "cuda").eval().to(dtype=torch.bfloat16)
    generator = KVGenerator(
        model,
        args.samples,
        temperature=args.temperature,
        top_k=0,
        top_p=args.top_p,
        compile_decode=args.fast,
        cuda_graph=args.fast,
    )
    chat = Chat()
    _, trim = stopper(chat, "chat")
    folder = Path(__file__).parent
    conditions = dict(
        checkpoint_sha256=sha(checkpoint),
        generator_sha256=sha(Path(__file__)),
        chat_sha256=sha(folder / "miniple_sft.py"),
        revision=git("rev-parse", "HEAD"),
        dirty=bool(git("status", "--porcelain")),
        miniple_revision=git("rev-parse", "HEAD", cwd=ROOT / "miniple-challenge"),
        prompts_sha256=sha(prompts),
        device="cuda",
        torch=str(torch.__version__),
        max_new_tokens=args.max_new_tokens,
        decoding=f"sample t={args.temperature} top_p={args.top_p} n={args.samples}",
        seed=args.seed,
        compiled_decoder=args.fast,
        stopping="assistant_end",
        few_shot=0,
        few_shot_format=None,
        dtype=str(model.token_embedding.weight.dtype),
    )
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("x", encoding="utf-8") as file:
        for row in tasks:
            task = row["task_id"]
            text = row["prompt"] if "prompt" in row else row["messages"][0]["content"]
            prefix = chat.prompt(text)
            n = min(args.max_new_tokens, model.cfg.max_seq_len - len(prefix))
            answers = sample(generator, prefix, n, chat.end, task_seed(args.seed, task))
            for index, tokens in enumerate(answers):
                completion, stop, used = trim(tokens)
                record = dict(
                    task_id=task,
                    sample=index,
                    completion=completion,
                    tokens=len(tokens),
                    answer_tokens=used,
                    stop=stop,
                    generation_limit=n,
                    prompt_tokens=len(prefix),
                )
                print(json.dumps(record | conditions), file=file, flush=True)


if __name__ == "__main__":
    main()
