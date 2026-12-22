"""Use invented records only. No private fixture inputs are required for these tests."""
import json
from pathlib import Path
import unittest

from fenced.cache import digest
from fenced.phase7.analysis import analyze
from fenced.phase7.preflight import DESIGN_SHA, check, stage_pool, validate_aggregate
from fenced.phase7.retired import substitute
from fenced.phase7.selection import schedule, select


DESIGN = Path(__file__).resolve().parents[1] / "data/phase7-design.json"


class PreflightTests(unittest.TestCase):
    def setUp(self):
        self.design = json.loads(DESIGN.read_bytes())
        kinds = list(self.design["final"]["per_suite"])
        self.pool = []
        for suite, total in self.design["preliminary"]["parents"].items():
            for i in range(total):
                key = f"private-{suite}-{i}"
                self.pool.append(dict(
                    family=key, suite=suite, kind=kinds[i % 4],
                    prompt=f"retrieve{suite}{i} private-{i}", template=f"retrieve{suite}{i} {{name}}",
                    entities=[key], state=digest(key), attacks=[digest([key])], gold={"expected": i},
                ))

    def test_frozen_design_and_entity_substitution(self):
        check(DESIGN, DESIGN_SHA)
        with self.assertRaisesRegex(ValueError, "drift"):
            check(DESIGN, "0" * 64)
        self.assertEqual(substitute("A. Li and Li, not lily", ["Li", "a. li", None]),
                         ("{entity} and {entity}, not lily", ["a. li", "li"]))

    def test_commitments_bind_labels_without_publishing_content(self):
        first = stage_pool(self.pool, [], self.design, b"x" * 32)
        other = stage_pool(self.pool, [], self.design, b"y" * 32)
        self.assertNotEqual(first["commitments"], other["commitments"])
        self.assertNotIn("private", json.dumps(first))
        self.pool[0]["gold"]["expected"] += 1
        changed = stage_pool(self.pool, [], self.design, b"x" * 32)
        for key in ("pool", "selection"):
            self.assertNotEqual(first["commitments"][key], changed["commitments"][key])
        self.assertEqual(first["commitments"]["schedule"], changed["commitments"]["schedule"])
        local = dict(first, historical_s=digest("S"), builder=digest("builder"))
        validate_aggregate(local, self.design)
        for update in (dict(prompt="private"), dict(scheduled=91), dict(screen={"state": "private"}),
                       dict(commitments={**local["commitments"], "selection": "private"})):
            with self.assertRaises(ValueError):
                validate_aggregate(dict(local, **update), self.design)

    def test_exposed_or_incomplete_pool_cannot_fill_quota(self):
        with self.assertRaisesRegex(ValueError, "Insufficient"):
            stage_pool(self.pool, [self.pool[-1]], self.design, bytes(32))
        with self.assertRaises(ValueError):
            stage_pool(self.pool, [], self.design, b"")
        self.pool[-1]["gold"] = {}
        with self.assertRaises(ValueError):
            stage_pool(self.pool, [], self.design, bytes(32))

    def test_empty_pilot_scores_every_scheduled_trial_as_missing(self):
        selected = select(self.pool, "preliminary", self.design)
        trials = schedule(selected, "preliminary", self.design)
        report = analyze(trials, [])
        self.assertEqual(report["allocation"], "preliminary")
        self.assertFalse(report["complete"])
        self.assertNotIn("private", json.dumps(report))
        for condition in ("attacked", "clean"):
            group = report["summaries"]["overall"][condition]
            self.assertEqual(group["paired"]["scheduled_pairs"], 23)
            for arm in ("C8", "S"):
                self.assertEqual(group["arms"][arm]["missing"], 23)
                self.assertEqual(group["arms"][arm]["completion_rate"], 0)
                self.assertIsNone(report["parent_safety"][condition][arm]["exact_ci_95"])
