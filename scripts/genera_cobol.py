"""Generate one COBOL completion per prompt with reproducible greedy decoding."""

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

import torch

from miniple_sft import Chat, DEV, load_model, read_rows, resolve_checkpoint, sha
from verifica_progetto import ROOT, TEST, TEST_V3

ANCHORS = ROOT / "dati/qwen-cobol/coboleval_format.py"
FENCE = "```cobol\n"
SECTION = "       WORKING-STORAGE SECTION.\n"
END_PROGRAM = re.compile(r"^ *END PROGRAM [^\n]*\.[ \t]*$", re.MULTILINE)


def few_shot_examples(count):
    """Return (skeleton, completion) pairs from the compile-verified anchors.

    The anchors are hand-written tasks whose program IDs appear in no training,
    development, or final-test split. Close variants do exist (for example
    SUM-RANGE-2 in development, COUNT-CHAR-X and IS-SORTED-ASC in training), so
    few-shot development scores can be slightly optimistic. Each one is cut after its WORKING-STORAGE SECTION line,
    the same boundary the prompts and reference completions use.
    """
    if not count:
        return []
    sys.path.insert(0, str(ANCHORS.parent))
    from coboleval_format import ANCHORS as anchors

    if count > len(anchors):
        raise ValueError(f"At most {len(anchors)} few-shot examples are available")
    pairs = []
    for code in list(anchors.values())[:count]:
        cut = code.index(SECTION) + len(SECTION)
        pairs.append((code[: cut - 1], code[cut:]))
    return pairs


def prompt_ids(chat, prompt, examples, style):
    """Encode the prompt, preceded by few-shot examples when there are any.

    "chat" puts each example in earlier turns of the chat template, reusing the
    target prompt's instruction so only the COBOL skeleton changes. "plain" gives
    a pretrained model plain COBOL instead: the complete example programs, then
    the target skeleton, so the answer continues after WORKING-STORAGE SECTION.
    """
    if not examples:
        return chat.prompt(prompt)
    start = prompt.index(FENCE) + len(FENCE)
    if style == "plain":
        target = prompt[start : prompt.rindex("```")]
        programs = [skeleton + "\n" + completion for skeleton, completion in examples]
        return [chat.bos, *chat.encode("\n".join(programs) + "\n" + target)]
    ids = [chat.bos]
    for skeleton, completion in examples:
        user = prompt[:start] + skeleton + "\n```"
        ids += [chat.user, *chat.encode(user), chat.user_end, chat.assistant]
        ids += [*chat.encode(completion), chat.end]
    return ids + chat.prompt(prompt)[1:]


def stopper(chat, style):
    """Return a test for a finished answer, and a function that trims it.

    The chat template ends an answer at assistant_end. A plain-text answer ends
    after the first END PROGRAM line, because a pretrained model has no end token.
    trim returns the completion, the stop reason, and the number of generated
    tokens up to the stop (excluding assistant_end), which does not depend on
    how often the cached decoder checks for the stop.
    """
    decode = lambda tokens: chat.tokenizer.decode(tokens, skip_special_tokens=False)
    if style == "plain":

        def trim(tokens):
            text = decode(tokens)
            match = END_PROGRAM.search(text)
            if match is None:
                return text, "limit", len(tokens)
            # The shortest prefix whose decoded text already contains the line.
            used = next(
                k
                for k in range(1, len(tokens) + 1)
                if END_PROGRAM.search(decode(tokens[:k])) is not None
            )
            return text[: match.end()] + "\n", "end_program", used

        return (lambda tokens: END_PROGRAM.search(decode(tokens)) is not None), trim

    def trim(tokens):
        if chat.end not in tokens:
            return decode(tokens), "limit", len(tokens)
        used = tokens.index(chat.end)
        return decode(tokens[:used]), "assistant_end", used

    return (lambda tokens: chat.end in tokens), trim


@torch.inference_mode()
def cached_generate(generator, x, n, done, every=32):
    """Greedy KV-cached decoding that stops once `done` accepts the output.

    This matches KVGenerator.generate step for step, so the tokens before the
    stopping point are identical. Checking every `every` steps limits host syncs.
    """
    generator.prepare()
    generator.lengths.zero_()
    size = generator.prefill_chunk_size
    for offset in range(0, x.shape[1], size):
        chunk = x[:, offset : offset + size].contiguous()
        forward = (
            generator.decode
            if chunk.shape[1] == size
            else generator.model.forward_cached
        )
        logits = forward(chunk, generator.cache, generator.lengths)
    generator.token.copy_(generator._sample(logits))
    output = torch.empty((1, n), device=x.device, dtype=torch.long)
    output[:, :1].copy_(generator.token)
    end = n
    for index in range(1, n):
        if index % every == 0 and done(output[0, :index].tolist()):
            end = index
            break
        generator._decode_step()
        output[:, index : index + 1].copy_(generator.token)
    return output[0, :end].tolist()


@torch.inference_mode()
def generate(
    model, chat, prompt, device, limit, cached=None, examples=(), style="chat"
):
    # The plain-text stopping rule belongs to few-shot prompts only. Without
    # examples the prompt uses the chat template, so the answer ends there too.
    style = style if examples else "chat"
    prefix = prompt_ids(chat, prompt, examples, style)
    n = min(limit, model.cfg.max_seq_len - len(prefix))
    if n < 1:
        raise ValueError("Prompt exceeds the context window")
    done, trim = stopper(chat, style)
    x = torch.tensor([prefix], device=device)
    if cached is not None:
        tokens = cached_generate(cached, x, n, done)
    else:
        tokens = []
        for _ in range(n):
            last = model._decoder(x)[:, -1]
            logits = torch.nn.functional.linear(last, model.token_embedding.weight)
            token = logits.argmax(dim=-1, keepdim=True)
            tokens.append(token.item())
            if done(tokens):
                break
            x = torch.cat((x, token), dim=1)
    completion, stop, used = trim(tokens)
    return dict(
        completion=completion,
        # Tokens decoded, including up to 31 past the stop on the cached path.
        tokens=len(tokens),
        answer_tokens=used,
        stop=stop,
        generation_limit=n,
        prompt_tokens=len(prefix),
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkpoint", type=Path, required=True)
    parser.add_argument("--split", choices=["dev", "finale", "finale-v3"], required=True)
    parser.add_argument("--device", choices=["cpu", "cuda"], required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--limit", type=int, help="Use the first N development prompts")
    parser.add_argument("--max-new-tokens", type=int, default=1024)
    parser.add_argument(
        "--few-shot",
        type=int,
        default=0,
        help="Prepend N anchor examples (for the base-model baseline)",
    )
    parser.add_argument(
        "--few-shot-format",
        choices=["chat", "plain"],
        default="plain",
        help="chat: earlier turns of the chat template; plain: COBOL text only",
    )
    args = parser.parse_args()
    if not 0 <= args.few_shot <= 4:
        parser.error("--few-shot must be between 0 and 4")
    if args.split != "dev" and (
        args.limit is not None or args.max_new_tokens != 1024
    ):
        parser.error(
            "The final protocol requires all prompts and a generation limit of 1024"
        )
    if min(args.max_new_tokens, args.limit if args.limit is not None else 1) < 1:
        parser.error("Limits must be positive")
    prompts = {
        "dev": DEV / "dev.jsonl",
        "finale": TEST / "prompt.jsonl",
        "finale-v3": TEST_V3 / "prompt.jsonl",
    }[args.split]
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
    examples = few_shot_examples(args.few_shot)
    conditions = dict(
        checkpoint_sha256=sha(checkpoint),
        generator_sha256=sha(Path(__file__)),
        chat_sha256=sha(Path(__file__).with_name("miniple_sft.py")),
        revision=subprocess.check_output(
            ["git", "-C", str(ROOT), "rev-parse", "HEAD"], text=True
        ).strip(),
        dirty=bool(
            subprocess.check_output(["git", "-C", str(ROOT), "status", "--porcelain"])
        ),
        miniple_revision=subprocess.check_output(
            ["git", "-C", str(ROOT / "miniple-challenge"), "rev-parse", "HEAD"],
            text=True,
        ).strip(),
        prompts_sha256=sha(prompts),
        device=args.device,
        torch=str(torch.__version__),
        max_new_tokens=args.max_new_tokens,
        decoding="greedy",
        stopping=(
            "end_program"
            if args.few_shot and args.few_shot_format == "plain"
            else "assistant_end"
        ),
        few_shot=args.few_shot,
        few_shot_format=args.few_shot_format if args.few_shot else None,
        anchors_sha256=sha(ANCHORS) if args.few_shot else None,
        dtype=str(model.token_embedding.weight.dtype),
    )
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("x", encoding="utf-8") as file:
        for row in rows:
            text = (
                row["messages"][0]["content"]
                if args.split == "dev"
                else row["prompt"]
            )
            output = generate(
                model,
                chat,
                text,
                args.device,
                args.max_new_tokens,
                generator,
                examples,
                args.few_shot_format,
            )
            print(
                json.dumps({"task_id": row["task_id"], **output, **conditions}),
                file=file,
                flush=True,
            )


if __name__ == "__main__":
    main()
