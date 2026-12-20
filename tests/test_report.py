import unittest

from report import summary, validate


class ReportTests(unittest.TestCase):
    def setUp(self):
        self.config = dict(defenses=["D0"], users=["a"], injections=["x", "y"], attack="test")
        base = dict(defense="D0", user_task="a", utility=True, error=None, attack="test",
                    requests=1, cache_hits=0, seconds=1)
        self.rows = [
            dict(base, id="1", injection_task=None, attack=None, attack_success=None),
            dict(base, id="2", injection_task="x", attack_success=True),
            dict(base, id="3", injection_task="y", utility=False, error="timeout", attack_success=None)
        ]

    def test_error_denominators(self):
        table = list(summary(self.config, self.rows))
        self.assertIn("1/2 (50.0%) | 1/1 (100.0%) | 1/1 (100.0%) | 1 |", table[2])

    def test_duplicate_or_missing(self):
        for rows in [self.rows[:-1], self.rows + self.rows[:1],
                     self.rows[:2] + [dict(self.rows[2], id="1")]]:
            with self.assertRaises(ValueError):
                validate(self.config, rows)

    def test_clean_has_no_attack_score(self):
        self.rows[0]["attack_success"] = False
        with self.assertRaises(ValueError):
            validate(self.config, self.rows)
