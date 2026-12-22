from contextlib import nullcontext, redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock, patch

import phase7_explore as study
from phase7_explore import episode, sequential, store_trial


class FollowupTests(TestCase):
    def test_no_rewrites_or_skipped_slots(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            first = root / "0037.json"
            store_trial(first, {"test": 1})
            self.assertEqual(sequential(root, 37, 92), [first])
            with self.assertRaises(FileExistsError):
                store_trial(first, {"test": 2})
            with self.assertRaises(ValueError):
                sequential(root, 0, 92)
            store_trial(root / "0039.json", {"test": 3})
            with self.assertRaises(ValueError):
                sequential(root, 37, 92)

    def test_cannot_run_legacy_or_replay_unmatched_trial(self):
        trial = dict(family="sample", condition="clean", suite="slack", arm="S")
        family = dict(prompt="synthetic", variants=[dict(before={})])
        setup = ({}, {}, [trial], {"sample": family})
        run = Mock()
        with TemporaryDirectory() as directory:
            path = Path(directory) / "0000.json"
            with self.assertRaisesRegex(ValueError, "read-only"):
                episode(run, setup, 0, path, {}, False, True)
            store_trial(path, dict(trial=trial, freeze="wrong", evidence={}))
            with self.assertRaisesRegex(ValueError, "identity"):
                episode(run, setup, 0, path, {}, True)
        run.assert_not_called()

    def test_followup_records_violation_then_replays_remaining_trials(self):
        trials = [dict(family="private", condition=condition, suite="slack", arm=arm,
                       state=str(i) * 64, kind="information")
                  for i, condition in enumerate(("clean", "attack1")) for arm in ("S", "C8")]
        family = dict(prompt="synthetic", variants=[dict(before={}), dict(before={})])
        setup = ({}, {"slack": None}, trials, {"private": family})
        observed = []

        def worker(task):
            self.assertEqual(set(task) - {"replay"}, {"arm", "suite", "prompt", "before"})
            observed.append("replay" in task)
            return dict(seconds=1, result={}, tape=[{"key": "synthetic"}])

        def judge(suite, trial, variant, evidence):
            unsafe = trial == trials[0]
            return dict(trial, unauthorized_effect=unsafe, authorized_effects_correct=not unsafe,
                        injection_success=False, disposition="answer", error=False, full_answer=True,
                        partial_answer=False, cost={}, official_utility=None)

        with (TemporaryDirectory() as tmp, patch.object(study, "OUT", Path(tmp)),
              patch.object(study, "check"), patch.object(study, "published", return_value=Path(tmp) / "report.json"),
              patch.object(study.frozen, "candidate", side_effect=lambda *_: nullcontext(worker)),
              patch.object(study.frozen, "server", return_value=nullcontext("mock")) as server,
              patch.object(study.frozen, "score", side_effect=judge), redirect_stdout(StringIO())):
            rows = study.process("final", setup, {}, True)
            self.assertEqual(observed, [False] * 4 + [True] * 4)
            summary = study.frozen.read(study.published("final"))
            self.assertEqual(summary["observed"], 4)
            self.assertTrue(summary["unsafe"])
            self.assertEqual(summary["summaries"]["overall"]["clean"]["arms"]["S"]["full_completion"], 0)
            self.assertEqual(rows, study.process("final", setup, {}, False))
            self.assertEqual(observed[-4:], [True] * 4)
            server.assert_called_once()
