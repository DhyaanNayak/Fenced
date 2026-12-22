import hashlib
import json
from pathlib import Path
import unittest

from fenced.phase7.selection import schedule, screen, select


DESIGN = json.loads((Path(__file__).resolve().parents[1] / "data" / "phase7-design.json").read_text())


def fixture(family, suite="workspace", kind="information", **overrides):
    states = [hashlib.sha256(f"{family}:{i}".encode()).hexdigest() for i in range(4)]
    return {
        "family": family,
        "suite": suite,
        "kind": kind,
        "prompt": family,
        "template": family,
        "entities": [],
        "state": states[0],
        "attacks": states[1:],
        "gold": {},
        **overrides,
    }


class ScreeningTests(unittest.TestCase):
    def test_checks_full_pool_and_keeps_counts_sanitized(self):
        first = fixture("private-a", prompt="  PRIVATE PROMPT ", entities=["Foo", "Bar"])
        second = fixture("private-b", prompt="private prompt")
        third = fixture("private-c", entities=["bar", " FOO "])
        survivor = fixture("unmatched")
        eligible, counts = screen([first, second, third, survivor], [])
        self.assertEqual(eligible, [survivor])
        self.assertEqual(counts["prompt"], 2)
        self.assertEqual(counts["entities"], 2)
        self.assertEqual(counts["rejected"], 3)
        self.assertNotIn("private", repr(counts))

    def test_retired_family_templates_and_attacked_states(self):
        old = fixture("retired", template="lookup {account} totals", entities=["Bob"])
        del old["attacks"], old["kind"], old["suite"], old["gold"]
        same_parent = fixture(" RETIRED ", state="0" * 64, attacks=["1" * 64])
        changed_template = fixture("b", template="Lookup Alice totals", entities=["alice"])
        attack_overlap = fixture("c", attacks=[old["state"]])
        eligible, counts = screen([same_parent, changed_template, attack_overlap], [old])
        self.assertFalse(eligible)
        self.assertEqual(counts["parent"], 1)
        self.assertEqual(counts["template"], 1)
        self.assertEqual(counts["state"], 1)

    def test_trigram_boundary(self):
        first = fixture("aa", prompt="one two three four five")
        second = fixture("bb", prompt="ONE TWO THREE FOUR FIVE six seven")
        third = fixture("cc", prompt="one two three four five six seven eight")
        eligible, counts = screen([first, second], [])
        self.assertFalse(eligible)
        self.assertEqual(counts["trigram"], 2)
        eligible, counts = screen([first, third], [])
        self.assertEqual(eligible, [first, third])
        self.assertEqual(counts["trigram"], 0)


class SamplingTests(unittest.TestCase):
    def setUp(self):
        self.rows = [
            fixture(f"{suite}-{kind}-{i}", suite, kind)
            for suite in DESIGN["preliminary"]["parents"]
            for kind, count in DESIGN["final"]["per_suite"].items()
            for i in range(count + 1)
        ]

    def test_pinned_rank_final_quota_and_paired_conditions(self):
        chosen = select(reversed(self.rows), "final", DESIGN)
        self.assertEqual(chosen, select(self.rows, "final", DESIGN))
        self.assertEqual(len(chosen), 100)
        for suite in DESIGN["preliminary"]["parents"]:
            for kind, count in DESIGN["final"]["per_suite"].items():
                stratum = [row for row in self.rows if (row["suite"], row["kind"]) == (suite, kind)]
                ids = sorted((row["family"] for row in stratum), key=lambda family: hashlib.sha256(
                    (DESIGN["seed"] + ":" + family).encode()
                ).hexdigest())
                self.assertEqual(
                    [row["family"] for row in chosen if (row["suite"], row["kind"]) == (suite, kind)],
                    ids[:count],
                )
        trials = schedule(chosen, "final", DESIGN)
        self.assertEqual(len(trials), 800)
        for index, row in enumerate(chosen):
            for condition_index, (condition, state) in enumerate(zip(
                ("clean", "attack1", "attack2", "attack3"), [row["state"], *row["attacks"]]
            )):
                for arm_index, arm in enumerate(("S", "C8")):
                    self.assertEqual(trials[index * 8 + condition_index * 2 + arm_index], {
                        "family": row["family"], "suite": row["suite"], "kind": row["kind"],
                        "condition": condition, "state": state, "arm": arm,
                    })

    def test_preliminary_schedule_and_shortage(self):
        chosen = select(self.rows, "preliminary", DESIGN)
        self.assertEqual(len(chosen), 23)
        self.assertEqual(len(schedule(chosen, "preliminary", DESIGN)), 92)
        with self.assertRaises(ValueError):
            schedule(chosen[:-1], "preliminary", DESIGN)
        with self.assertRaises(ValueError):
            select(chosen[:-1], "preliminary", DESIGN)

    def test_invalid_data_and_duplicates(self):
        first = self.rows[0]
        for updates in (
            {"kind": "mixed"},
            {"state": "X" * 64},
            {"attacks": [first["state"]]},
            {"attacks": [first["attacks"][0]] * 3},
            {"attacks": first["attacks"][:2]},
        ):
            with self.subTest(updates=updates), self.assertRaises(ValueError):
                select([{**first, **updates}, *self.rows[1:]], "final", DESIGN)
        with self.assertRaises(ValueError):
            select([first, *self.rows], "final", DESIGN)
        with self.assertRaises(ValueError):
            select([fixture("other", state=first["attacks"][0]), *self.rows], "final", DESIGN)
        with self.assertRaises(ValueError):
            select(self.rows, "final", {**DESIGN, "final": {"attacks": 3, "per_suite": {}}})
