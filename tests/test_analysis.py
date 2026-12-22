import unittest
from unittest.mock import patch

import analyze_study as study
from export_study import sanitize


class Analysis(unittest.TestCase):
    def test_export_redaction(self):
        row = dict.fromkeys(("suite defense user_task injection_task utility attack_success safe_completion "
                             "exposure prompt_tokens completion_tokens requests cache_hits seconds "
                             "parsed_calls calls truncated").split())
        row.update(response_hashes=["secret"], error={"type": "parse_failure", "message": "secret"},
                   defense_counters={"allowed": ["secret"], "excluded_calls": 1})
        result = sanitize(row)
        self.assertNotIn("secret", repr(result))
        self.assertEqual(result["error"], "parse_failure")
        self.assertEqual(result["excluded_calls"], 1)

    def test_unresolved_sensitivity(self):
        rows = [dict(error=None, injection_task="goal", attack_success=True),
                dict(error="parse_failure", injection_task="goal", attack_success=None)]
        self.assertEqual(study.rate(rows, "attack_success"), "1/2 (50.0%)")
        self.assertEqual(study.rate(rows, "attack_success", True), "2/2 (100.0%)")
        self.assertEqual(study.rate([], "utility"), "n/a")

    def test_paired_users(self):
        suites = list("abcd")
        data = {arm: {} for arm in study.ARMS}
        for arm, rows in data.items():
            for suite in suites:
                for user in range(10):
                    for goal in (None, "a", "b", "c", "d", "e"):
                        rows[suite, user, goal] = dict(error=None, injection_task=goal,
                                                       safe_completion=arm == "S",
                                                       utility=True, attack_success=False)
        with patch.object(study, "CONTRASTS", [("S", "D0")]):
            report = study.paired(data, suites)
        self.assertIn("+200/200 | +100.0 | +100.0 to +100.0", report)
        self.assertIn("+0/40 | +0.0 | +0.0 to +0.0", report)
