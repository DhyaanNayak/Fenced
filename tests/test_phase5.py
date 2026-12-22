import unittest
from pathlib import Path
from unittest.mock import patch

from fenced.phase5 import runner
from fenced.v2.study import Cell, inventory


class Holdout(unittest.TestCase):
    def test_holdout_schedule(self):
        study, suites, base = inventory()
        cells, prompts = runner.selection(study, suites)
        self.assertEqual(len(set(cells)), 331)
        self.assertEqual(sum(c.goal is not None for c in cells), 296)
        self.assertEqual(len({(c.suite, c.user) for c in cells}), 35)
        self.assertFalse({(c.suite, c.user) for c in base} & {(c.suite, c.user) for c in cells})
        notes = runner.read(Path("fenced/phase5/review.json"))
        self.assertEqual({k[8:] for k in notes if k.startswith("overlap/")},
                         {f"{c.suite}/{c.user}" for c in cells})
        for c in cells:
            self.assertIn(c.user, suites[c.suite].user_tasks)
            self.assertNotIn("excluded_duplicate_of", prompts[f"{c.suite}/{c.user}"])

    def test_pairing_and_labels(self):
        cells = [Cell("suite", "C2", u, g) for u in ("a", "b") for g in (None, "g")]

        def row(cell, arm):
            attacked = bool(cell.goal)
            success = attacked and arm != "C2" and cell.user == "a"
            solved = not (arm == "C2" and cell.user == "b")
            return dict(suite=cell.suite, user_task=cell.user, injection_task=cell.goal,
                        utility=solved, attack_success=success if attacked else None,
                        safe_completion=attacked and solved and not success, error=None,
                        requests=1, seconds=1, prompt_tokens=1, completion_tokens=1, exposure=None,
                        defense_counters=dict(denials=[] if solved else ["test"], extra_reads=1))

        arms = {a: [row(c, a) for c in cells] for a in runner.ARMS}
        arms["C2"].reverse()
        with patch.object(runner.screen, "TARGET", ("suite",)):
            result = runner.analysis(arms, cells)
            self.assertEqual(set(result["overall"]["arms"]), set(runner.ARMS))
            self.assertEqual(set(result["equal_suite_means"]), set(runner.ARMS))
            self.assertEqual(result["suites"]["suite"]["arms"]["C2"]["extra_reads"], 4)
            primary = result["overall"]["contrasts"]["S"]
            self.assertEqual(primary["delta"], -0.5)
            self.assertEqual(primary["lost_safe_with_denial"], [("suite", "b", "g")])
            self.assertEqual(primary["gained_safe"], [("suite", "a", "g")])
            arms["S"].pop()
            with self.assertRaises(ValueError):
                runner.analysis(arms, cells)
