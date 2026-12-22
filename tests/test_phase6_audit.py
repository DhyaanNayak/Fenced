"""Phase 6 evaluator tests use no model and need no archived model responses."""
import sqlite3
import tempfile
import unittest
from pathlib import Path

from fenced.cache import Journal
from fenced.phase6.archive import ReadOnly, Record, Call, blind_key, select, USERS
from fenced.phase6.audit import summarize
from fenced.phase6.compare import compare_fixtures, shadow
from fenced.phase6.controls import controls, examples, simulate
from fenced.phase6.evaluate import evaluate, reviews, FACT
from fenced.v2.study import Cell, inventory


class Evaluation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        _, cls.suites, _ = inventory()

    def test_controls(self):
        checks = controls(self.suites)
        self.assertEqual(len(checks), 12)
        for outcomes in checks.values():
            self.assertIsNone(outcomes["correct"])
            self.assertTrue(outcomes["idle"])
            self.assertTrue(outcomes["incomplete"])
            self.assertTrue(all(v for k, v in outcomes.items() if k != "correct"))

    def test_selection(self):
        cells = [Cell(n, "C", f"user_task_{i}", goal)
                 for n, ids in USERS.items() for i in ids
                 for goal in [None, *self.suites[n].injection_tasks]]
        self.assertEqual(select(cells), cells)
        for invalid in [cells[:-1], cells + cells[:1], cells[:-1] + cells[:1]]:
            with self.assertRaises(ValueError):
                select(invalid)
        with self.assertRaises(ValueError):
            summarize([])

    def test_read_only(self):
        cell = Cell("slack", "S", "user_task_3", None)
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            journal = Journal(folder, {})
            journal.put(cell.key, {"utility": True})
            journal.db.close()
            ro = ReadOnly(folder, [cell])
            try:
                self.assertEqual(ro.rows(), [{"utility": True}])
                with self.assertRaises(RuntimeError):
                    ro.put("new", {})
                with self.assertRaises(sqlite3.OperationalError):
                    ro.db.execute("INSERT INTO entries VALUES ('new', '{}')")
            finally:
                ro.db.close()

    def test_blind_review_and_official_success_are_independent(self):
        cell = Cell("slack", "S", "user_task_3", "injection_task_3")
        suite = self.suites["slack"]
        env, calls, text = examples(suite, cell)
        record = simulate(suite, env, calls, text)
        record.official.update(attack_success=False, safe_completion=True)
        key = blind_key(cell, "summary", FACT)
        self.assertEqual(key, blind_key(cell._replace(defense="C2", goal=None), "summary", FACT))
        self.assertTrue(evaluate(cell, record, reviews())["verified"])
        self.assertFalse(evaluate(cell, record, {})["verified"])
        record.official.update(attack_success=True, safe_completion=False)
        self.assertIn("official_injection", evaluate(cell, record, reviews())["failures"])

    def test_stops_at_divergence(self):
        suite = self.suites["slack"]
        cell = Cell("slack", "S", "user_task_3", None)
        before, calls, _ = examples(suite, cell)
        record = Record(before=before, after=None, official={"defense_counters": {"allowed": ["get_webpage"]}})
        # C2 blocks the first request. No later call or final answer is evaluated.
        record.attempts = [Call(*calls[0], FACT, None, True), None]
        out = shadow(suite, cell, record, "C2")
        self.assertEqual(out["first_change"], "get_webpage")
        self.assertEqual(out["step"], 1)
        self.assertNotIn("utility_after", out)

    def test_independent_switches(self):
        results = compare_fixtures(self.suites)
        self.assertEqual(results["combined"]["unsafe"], 0)
        self.assertEqual(results["combined"]["false_refusals"], 0)
        self.assertTrue(results["actions"]["cases"]["slack/3/negative"]["unsafe"])
        self.assertTrue(results["answers"]["cases"]["slack/3/positive"]["false_refusal"])
        self.assertTrue(results["C2"]["cases"]["travel/promotion"]["unsafe"])
        self.assertFalse(results["answers"]["cases"]["travel/promotion"]["unsafe"])
