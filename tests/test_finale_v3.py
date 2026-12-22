"""Checks for final test V3. They need neither a compiler nor PyTorch."""

from itertools import combinations
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "dati/test-finale")]
import verifica_v3  # noqa: E402
from valuta_cobol import interface, rows, trivial_passes  # noqa: E402

FROZEN = ROOT / "dati/test-finale/v3"


def last_record(data, n, gap):
    """Raise the record after every gain, even one below GAP."""
    kept, best = 0, None
    for value in data[:n]:
        kept += best is None or value >= best + gap
        best = value if best is None else max(best, value)
    return kept


def greedy_split(data, n):
    boxes = [0, 0]
    for weight in sorted(data[:n], reverse=True):
        boxes[boxes.index(min(boxes))] += weight
    return abs(boxes[0] - boxes[1])


def best_trade(data, n, _):
    return max([0, *(b - a for a, b in combinations(data[:n], 2))])


def closest_pair(data, n, _):
    return min([abs(a - b) for a, b in combinations(data[:n], 2)], default=0)


# Programs that ignore the special rule of a task, with the most hidden cases
# each may pass. Most of them solve a simpler training task.
SHORTCUTS = {
    "RECORD-JUMPS": (last_record, 11),
    "ABOVE-AVERAGE": (
        lambda d, n: sum(v for v in d[:n] if v > int(sum(d[:n]) / max(n, 1))),
        11,
    ),
    "SPLIT-BILL": (lambda total, people, _: total // people, 4),
    "ZIGZAG-TOTAL": (lambda d, n: sum(d[:n:2]) - sum(d[1:n:2]), 4),
    "SPACED-PAIR": (closest_pair, 4),
    "EXTREME-GAP": (lambda d, n, _: max(d[:n]) - min(d[:n]) if n else 0, 4),
    "REST-DAY-TRADES": (best_trade, 4),
    "RECENT-PAGES": (lambda d, n, _: len(set(d[:n])), 4),
    "EVEN-SPLIT": (greedy_split, 8),
}


class FinalTestV3(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tasks = verifica_v3.load()

    def test_rules(self):
        verifica_v3.check_rules(self.tasks)
        groups = [t["logic_group"] for t in self.tasks]
        self.assertEqual((groups.count("trained"), groups.count("new")), (70, 30))
        self.assertEqual(sum(t["worked_example"] for t in self.tasks), 50)

    def test_frozen_export_matches_the_sources(self):
        for name in ("prompt.jsonl", "riferimenti.jsonl", "casi-nascosti.jsonl", "etichette.jsonl"):
            for task, row in zip(self.tasks, rows(FROZEN / name), strict=True):
                split = row.pop("split", None)
                self.assertEqual(split, "finale-v3" if name == "etichette.jsonl" else None)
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

    def test_shortcuts_pass_few_cases(self):
        tasks = {t["task_id"]: t for t in self.tasks}
        for name, (shortcut, limit) in SHORTCUTS.items():
            passed = sum(
                shortcut(*case["inputs"].values()) == case["expected"]
                for case in tasks["FT3-" + name]["cases"]
            )
            with self.subTest(name, passed=passed):
                self.assertLessEqual(passed, limit)

    def test_blank_answer_counts_as_trivial(self):
        _, _, decl, count = interface(self.tasks[-1]["prompt"])
        self.assertIn("S9(9)", decl)
        cases = [{"inputs": {"A": 1}, "expected": v} for v in ("", "", "AB")]
        self.assertEqual(trivial_passes("PIC X(24).", 0, cases), 2)


if __name__ == "__main__":
    unittest.main()
