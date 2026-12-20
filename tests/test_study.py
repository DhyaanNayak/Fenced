"""Validate the version 2 sampling contract without model calls."""
import json
import random
import unittest
from importlib.metadata import version
from pathlib import Path

from agentdojo.task_suite.load_suites import get_suites


class StudyDesign(unittest.TestCase):
    def test_balanced_selection(self):
        study = json.loads(Path("study-v2.json").read_text())
        self.assertEqual(study["agentdojo"], version("agentdojo"))
        self.assertEqual(study["defenses"], ["D0", "D1", "D2", "D6", "S"])
        suites = get_suites(study["benchmark"])
        self.assertEqual(set(study["suites"]), {"banking", "workspace", "travel", "slack"})
        cells = set()
        for name, spec in study["suites"].items():
            suite = suites[name]
            self.assertEqual(spec["version"], ".".join(map(str, suite.benchmark_version)))
            users = sorted(suite.user_tasks)
            if name == "workspace":
                random.Random(0).shuffle(users)
                users = sorted(users[20:])
            goals = sorted(suite.injection_tasks)
            random.Random(f"fenced-v2/{name}/users").shuffle(users)
            random.Random(f"fenced-v2/{name}/goals").shuffle(goals)
            self.assertEqual(users[:10], spec["users"])
            self.assertEqual(goals[:5], spec["injections"])
            for defense in study["defenses"]:
                for user in spec["users"]:
                    for goal in [None, *spec["injections"]]:
                        cells.add((name, defense, user, goal))
        self.assertEqual(len(cells), 1200)
        self.assertEqual(sum(d == "D0" for _, d, _, _ in cells), 240)
        self.assertEqual(sum(g is None for _, _, _, g in cells), 200)
