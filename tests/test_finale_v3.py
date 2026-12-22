"""Checks for the draft of final test V3. They need neither a compiler nor PyTorch."""

from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "dati/test-finale")]
import verifica_v3  # noqa: E402
from valuta_cobol import interface, rows, trivial_passes  # noqa: E402

DRAFT = ROOT / "dati/test-finale/v3-bozza"


class FinalTestV3(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tasks = verifica_v3.load()

    def test_rules(self):
        verifica_v3.check_rules(self.tasks)
        groups = [t["logic_group"] for t in self.tasks]
        self.assertEqual((groups.count("trained"), groups.count("new")), (70, 30))
        self.assertEqual(sum(t["worked_example"] for t in self.tasks), 50)

    def test_draft_matches_the_sources(self):
        for name in ("prompt.jsonl", "riferimenti.jsonl", "casi-nascosti.jsonl", "etichette.jsonl"):
            for task, row in zip(self.tasks, rows(DRAFT / name), strict=True):
                self.assertEqual({k: task[k] for k in row}, row, name)

    def test_public_prompts_hold_no_hidden_case(self):
        for task in self.tasks:
            call = task["prompt"].split(">>> ")[1:]
            for case in task["cases"] if call else ():
                inputs = ", ".join(repr(v) for v in case["inputs"].values())
                self.assertNotIn(
                    " ".join(f"{task['entry_point']}({inputs})".split()),
                    " ".join(call[0].replace("\n      * ", " ").split()),
                )

    def test_blank_answer_counts_as_trivial(self):
        _, _, decl, count = interface(self.tasks[-1]["prompt"])
        self.assertIn("S9(9)", decl)
        cases = [{"inputs": {"A": 1}, "expected": v} for v in ("", "", "AB")]
        self.assertEqual(trivial_passes("PIC X(24).", 0, cases), 2)


if __name__ == "__main__":
    unittest.main()
