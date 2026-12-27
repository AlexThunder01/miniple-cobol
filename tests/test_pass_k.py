"""Checks for Pass@k. They need neither a compiler nor PyTorch."""

from itertools import combinations
from pathlib import Path
import json
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from calcola_pass_k import (  # noqa: E402
    ADDITIONS,
    difference,
    pass_at_k,
    read_scores,
    report,
    task_families,
)
from valuta_cobol import LABELS, split_labels  # noqa: E402

TASKS = split_labels("dev-v2.2", LABELS)


def write_scores(folder, solved, **changes):
    """Write one report per answer. solved[i] holds the tasks that answer i solves."""
    for index, tasks in enumerate(solved):
        body = dict(
            split="dev-v2.2",
            scorer_sha256="s",
            cases_sha256="c",
            generation=[{"checkpoint_sha256": "m"}],
            generations_sha256=str(index),
            total=len(TASKS),
            received=len(TASKS),
            exercises=[
                dict(task_id=t, passed=t in tasks, compiled=True) for t in TASKS
            ],
        )
        if index == len(solved) - 1:
            body |= changes
        (folder / f"score-{index:02}.json").write_text(json.dumps(body), encoding="utf-8")


class PassAtK(unittest.TestCase):
    def test_matches_a_count_of_every_choice(self):
        for n in range(1, 8):
            for correct in range(n + 1):
                answers = [True] * correct + [False] * (n - correct)
                for k in range(1, n + 1):
                    choices = [any(c) for c in combinations(answers, k)]
                    self.assertAlmostEqual(
                        pass_at_k(n, correct, k), sum(choices) / len(choices)
                    )

    def test_rejects_impossible_counts(self):
        for n, correct, k in ((10, 11, 1), (10, 1, 11), (10, 1, 0)):
            with self.assertRaises(ValueError):
                pass_at_k(n, correct, k)


class Report(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def test_rates_for_known_outcomes(self):
        addition = next(t for t, r in TASKS.items() if r["family_id"] == ADDITIONS)
        other = next(t for t, r in TASKS.items() if r["family_id"] != ADDITIONS)
        write_scores(self.folder, [{addition, other}] + [{addition}] * 9)
        result = report(self.folder, "dev-v2.2", [1, 5, 10])
        self.assertAlmostEqual(result["pass"]["@1"]["value"], 1.1 / 260)
        self.assertAlmostEqual(result["pass"]["@5"]["value"], 1.5 / 260)
        self.assertAlmostEqual(result["pass"]["@10"]["value"], 2 / 260)
        self.assertAlmostEqual(result["pass_without_additions"]["@5"]["value"], 0.5 / 234)
        self.assertEqual(result["compile"]["@1"]["value"], 1)
        self.assertEqual(result["solved_at_least_once"], 2)

    def test_tasks_without_a_family_count_on_their_own(self):
        families = task_families("finale-v3")
        self.assertEqual(len(families), 100)
        self.assertTrue(all(task == family for task, family in families.items()))
        self.assertEqual(len(set(task_families("dev-v2.2").values())), 105)

    def test_difference_between_two_models(self):
        other = next(t for t, r in TASKS.items() if r["family_id"] != ADDITIONS)
        new, old = self.folder / "new", self.folder / "old"
        for folder, solved in ((new, [{other}] * 2), (old, [{other}, set()])):
            folder.mkdir()
            write_scores(folder, solved)
        rows = difference(new, old, "dev-v2.2", [1, 2])
        self.assertAlmostEqual(rows["pass"]["@1"]["value"], 0.5 / 260)
        self.assertAlmostEqual(rows["pass"]["@2"]["value"], 0)
        self.assertAlmostEqual(rows["compile"]["@1"]["value"], 0)

    def test_rejects_reports_that_do_not_belong_together(self):
        for change in (
            {"generation": [{"checkpoint_sha256": "other"}]},
            {"cases_sha256": "other"},
            {"received": 1},
            {"generations_sha256": "0"},
        ):
            with self.subTest(change):
                write_scores(self.folder, [set(), set()], **change)
                with self.assertRaises(ValueError):
                    read_scores(self.folder)


if __name__ == "__main__":
    unittest.main()
