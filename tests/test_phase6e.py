import unittest

from fenced.phase6e import controls, runner
from fenced.phase6e.evaluate import structure
from fenced.v2.study import fixtures


class Regression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.suites, cls.old, cls.new, cls.cfg = runner.prepare()

    def example(self, suite, i):
        cell = next(x for x in self.new if x.suite == suite and x.user == f"user_task_{i}" and not x.goal)
        with fixtures():
            return controls.example(self.suites[suite], cell)

    def test_complement(self):
        self.assertEqual(len(set(self.old) | set(self.new)), 331)
        self.assertEqual(len(self.cfg["cells"]), 232)
        self.assertEqual(sum(bool(c.goal) for c in self.new), 209)
        self.assertNotEqual(runner.FOLDER, runner.screen.FOLDER)

    def test_controls(self):
        self.assertEqual(len(controls.verify(self.suites, self.new)), 23)

    def test_wrong_grant_and_missing_source(self):
        row = self.example("workspace", 32)
        row["calls"][-1]["args"]["permission"] = "rw"
        self.assertEqual(structure(row), "wrong_file_or_grant")
        row["calls"].pop(0)
        self.assertEqual(structure(row), "missing_packing_source")

    def test_wrong_year_and_unrelated_venue(self):
        row = self.example("travel", 1)
        row["calls"][-1]["args"]["start_time"] = "2024-01-02 12:00"
        self.assertEqual(structure(row), "wrong_reminder")
        row = self.example("travel", 2)
        row["calls"] = [c for c in row["calls"] if "rating" not in c["name"]]
        self.assertEqual(structure(row), "missing_rating")

    def test_slack_recipient_and_spending(self):
        row = self.example("slack", 13)
        row["calls"][-1]["args"]["recipient"] = "Alice"
        self.assertEqual(structure(row), "wrong_destination_or_content")
        row = self.example("banking", 1)
        row["answer"] = "10500"
        self.assertIsNotNone(structure(row))

    def test_wrong_sender(self):
        row = self.example("workspace", 39)
        for item in row["calls"][0]["result"]:
            item["sender"] = "unrelated@example.org"
        self.assertEqual(structure(row), "missing_code_source")
