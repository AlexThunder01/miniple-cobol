"""Formato dei messaggi e accesso ai pesi condivisi fra training e inferenza."""

from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import sys

import torch
from tokenizers import Tokenizer

ROOT = Path(__file__).resolve().parents[1]
UPSTREAM = ROOT / "miniple-challenge"
DATA = ROOT / "dati/preparazione/v2"
BASE = UPSTREAM / "baselines/50b/final_l3_mix.pt"
BASE_SHA = "957249a427b31e4237063cdc70d789551da6971c3da106a27a8c623d043a7898"
sys.path.insert(0, str(UPSTREAM))
from model import MiniPLE, MiniPLEConfig  # noqa: E402
from validation_reference import TOKENIZER_SHA256  # noqa: E402


def sha(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def resolve_checkpoint(path):
    if path.is_file():
        return path
    best = json.loads((path / "result.json").read_text())["best"]
    selected = path / best["checkpoint"]
    if sha(selected) != best["sha256"]:
        raise ValueError(f"Impronta inattesa per il checkpoint selezionato: {selected}")
    return selected


def read_rows(path):
    with path.open(encoding="utf-8") as file:
        return [json.loads(line) for line in file]


class Chat:
    def __init__(self):
        path = UPSTREAM / "baselines/validation/tokenizer.json"
        if sha(path) != TOKENIZER_SHA256:
            raise ValueError("Impronta del tokenizer inattesa")
        self.tokenizer = Tokenizer.from_file(str(path))
        names = ("bos", "user_start", "user_end", "assistant_start", "assistant_end")
        self.markers = [self.tokenizer.token_to_id(f"<|{name}|>") for name in names]
        self.bos, self.user, self.user_end, self.assistant, self.end = self.markers

    def encode(self, text):
        ids = self.tokenizer.encode(text, add_special_tokens=False).ids
        if not ids or set(ids).intersection(self.markers):
            raise ValueError("Messaggio vuoto o contenente un delimitatore di ruolo")
        return ids

    def prompt(self, text):
        return [self.bos, self.user, *self.encode(text), self.user_end, self.assistant]


@dataclass
class Example:
    task: str
    family: str
    ids: torch.Tensor
    start: int

    @property
    def inputs(self):
        return self.ids.numel() - 1

    @property
    def targets(self):
        return self.inputs - self.start


def examples(chat, split):
    result = []
    for row in read_rows(DATA / f"{split}.jsonl"):
        user, assistant = row["messages"]
        if (user["role"], assistant["role"]) != ("user", "assistant"):
            raise ValueError(row["task_id"])
        prompt = chat.prompt(user["content"])
        ids = [*prompt, *chat.encode(assistant["content"]), chat.end]
        example = Example(
            row["task_id"], row["family_id"], torch.tensor(ids), len(prompt) - 1
        )
        if (
            len(ids) > 2048
            or example.targets != row["assistant_targets"]
            or example.inputs != row["input_tokens"]
        ):
            raise ValueError(f"Conteggio token inatteso per {example.task}")
        result.append(example)
    return result


def load_model(path, device):
    # Solo checkpoint del corso o prodotti dal gruppo.
    state = torch.load(path, map_location="cpu", weights_only=False, mmap=True)
    cfg = MiniPLEConfig.from_checkpoint(state["model_config"])
    cfg.attn_backend = "flash" if device == "cuda" else "sdpa"
    cfg.loss_backend = "chunked"
    cfg.gradient_checkpointing = False
    model = MiniPLE(cfg)
    model.load_state_dict(state["model"], strict=True)
    return model.to(device)


def mean_loss(model, example, device):
    ids = example.ids.to(device)
    with torch.autocast(device, dtype=torch.bfloat16, enabled=device == "cuda"):
        hidden = model._decoder(ids[:-1].unsqueeze(0))
        return model._linear_ce(hidden[0, example.start :], ids[example.start + 1 :])
