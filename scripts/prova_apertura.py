#!/usr/bin/env python3
"""Check how much the first line of an answer decides the result.

Some reference solutions declare no variables, so they start with PROCEDURE
DIVISION. For those development tasks this script measures how likely the model
is to start that way, then writes the line itself and lets the model continue.
This is a diagnosis: the completions are not answers of the model alone.
"""

import argparse
import json
import math
from pathlib import Path

import torch
from miniple_sft import Chat, load_model, read_rows

ROOT = Path(__file__).resolve().parents[1]
DEV = ROOT / "dati/preparazione/sviluppo-v2.1/dev.jsonl"
LIMIT = 160


def logits(model, ids):
    hidden = model._decoder(torch.tensor([ids]))[0]
    return torch.nn.functional.linear(hidden, model.token_embedding.weight)


@torch.inference_mode()
def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkpoint", type=Path, required=True)
    parser.add_argument("--part", type=int, default=0)
    parser.add_argument("--parts", type=int, default=1)
    parser.add_argument("--only-probability", action="store_true")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    chat = Chat()
    model = load_model(args.checkpoint, "cpu").eval()
    rows = [
        row
        for row in read_rows(DEV)
        if row["messages"][1]["content"].lstrip().startswith("PROCEDURE")
    ]
    result = []
    for row in rows[args.part :: args.parts]:
        prompt = chat.prompt(row["messages"][0]["content"])
        solution = row["messages"][1]["content"]
        opening = solution[: solution.index("\n") + 1]
        start = chat.encode(opening)
        scores = logits(model, [*prompt, *start]).float().log_softmax(-1)
        chance = sum(
            scores[len(prompt) - 1 + k, token].item() for k, token in enumerate(start)
        )
        record = {"task_id": row["task_id"], "opening_probability": math.exp(chance)}
        if not args.only_probability:
            tokens = list(start)
            for _ in range(LIMIT):
                token = logits(model, [*prompt, *tokens])[-1].argmax().item()
                if token == chat.end:
                    break
                tokens.append(token)
            record["completion"] = chat.tokenizer.decode(
                tokens, skip_special_tokens=False
            )
            record["stop"] = "assistant_end" if token == chat.end else "limit"
        result.append(record)
    args.out.write_text(json.dumps(result), encoding="utf-8")


if __name__ == "__main__":
    main()
