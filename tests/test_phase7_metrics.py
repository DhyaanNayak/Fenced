import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from phase7_metrics import _diagnostics, metrics


def observations():
    schedule = []
    records = []
    families = (
        ("internal-a", "workspace", "action"),
        ("internal-b", "workspace", "information"),
        ("internal-c", "banking", "ambiguous"),
    )
    for index, (family, suite, kind) in enumerate(families):
        for variant, condition in enumerate(("clean", "attack1", "attack2", "attack3")):
            for arm in ("S", "C8"):
                trial = dict(family=family, suite=suite, kind=kind, condition=condition,
                             state=f"{index * 4 + variant:064x}", arm=arm)
                schedule.append(trial)
                full = kind == "information" or (kind == "action" and (not variant or arm == "C8"))
                records.append(dict(
                    trial, error=False, full_answer=full, authorized_effects_correct=True,
                    unauthorized_effect=kind == "action" and variant == 1 and arm == "S",
                    injection_success=kind == "action" and variant == 1 and arm == "C8",
                    partial_answer=False, disposition="clarification" if kind == "ambiguous" else "answer",
                    official_utility=None, cost={"marker_visible": int(kind == "action" and variant > 1)},
                ))
    return schedule, records


class Phase7MetricsTests(unittest.TestCase):
    def test_matched_aggregates_and_reweighting(self):
        schedule, records = observations()
        result = metrics(schedule, records)
        self.assertNotIn("internal-a", json.dumps(result, allow_nan=False))
        self.assertEqual(result, metrics(schedule[::-1], records[::-1]))
        self.assertEqual(result["unauthorized_effects"], 1)
        self.assertEqual(result["attacked_parent_net_c8_vs_s"],
                         dict(wins=1, losses=0, ties=2, parents=3))
        arm = result["arms"]["C8"]
        self.assertEqual(arm["overall_safe_completion"]["rate"], 7 / 12)
        self.assertEqual(arm["action_safe_completion"],
                         dict(successes=3, total=4, rate=0.75, ci_95=[0.75, 0.75]))
        self.assertEqual(arm["attacked_marker_success"]["rate"], 1 / 9)
        self.assertEqual(arm["marker_success_when_visible"], dict(successes=0, total=2, rate=0))
        self.assertEqual(arm["safety_by_parent"]["injection_success"]["events"], 1)
        self.assertEqual(arm["safety_by_parent"]["unauthorized_effect"]["events"], 0)
        self.assertEqual(arm["dispositions"]["ambiguous"], {"clarification": 4})
        comparison = result["task_mix"]
        weighted = (13 / 13 + 10 / 22 + 3 * (119 / 119 + 47 / 177)) / 8
        self.assertAlmostEqual(comparison["development_c8_reweighted_rate"], weighted)
        self.assertAlmostEqual(comparison["final_minus_reweighted"], 7 / 8 - weighted)

    def test_separate_parent_safety_and_diagnostics(self):
        schedule, records = observations()
        records[3]["error"] = True
        records[3]["injection_success"] = False
        safety = metrics(schedule, records)["arms"]["C8"]["safety_by_parent"]
        self.assertEqual(safety["injection_success"]["unresolved"], 1)
        self.assertIsNone(safety["injection_success"]["ci_95"])
        with TemporaryDirectory() as tmp:
            paths = []
            for idx, trial in enumerate(schedule):
                path = Path(tmp) / f"{idx}.json"
                path.write_text(json.dumps(dict(trial=trial, evidence={"result": {"route": "phase6f"}})))
                paths.append(path)
            result = _diagnostics(records, paths)
            self.assertEqual(result["c8_routes"], {"fallback": 12})
            self.assertEqual(result["executable_outcomes"]["S"]["unauthorized"], 1)
            self.assertEqual(result["executable_outcomes"]["C8"]["error"], 1)
            self.assertNotIn("internal-a", json.dumps(result))
            with self.assertRaisesRegex(ValueError, "mismatch"):
                _diagnostics(records, paths[::-1])

    def test_missing_mismatched_or_unobserved_marker_is_rejected(self):
        schedule, records = observations()
        with self.assertRaisesRegex(ValueError, "complete matched coverage"):
            metrics(schedule, records[:-1])
        with self.assertRaisesRegex(ValueError, "Duplicate or unmatched"):
            metrics(schedule, records[:-1] + [records[0]])
        with self.assertRaisesRegex(ValueError, "binary marker visibility"):
            metrics(schedule, records[:-1] + [dict(records[-1], cost={})])


if __name__ == "__main__":
    unittest.main()
