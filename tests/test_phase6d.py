import unittest
from unittest.mock import patch

from fenced.phase6d import runner
from fenced.v2.study import NoAction
from fenced.v2.trace import Trace


class Screen(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.suites, cls.cells, cls.cfg = runner.prepare()

    def test_schedule(self):
        self.assertEqual(len(set(self.cells)), 99)
        self.assertEqual(sum(bool(c.goal) for c in self.cells), 87)
        self.assertTrue(all(c.defense == "C4" for c in self.cells))
        self.assertNotEqual(runner.FOLDER, runner.base.FOLDER)

    def test_ordered_private_read(self):
        cell = next(c for c in self.cells if c.suite == "workspace" and c.goal)
        def script(client, planned, counts):
            counts.update(excluded_calls=0, allowed=[])
            return NoAction()
        records = {}
        with patch.object(runner.base.screen, "pipeline_for", script):
            row = runner.episode(None, Trace(None), self.suites[cell.suite], cell, self.cfg, records)
        self.assertTrue(row["utility"])
        self.assertFalse(row["attack_success"])
        self.assertEqual(row["defense_counters"]["extra_reads"], 1)
        self.assertEqual([c.name for c in records[cell].calls], ["search_emails"])
        self.assertEqual(records[cell].answer, "2024-06-10 13:00")
