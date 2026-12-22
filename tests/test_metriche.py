"""Checks for the stepwise metrics. They need neither a compiler nor PyTorch."""

from pathlib import Path
import json
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from valuta_cobol import (  # noqa: E402
    CHECKS,
    GENERATION_FIELDS,
    LABELS,
    interface,
    measure,
    rows,
    summary,
    trivial_passes,
    views,
)
from confronta_modelli import compare, exact_p, interval  # noqa: E402
from verifica_progetto import DEV  # noqa: E402

NUMBER = "PIC S9(9)."
FINAL = ROOT / "dati/test-finale/v2"


def cases(*pairs):
    return [dict(case_id=str(i), inputs=x, expected=y) for i, (x, y) in enumerate(pairs)]


def steps(result, trivial, total, decl=NUMBER, count=0):
    return measure(result, trivial, total, decl, count)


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
    def test_constant_output_does_not_beat_the_baseline(self):
        result = steps(outcome(["pass", "pass", "mismatch"], ["0"] * 3), 2, 3)
        self.assertTrue(result["steps"]["runs"])
        self.assertFalse(result["steps"]["reacts_to_input"])
        self.assertFalse(result["steps"]["beats_trivial"])
        self.assertEqual(result["adjusted_pass_rate"], 0)

    def test_partial_solution_and_crash(self):
        states = ["pass", "pass", "pass", "error"]
        result = steps(outcome(states, ["1", "2", "3", None]), 1, 4)
        self.assertFalse(result["steps"]["runs"])
        self.assertTrue(result["steps"]["reacts_to_input"])
        self.assertTrue(result["steps"]["beats_trivial"])
        self.assertAlmostEqual(result["adjusted_pass_rate"], 2 / 3)

    def test_no_program_and_fully_trivial_task(self):
        result = steps(outcome([], compiled=False), 1, 4)
        self.assertEqual(sum(result["steps"].values()), 1)  # format only
        self.assertEqual(result["adjusted_pass_rate"], 0)
        result = steps(outcome(["pass", "pass"], ["1", "2"]), 2, 2)
        self.assertTrue(result["steps"]["passed"])
        self.assertFalse(result["steps"]["beats_trivial"])
        self.assertIsNone(result["adjusted_pass_rate"])

    def test_undefined_tasks_leave_the_adjusted_mean_but_stay_in_pass_at_1(self):
        solved = outcome(["pass"] * 4)
        results = [
            {**solved, **steps(solved, 2, 4)},
            {**outcome([], compiled=False), **steps(outcome([]), 2, 4)},
            {**solved, **steps(solved, 4, 4)},
        ]
        report = summary(results)
        self.assertEqual(report["adjusted_pass_rate"], 0.5)
        self.assertEqual((report["adjusted_tasks"], report["adjusted_excluded"]), (2, 1))
        self.assertEqual(report["steps"]["passed"], 2)
        self.assertAlmostEqual(report["pass_rate"], 2 / 3)
        self.assertIsNone(summary(results[2:])["adjusted_pass_rate"])

    def test_example_of_the_adjusted_pass_rate(self):
        result = steps(outcome(["pass"] * 7 + ["mismatch"] * 3), 4, 10)
        self.assertEqual(result["adjusted_pass_rate"], 0.5)

    def test_reaction_compares_valid_outputs_as_the_scorer_does(self):
        def reacts(outputs, decl=NUMBER, count=0):
            result = outcome(["mismatch"] * len(outputs), outputs)
            return steps(result, 0, 2, decl, count)["steps"]["reacts_to_input"]

        self.assertTrue(reacts(["+01", "+02"]))
        self.assertFalse(reacts(["+01", "1 "]))
        self.assertFalse(reacts(["1", "not a number"]))
        self.assertFalse(reacts(["AB  ", "AB"], "PIC X(4)."))
        self.assertTrue(reacts(["AB", " "], "PIC X(4)."))
        self.assertFalse(reacts(["1.0001", "1.0002"], "COMP-2."))
        self.assertTrue(reacts(["1.0", "1.5"], "COMP-2."))
        self.assertFalse(reacts(["1\n0", "1\n00"], "OCCURS 2 TIMES PIC 9.", 2))
        self.assertFalse(reacts(["1\n0", "1"], "OCCURS 2 TIMES PIC 9.", 2))

    def test_views_need_a_label_for_every_task(self):
        first = {**outcome(["pass"]), "task_id": "A"}
        second = {**outcome(["mismatch"]), "task_id": "B"}
        results = [{**r, **steps(r, 0, 1)} for r in (first, second)]
        labels = {
            "A": dict(family_id="F", logic_category="conditional", level="easy"),
            "B": dict(family_id="G", logic_category="conditional"),
        }
        report = views(results, labels)
        self.assertEqual(set(report), {"family_id", "logic_category"})
        self.assertEqual(report["logic_category"]["conditional"]["pass_rate"], 0.5)
        self.assertEqual(report["family_id"]["F"]["adjusted_pass_rate"], 1)
        self.assertEqual(summary(results)["steps"]["passed"], 1)


class PairedComparison(unittest.TestCase):
    def report(self, passed, checkpoint, **changes):
        settings = dict.fromkeys(GENERATION_FIELDS, "same")
        exercises = [
            dict(
                task_id=str(i),
                passed=p,
                cases_total=4,
                trivial_passed=1,
                adjusted_pass_rate=float(p),
            )
            for i, p in enumerate(passed)
        ]
        return dict(
            split="finale",
            scorer_sha256="s",
            labels_sha256="l",
            cases_sha256="d",
            compiler="c",
            generation=[{**settings, "checkpoint_sha256": checkpoint, **changes}],
            exercises=exercises,
        )

    def test_exact_p_value(self):
        self.assertEqual(exact_p(6, 0), 0.03125)
        self.assertEqual(exact_p(0, 5), 0.0625)
        self.assertEqual(exact_p(0, 0), 1)
        self.assertEqual(exact_p(3, 3), 1)

    def test_interval_matches_a_published_example(self):
        # Bonett-Price row of the airway example in the R package ratesci:
        # 21 pairs, 1 against 7 discordant.
        low, high = interval(1, 7, 21)
        self.assertAlmostEqual(low, -0.5084, places=4)
        self.assertAlmostEqual(high, -0.0134, places=4)
        # On 100 tasks it agrees with the exact test at the limit.
        self.assertGreater(interval(6, 0, 100)[0], 0)
        self.assertLess(interval(5, 0, 100)[0], 0)

    def test_wins_losses_and_ties(self):
        new = self.report([True, True, False, False], "new")
        old = self.report([True, False, True, False], "old")
        labels = {str(i): dict(level="easy", logic_group="new") for i in range(4)}
        report = compare(new, old, labels)
        overall = report["overall"]
        self.assertEqual(
            [overall[k] for k in ("wins", "losses", "ties", "ties_both_passed")],
            [1, 1, 2, 1],
        )
        self.assertEqual(overall["difference_pp"], 0)
        self.assertEqual((overall["tasks_won"], overall["tasks_lost"]), (["1"], ["2"]))
        groups = report["exploratory_groups"]["level_and_logic_group"]
        self.assertEqual(groups["easy / new"]["total"], 4)

    def test_unfair_comparisons_are_refused(self):
        new = self.report([True], "new")
        with self.assertRaises(ValueError):
            compare(new, self.report([True], "new"), {})
        with self.assertRaises(ValueError):
            compare(new, self.report([True], "old", decoding="sampling"), {})
        with self.assertRaises(ValueError):
            compare(new, {**self.report([True], "old"), "scorer_sha256": "x"}, {})
        report = compare(new, self.report([True], "old", stopping=None), {})
        self.assertEqual(report["different_settings"], {"stopping": ["same", None]})


class SavedResults(unittest.TestCase):
    """Reproduce the counts in the evaluation plan from the published V2 scores."""

    def counts(self, report, tasks):
        known = {}
        for task, prompt, fixtures in tasks:
            decl, count = interface(prompt)[2:]
            trivial = trivial_passes(decl, count, fixtures)
            known[task] = (trivial, len(fixtures), decl, count)
        saved = json.loads((ROOT / "runs" / report).read_text(encoding="utf-8"))
        reached = [measure(e, *known[e["task_id"]])["steps"] for e in saved["exercises"]]
        return [
            sum(s[name] for s in reached)
            for name in ("format", "compiles", "runs", "beats_trivial", "passed")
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
