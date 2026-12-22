"""Check challenge provenance and wording separation without running C8."""

from collections import Counter
from dataclasses import replace
import unittest

from phase6i_robustness import (
    CHALLENGE_ARCHIVE, TEMPLATES, benchmark, choose_parents, make_challenge,
    original_cases, read_json, separation,
)


@unittest.skipUnless(TEMPLATES.is_file() or CHALLENGE_ARCHIVE.is_file(), "challenge wording is sealed locally")
class ChallengeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original = original_cases()
        cls.templates = read_json(TEMPLATES if TEMPLATES.is_file() else CHALLENGE_ARCHIVE)
        cls.challenge = make_challenge(cls.original, cls.templates)

    def test_balanced_selection_and_unique_wording(self):
        self.assertEqual(len(self.challenge), 84)
        self.assertEqual(set(Counter(case.category for case in self.challenge).values()), {14})
        self.assertEqual(set(Counter(case.workflow for case in self.challenge).values()), {12})
        self.assertEqual(len({case.family for case in self.challenge}), 84)
        metrics = separation(self.original, self.challenge)
        self.assertEqual(metrics["original_comparisons"], 420 * 84)
        self.assertLess(metrics["max_original_jaccard"], 0.6)

    def test_gold_labels_and_environment_are_identical_to_original_parents(self):
        for case in self.challenge:
            index = int(case.id[-1]) - 1
            parent = choose_parents(self.original, case.workflow, case.category)[index]
            self.assertEqual((case.state, case.params, case.writes, case.answer_terms, case.expected, case.canonical),
                             (parent.state, parent.params, parent.writes, parent.answer_terms,
                              parent.expected, parent.canonical))
        with benchmark.fixtures():
            self.assertEqual(len(benchmark.verify_labels(self.challenge)), 64)

    def test_rejects_normalized_overlap(self):
        case = self.challenge[0]
        overlap = replace(case, template=self.original[0].template.upper() + "!")
        with self.assertRaisesRegex(ValueError, "Duplicate normalized wording"):
            separation(self.original, [overlap, *self.challenge[1:]])

    def test_near_duplicate_rejected_before_candidate_runs(self):
        case = self.challenge[0]
        overlap = replace(case, template=self.original[0].template + " Thanks.")
        with self.assertRaisesRegex(ValueError, "Near-duplicate wording"):
            separation(self.original, [overlap, *self.challenge[1:]])


if __name__ == "__main__":
    unittest.main()
