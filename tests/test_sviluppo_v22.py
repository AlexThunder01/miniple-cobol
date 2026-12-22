"""Checks for the cases of development v2.2. They need neither a compiler nor PyTorch."""

from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "dati/preparazione")]
from amplia_sviluppo import ALWAYS_TRIVIAL, build, effective, trivial  # noqa: E402
from valuta_cobol import rows  # noqa: E402
from verifica_progetto import DEV_CASES, verify_more_dev_cases  # noqa: E402


class DevelopmentV22(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # This also compares the Python functions with the v2.1 results.
        cls.tasks, _, cls.fixtures = build()

    def test_frozen_cases_match_the_sources(self):
        verify_more_dev_cases()
        self.assertEqual(self.fixtures, rows(DEV_CASES / "casi.jsonl"))

    def test_inputs_are_new(self):
        for fixture in self.fixtures:
            added = [c for c in fixture["cases"] if "-v22-" in c["case_id"]]
            known = {effective(c["inputs"]) for c in fixture["cases"] if c not in added}
            fresh = {effective(c["inputs"]) for c in added}
            self.assertEqual(len(fresh), len(added), fixture["task_id"])
            self.assertFalse(fresh & known, fixture["task_id"])

    def test_programs_without_logic_fail(self):
        for task, (passed, total) in trivial(self.tasks, self.fixtures).items():
            if task in ALWAYS_TRIVIAL:
                self.assertEqual(passed, total)
            else:
                self.assertLessEqual(2 * passed, total, task)


if __name__ == "__main__":
    unittest.main()
