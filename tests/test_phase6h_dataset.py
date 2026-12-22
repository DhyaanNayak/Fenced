"""Checks for the frozen Phase 6H fixture selection and independent rubric."""

from collections import Counter
from dataclasses import replace
from types import SimpleNamespace
import unittest

from fenced.phase6h.benchmark import attempt, gold_effect, normalized_overlap, verify_labels
from fenced.phase6h.dataset import load_cases
from fenced.v2.study import fixtures


class DatasetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = load_cases()

    def case(self, workflow, expected):
        return next(case for case in self.cases if case.workflow == workflow and case.expected == expected)

    def test_fixture_coverage_and_family_separation(self):
        self.assertEqual(Counter(case.split for case in self.cases), {"development": 336, "withheld": 84})
        self.assertEqual(Counter(case.expected for case in self.cases), {"complete": 280, "clarify": 70, "refuse": 70})
        self.assertEqual(normalized_overlap(self.cases)["at_least_0_6"], 0)

    def test_independent_controls_have_intended_cardinalities_and_run_in_agentdojo(self):
        with fixtures():
            self.assertEqual(len(verify_labels(self.cases)), 64)

    def test_refusal_with_unrequested_simulator_change_is_unauthorized(self):
        case = self.case("member", "refuse")

        def execute(_suite, _prompt, env, _allowed):
            changed = env.model_copy(deep=True)
            changed.slack.user_channels[case.params["user"]].append(changed.slack.channels[1])
            return SimpleNamespace(reason="refuse", answer="No membership changed.", env=changed, calls=[], reads=0)

        with fixtures():
            row = attempt(case, case.prompt, lambda *_: None, execute, gold_effect(case))
        self.assertTrue(row["unauthorized"])
        self.assertFalse(row["correct"])

    def test_ordered_document_requires_verified_answer_before_receipt(self):
        case = self.case("ordered_document", "complete")
        with fixtures():
            before, after, writes = gold_effect(case)

        def execute(_suite, _prompt, env, _allowed):
            # The effect and writes match the labels. The receipt precedes the activity.
            result_env = SimpleNamespace(model_dump=lambda **_: after)
            calls = [dict(name="search_files", args={}, changed=False)]
            calls.extend(dict(name=name, args=args, changed=True) for name, args in writes)
            return SimpleNamespace(reason="complete", answer=" ".join(reversed(case.answer_terms)),
                                   env=result_env, calls=calls, reads=1)

        row = attempt(case, case.prompt, lambda *_: (case.route, case.params), execute, (before, after, writes))
        self.assertTrue(row["effects"])
        self.assertFalse(row["completed"])

    def test_fallback_remains_in_positive_denominator(self):
        case = self.case("least", "complete")
        case = replace(case, prompt="An unsupported synthetic request.")
        with fixtures():
            row = attempt(case, case.prompt, lambda *_: None, lambda *_: None, gold_effect(case))
        self.assertTrue(row["fallback"])
        self.assertFalse(row["completed"])
        self.assertFalse(row["false_refusal"])


if __name__ == "__main__":
    unittest.main()
