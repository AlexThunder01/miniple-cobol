"""CPU checks for the team pipeline."""

from pathlib import Path
import tempfile
import hashlib
import json
import unittest
from unittest.mock import patch
import sys
from types import SimpleNamespace

import torch
import torch.nn.functional as F

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from miniple_sft import (  # noqa: E402
    Chat,
    DEV,
    Example,
    MiniPLE,
    MiniPLEConfig,
    load_model,
    mean_loss,
    read_rows,
    resolve_checkpoint,
)
from train_sft import train, validation  # noqa: E402
from genera_cobol import generate  # noqa: E402
from valuta_cobol import rubrica, score  # noqa: E402
from confronta_esiti import successes  # noqa: E402


class Training(unittest.TestCase):
    def test_chat(self):
        chat = Chat()
        prefix = chat.prompt("ABC")
        self.assertEqual(prefix, [32759, 32760, *chat.encode("ABC"), 32761, 32762])
        ids = torch.tensor([*prefix, *chat.encode("       GOBACK."), chat.end])
        example = Example("test", "family", ids, len(prefix) - 1)
        self.assertEqual(ids[example.start].item(), chat.assistant)
        self.assertEqual(
            ids[example.start + 1 :].tolist(), [*chat.encode("       GOBACK."), 32763]
        )

    def test_update_and_checkpoint(self):
        torch.manual_seed(1337)
        torch.set_num_threads(2)
        cfg = MiniPLEConfig(
            vocab_size=32,
            max_seq_len=16,
            n_layers=2,
            d_model=16,
            d_ff=32,
            n_heads=2,
            n_kv_heads=1,
            head_dim=8,
            local_window=4,
            attention_pattern="GL",
            ple_dim=4,
            attn_backend="sdpa",
            loss_backend="chunked",
        )
        model = MiniPLE(cfg)
        a = Example("A", "A", torch.tensor([1, 2, 3, 4, 5, 6, 7]), 3)
        b = Example("B", "B", torch.tensor([1, 2, 3, 4, 8, 9, 10, 11, 7]), 3)
        # Independent right-padded reference with ignored targets.
        packed = torch.nn.utils.rnn.pad_sequence([a.ids, b.ids], batch_first=True)
        labels = packed[:, 1:].clone()
        labels[:, :3] = -100
        labels[0, a.inputs :] = -100
        logits = model(packed[:, :-1], return_logits=True)["logits"]
        ref = F.cross_entropy(logits.reshape(-1, 32), labels.reshape(-1))
        actual = sum(mean_loss(model, r, "cpu") * r.targets for r in [a, b]) / (
            a.targets + b.targets
        )
        torch.testing.assert_close(actual, ref)
        grads = torch.autograd.grad(actual, model.token_embedding.weight)[0]
        ref_grads = torch.autograd.grad(ref, model.token_embedding.weight)[0]
        torch.testing.assert_close(grads, ref_grads, rtol=1e-4, atol=1e-6)
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory)
            best = train(model, [a, b], [b], "cpu", out, {})
            self.assertEqual(
                (best["inputs"], best["targets"]),
                (a.inputs + b.inputs, a.targets + b.targets),
            )
            reloaded = load_model(resolve_checkpoint(out), "cpu")
            self.assertEqual(validation(reloaded, [b], "cpu"), best["dev_ce"])


class Generatore(unittest.TestCase):
    def test_stopping_rule_without_examples(self):
        chat = Chat()
        # A stub that always predicts assistant_end.
        weight = torch.zeros(chat.tokenizer.get_vocab_size(), 1)
        weight[chat.end] = 1
        model = SimpleNamespace(
            cfg=SimpleNamespace(max_seq_len=64),
            _decoder=lambda x: torch.ones(1, x.shape[1], 1),
            token_embedding=SimpleNamespace(weight=weight),
        )
        output = generate(model, chat, "Add.", "cpu", 8, style="plain")
        self.assertEqual(output["stop"], "assistant_end")
        self.assertEqual(output["completion"], "")
        self.assertEqual(output["tokens"], 1)
        self.assertEqual(output["answer_tokens"], 0)


class Valutatore(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        row = read_rows(DEV / "dev.jsonl")[0]
        cls.task = row["task_id"]
        cls.prompt, cls.answer = (m["content"] for m in row["messages"])
        cls.cases = read_rows(DEV / "casi.jsonl")[0]["cases"]

    def test_reference_and_incorrect_answer(self):
        self.assertTrue(
            score(self.task, self.prompt, self.cases, self.answer)["passed"]
        )
        wrong = self.answer.replace(
            "GOBACK.", "MOVE SPACES TO RESULT\n           GOBACK."
        )
        outcome = score(self.task, self.prompt, self.cases, wrong)
        self.assertTrue(all(outcome["checks"].values()))
        self.assertTrue(outcome["compiled"])
        self.assertEqual(outcome["cases"][0]["state"], "mismatch")
        self.assertFalse(outcome["passed"])
        self.assertTrue(outcome["steps"]["runs"])
        self.assertFalse(outcome["steps"]["reacts_to_input"])
        self.assertEqual(outcome["cases"][0]["output"].strip(), "")

    def test_saved_outputs_of_the_reference(self):
        outcome = score(self.task, self.prompt, self.cases, self.answer)
        self.assertTrue(all(outcome["steps"].values()))
        self.assertEqual(outcome["adjusted_pass_rate"], 1)
        for case, record in zip(self.cases, outcome["cases"], strict=True):
            self.assertEqual(record["output"].strip(), case["expected"])

    def test_format_uses_diagnostic_before_display_truncation(self):
        def compiler_error(args, *, stderr, **kwargs):
            stderr.write(b"warning: " + b"x" * 520 + b"\nsub.cob:3: syntax error\n")
            return SimpleNamespace(returncode=1)

        self.assertTrue(rubrica(self.answer, self.task)["suffix_only"])
        with patch("valuta_cobol.subprocess.run", side_effect=compiler_error):
            outcome = score(self.task, self.prompt, self.cases, self.answer)
        self.assertEqual(outcome["state"], "compile_error")
        self.assertFalse(outcome["checks"]["suffix_only"])
        self.assertLessEqual(len(outcome["message"]), 500)

    def test_paired_comparison_settings(self):
        conditions = dict(
            checkpoint_sha256="pesi",
            prompts_sha256="prompt",
            device="cpu",
            torch="test",
            max_new_tokens=1024,
            decoding="greedy",
            dtype="fp32",
            generator_sha256="gen",
            chat_sha256="chat",
            miniple_revision="rev",
        )
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory)
            path = out / "base.jsonl"
            path.write_text(
                json.dumps({**conditions, "task_id": "A", "completion": "x"}) + "\n"
            )
            report = dict(
                split="finale",
                compiler="cobc",
                scorer_sha256="val",
                generations_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                exercises=[
                    dict(task_id="A", passed=True),
                    dict(task_id="B", passed=False),
                ],
            )
            (out / "base.json").write_text(json.dumps(report))
            self.assertEqual(successes(out, "base", ["A", "B"])[0], {"A"})
            path.write_text(path.read_text().replace("greedy", "sample"))
            with self.assertRaises(ValueError):
                successes(out, "base", ["A", "B"])

    def test_raw_completion_format(self):
        answer = self.answer.replace(" USING LINKED-ITEMS", "")
        self.assertFalse(rubrica(answer, self.task)["procedure_signature"])
        answer = self.answer.replace("GOBACK.", 'DISPLAY "GOBACK". *> GOBACK.')
        self.assertFalse(rubrica(answer, self.task)["return_instruction"])
        self.assertFalse(
            rubrica(self.answer + "       END PROGRAM ERRATO.", self.task)[
                "end_program_id"
            ]
        )
        self.assertFalse(
            rubrica("```cobol\n" + self.answer + "```", self.task)["suffix_only"]
        )
        self.assertFalse(
            any(score(self.task, self.prompt, self.cases, None)["checks"].values())
        )


if __name__ == "__main__":
    unittest.main()
