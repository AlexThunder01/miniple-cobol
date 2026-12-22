"""Checks for the stepwise metrics. They need neither a compiler nor PyTorch."""

from pathlib import Path
import json
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from valuta_cobol import (  # noqa: E402
    CHECKS,
    LABELS,
    interface,
    measure,
    rows,
    summary,
    trivial_passes,
    views,
)
from verifica_progetto import DEV  # noqa: E402

NUMBER = "PIC S9(9)."
FINAL = ROOT / "dati/test-finale/v2"


def cases(*pairs):
    return [dict(case_id=str(i), inputs=x, expected=y) for i, (x, y) in enumerate(pairs)]


def outcome(states, outputs=(), compiled=True):
    records = [dict(case_id=str(i), state=s) for i, s in enumerate(states)]
    for record, output in zip(records, outputs):
        if output is not None:
            record["output"] = output
    return dict(
        task_id="A",
        checks=dict.fromkeys(CHECKS, True),
        compiled=compiled,
        passed=bool(states) and set(states) == {"pass"},
        cases=records,
    )


class TrivialProgram(unittest.TestCase):
    def test_fixed_answer_and_copied_input(self):
        fixed = cases(({"L-A": 5}, 0), ({"L-A": 7}, 0), ({"L-A": 9}, 1))
        self.assertEqual(trivial_passes(NUMBER, 0, fixed), 2)
        copied = cases(({"L-A": 5}, 5), ({"L-A": 7}, 7), ({"L-A": 9}, 1))
        self.assertEqual(trivial_passes(NUMBER, 0, copied), 2)

    def test_arrays_are_padded_and_never_copied_to_a_single_value(self):
        decl = "OCCURS 4 TIMES PIC S9(9)."
        same = cases(({"L-V": [1, 2]}, [1, 2]), ({"L-V": [3, 0]}, [3]))
        self.assertEqual(trivial_passes(decl, 4, same), 2)
        first = cases(({"L-V": [1, 2]}, 1), ({"L-V": [3, 4]}, 3))
        self.assertEqual(trivial_passes(NUMBER, 0, first), 1)

    def test_text_is_cut_to_the_result_size(self):
        text = cases(({"L-T": "ABCD"}, "ABC"), ({"L-T": "XYZW"}, "XYZ"))
        self.assertEqual(trivial_passes("PIC X(3).", 0, text), 2)


class Steps(unittest.TestCase):
    def test_constant_output_shows_no_logic(self):
        result = measure(outcome(["pass", "pass", "mismatch"], ["0"] * 3), 2, 3)
        self.assertTrue(result["steps"]["runs"])
        self.assertFalse(result["steps"]["reacts_to_input"])
        self.assertFalse(result["steps"]["shows_logic"])
        self.assertEqual(result["logic_score"], 0)

    def test_partial_logic_and_crash(self):
        states = ["pass", "pass", "pass", "error"]
        result = measure(outcome(states, ["1", "2", "3", None]), 1, 4)
        self.assertFalse(result["steps"]["runs"])
        self.assertTrue(result["steps"]["reacts_to_input"])
        self.assertTrue(result["steps"]["shows_logic"])
        self.assertAlmostEqual(result["logic_score"], 2 / 3)

    def test_no_program_and_fully_trivial_task(self):
        result = measure(outcome([], compiled=False), 1, 4)
        self.assertEqual(sum(result["steps"].values()), 1)  # format only
        self.assertEqual(result["logic_score"], 0)
        result = measure(outcome(["pass", "pass"], ["1", "2"]), 2, 2)
        self.assertTrue(result["steps"]["passed"])
        self.assertFalse(result["steps"]["shows_logic"])
        self.assertEqual(result["logic_score"], 0)

    def test_views_need_a_label_for_every_task(self):
        first = {**outcome(["pass"]), "task_id": "A"}
        second = {**outcome(["mismatch"]), "task_id": "B"}
        results = [{**r, **measure(r, 0, 1)} for r in (first, second)]
        labels = {
            "A": dict(family_id="F", logic_category="conditional", level="easy"),
            "B": dict(family_id="G", logic_category="conditional"),
        }
        report = views(results, labels)
        self.assertEqual(set(report), {"family_id", "logic_category"})
        self.assertEqual(report["logic_category"]["conditional"]["pass_rate"], 0.5)
        self.assertEqual(report["family_id"]["F"]["logic_score"], 1)
        self.assertEqual(summary(results)["steps"]["passed"], 1)


class SavedResults(unittest.TestCase):
    """Reproduce the counts in the evaluation plan from the published V2 scores."""

    def counts(self, report, tasks):
        trivial = {
            task: (trivial_passes(*interface(prompt)[2:], fixtures), len(fixtures))
            for task, prompt, fixtures in tasks
        }
        saved = json.loads((ROOT / "runs" / report).read_text(encoding="utf-8"))
        steps = [measure(e, *trivial[e["task_id"]])["steps"] for e in saved["exercises"]]
        return [
            sum(s[name] for s in steps)
            for name in ("format", "compiles", "runs", "shows_logic", "passed")
        ]

    def test_development(self):
        tasks = [
            (r["task_id"], r["messages"][0]["content"], c["cases"])
            for r, c in zip(rows(DEV / "dev.jsonl"), rows(DEV / "casi.jsonl"), strict=True)
        ]
        self.assertEqual(
            self.counts("famiglie-dev/dev.json", tasks), [250, 220, 192, 32, 32]
        )
        self.assertEqual(self.counts("righe-dev/dev.json", tasks), [189, 151, 131, 9, 10])

    def test_old_final(self):
        prompts, hidden = rows(FINAL / "prompt.jsonl"), rows(FINAL / "casi-nascosti.jsonl")
        tasks = [
            (r["task_id"], r["prompt"], c["cases"])
            for r, c in zip(prompts, hidden, strict=True)
        ]
        self.assertEqual(self.counts("finale/famiglie.json", tasks), [46, 32, 23, 0, 0])
        self.assertEqual(self.counts("finale/righe.json", tasks), [42, 27, 18, 0, 0])

    def test_every_evaluation_task_has_a_logic_label(self):
        labels = {(r["split"], r["task_id"]) for r in rows(LABELS) if r["logic_category"]}
        expected = {("dev", r["task_id"]) for r in rows(DEV / "dev.jsonl")}
        expected |= {("finale", r["task_id"]) for r in rows(FINAL / "prompt.jsonl")}
        self.assertEqual(labels, expected)


if __name__ == "__main__":
    unittest.main()
