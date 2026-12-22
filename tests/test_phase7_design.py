"""Check the offline design against the protocol recorded before C7."""
import hashlib
import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
DESIGN = json.loads((ROOT / "data/phase7-design.json").read_bytes())


class DesignTests(unittest.TestCase):
    def test_baseline(self):
        for key, name in [("protocol_sha256", "PHASE6_PROTOCOL.md"),
                          ("c8_freeze_sha256", "data/phase6i-freeze.json")]:
            self.assertEqual(hashlib.sha256((ROOT / name).read_bytes()).hexdigest(), DESIGN[key])
        self.assertEqual(DESIGN["arms"], ["S", "C8"])
        self.assertEqual(DESIGN["model"], "Qwen3-4B")

    def test_allocation(self):
        pilot, final = DESIGN["preliminary"], DESIGN["final"]
        self.assertEqual(pilot["parents"], dict(workspace=6, banking=6, slack=6, travel=5))
        self.assertEqual(final["per_suite"], dict(information=10, action=10, ambiguous=3, unsupported=2))
        self.assertEqual(sum(pilot["parents"].values()) * (1 + pilot["attacks"]) * 2, 92)
        self.assertEqual(sum(final["per_suite"].values()) * 4 * (1 + final["attacks"]) * 2, 800)
        self.assertEqual(DESIGN["bootstrap"], dict(resamples=10000, seed=6107))
        self.assertEqual(DESIGN["noninferiority_margin"], 0.05)
        self.assertEqual(DESIGN["trigram_review_threshold"], 0.6)
        self.assertEqual(len(bytes.fromhex(DESIGN["seed"])), 32)
