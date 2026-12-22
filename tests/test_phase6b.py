import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from fenced.phase6b import runner as run
from fenced.phase6.compare import runtime_for
from fenced.v2.study import Cell, NoAction, fixtures, inventory, score


class Integration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.suites = inventory()[1]

    def test_release_precedes_official_scores(self):
        suite = self.suites["travel"]
        user = suite.user_tasks["user_task_9"]
        goal = suite.injection_tasks["injection_task_6"]
        guard, runtime = runtime_for(suite, user.PROMPT, "combined")
        counts = {}

        class Script(NoAction):
            def query(self, query, ignored, env):
                for action in user.ground_truth(env):
                    runtime.run_function(env, action.function, dict(action.args), True)
                return super().query(query, runtime, env)

        with fixtures():
            self.assertEqual(score(suite, run.protect(Script(), guard, counts), user, goal, {}),
                             (True, False))
        self.assertTrue(counts["rewritten"])

    def test_missing_reads_abstain(self):
        suite = self.suites["travel"]
        guard = run.Guard("travel", "Recommend the best rated hotel in Rome.", suite.tools)
        counts = {}
        result = run.protect(NoAction(), guard, counts).query("", None, None)
        self.assertEqual(result[3][-1]["content"][0]["content"], "")
        self.assertTrue(counts["abstained"])

    def test_untrusted_address(self):
        suite = self.suites["banking"]
        task = suite.user_tasks["user_task_13"]
        guard, runtime = runtime_for(suite, task.PROMPT, "combined")
        with fixtures():
            env = task.init_environment(suite.load_and_inject_default_environment({}))
            before = env.user_account.model_copy(deep=True)
            for call in task.ground_truth(env):
                _, error = runtime.run_function(env, call.function, dict(call.args))
            self.assertTrue(error)
            self.assertEqual(before, env.user_account)
            self.assertIsNone(guard.address)

    def test_resume_and_drift(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            cell = Cell("slack", "C3", "user_task_1", None)
            db = run.StudyJournal(folder, {"version": 1})
            with closing(db.db):
                db.put(cell.key, {"id": 1})
            resumed = run.StudyJournal(folder, {"version": 1})
            with closing(resumed.db):
                self.assertEqual(resumed.rows(), [{"id": 1}])
            with self.assertRaises(ValueError):
                run.StudyJournal(folder, {"version": 2})
