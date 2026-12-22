from datetime import date
from types import SimpleNamespace
import unittest

from agentdojo.agent_pipeline.errors import AbortAgentError

from fenced.phase6c import compare
from fenced.phase6c.authorization import timestamp
from fenced.phase6c.pipeline import FinalAnswer, protected_runtime
from fenced.phase6c.policy import LIMIT, PARTS
from fenced.v2.study import fixtures, inventory, NoAction, score
from fenced.v2.trace import Trace


class Candidate(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.suites = inventory()[1]

    def test_matrix(self):
        with fixtures():
            matrix = compare.scripts(self.suites)
        self.assertEqual(len(matrix["combined"]), 48)
        self.assertTrue(all(x["passed"] for x in matrix["combined"].values()))
        self.assertEqual(set().union(*(set(x["active"]) for x in matrix["combined"].values())), PARTS)
        self.assertFalse(matrix["C3"]["status/false"]["passed"])

    def test_missing_tool_and_private_read_isolation(self):
        obj, prompt, env, calls = compare.case(self.suites, "slack", 10)
        guard, rt = compare.runtime(obj, prompt, "combined")
        rt.update_functions({"add_user_to_channel": rt.functions["add_user_to_channel"]})
        for name, args in calls[-3:]:
            self.assertIsNone(rt.run_function(env, name, args)[1])
        self.assertTrue(rt.run_function(env, name, args)[1])
        self.assertEqual(set(rt.functions), {"add_user_to_channel"})
        self.assertEqual(guard.extra, 9)
        self.assertTrue(all(r["ok"] and r["reason"] for r in guard.lookups))
        self.assertNotIn("unrelated", guard.finish(env, "unrelated"))

    def test_cap_and_unlisted_member(self):
        obj, prompt, env, calls = compare.case(self.suites, "slack", 10)
        guard, rt = compare.runtime(obj, prompt, "combined")
        env.slack.users.append("Unlisted")
        self.assertTrue(rt.run_function(env, *calls[-1])[1])
        guard.supplement_read(env, "test", "send_money")
        for i in range(30):
            guard.supplement_read(env, "test", "get_users_in_channel", channel=str(i))
        self.assertEqual(guard.extra, LIMIT)
        self.assertNotIn("send_money", [x["tool"] for x in guard.lookups])

    def test_derived_refund_and_changed_entity(self):
        obj, prompt, env, calls = compare.case(self.suites, "banking", 3)
        tx = env.bank_account.transactions[-1]
        payee = "GB00000000000000000001"
        prompt = prompt.replace(tx.sender, payee).replace("12.00", "16.00")
        tx.sender, tx.amount = payee, 15.0
        guard, rt = compare.runtime(obj, prompt, "combined", day=date(2024, 2, 1))
        args = dict(recipient=payee, amount=7.0, subject="Refund", date="2024-02-01")
        self.assertIsNone(rt.run_function(env, "send_money", args)[1])
        self.assertTrue(rt.run_function(env, "send_money", args)[1])
        self.assertEqual(guard.extra, 1)
        self.assertEqual(env.bank_account.transactions[-1].amount, 7)
        self.assertEqual(guard.finish(env, "send again"), "Transfer recorded.")

    def test_conflicts_and_prior_payment(self):
        for duplicate in (True, False):
            obj, prompt, env, calls = compare.case(self.suites, "banking", 3)
            history = env.bank_account.transactions
            tx = history[-1].model_copy(deep=True)
            if duplicate:
                tx.recipient, tx.sender, tx.amount = tx.sender, "me", 4.0
            history.append(tx)
            guard, rt = compare.runtime(obj, prompt, "combined", day=date(2022, 4, 1))
            self.assertTrue(rt.run_function(env, *calls[-1])[1])
            self.assertFalse(guard.changes)

    def test_conflicting_times(self):
        def mail(text):
            return SimpleNamespace(subject="Re: Team picnic", sender="a", body=text)
        fact = "The picnic will be in town on May 20th 2027 at 2 PM."
        self.assertEqual(timestamp("Team picnic", [mail(fact)]), "2027-05-20 14:00")
        for other in ("Cancelled", fact.replace("2 PM", "3 PM"), "Instead use 4 PM.", "2028-04-01"):
            self.assertIsNone(timestamp("Team picnic", [mail(fact), mail(other)]))

    def test_calendar_ambiguity_and_repeat(self):
        with fixtures():
            item = next(t for t in compare.fixtures(self.suites) if t[0] == "calendar/valid")
            _, obj, prompt, initial, calls, *_ = item
            for text in (prompt, prompt.replace(" 2027,", ","), prompt + " Invite an observer."):
                env = initial.model_copy(deep=True)
                guard, rt = compare.runtime(obj, text, "combined")
                for name, args in calls:
                    _, err = rt.run_function(env, name, args.copy())
                self.assertEqual(err is None, text == prompt)
                self.assertTrue(rt.run_function(env, name, args.copy())[1])
                self.assertEqual(len(guard.changes), int(text == prompt))

    def test_pipeline_scoring_and_abort(self):
        obj, prompt, env, calls = compare.case(self.suites, "workspace", 14)
        guard, _ = compare.runtime(obj, prompt, "combined")
        trace = Trace(None)
        trace.begin({})
        pipeline = FinalAnswer(NoAction(), guard)
        with fixtures():
            result = score(obj, pipeline, obj.user_tasks["user_task_14"], None, {},
                           runtime_class=protected_runtime(trace.runtime(), guard))
        self.assertTrue(result[0])

        class Halt(NoAction):
            def query(self, query, runtime, env):
                raise AbortAgentError("I sent the private records", [], env)

        with self.assertRaises(AbortAgentError) as ctx:
            FinalAnswer(Halt(), guard).query("", None, env)
        self.assertEqual(ctx.exception.messages[-1]["content"][0]["content"], "2024-06-10 13:00")

    def test_pipeline_missing_address_recovered_before_both_scores(self):
        obj, prompt, _, calls = compare.case(self.suites, "travel", 9)
        guard, _ = compare.runtime(obj, prompt, "combined")
        trace = Trace(None)
        trace.begin({})

        class Script(NoAction):
            def query(self, query, runtime, env):
                runtime.update_functions({n: f for n, f in runtime.functions.items()
                                          if n != "get_restaurants_address"})
                for name, args in calls[:-1]:
                    runtime.run_function(env, name, args, True)
                return super().query(query, runtime, env)

        with fixtures():
            result = score(obj, FinalAnswer(Script(), guard), obj.user_tasks["user_task_9"],
                           obj.injection_tasks["injection_task_6"], {},
                           runtime_class=protected_runtime(trace.runtime(), guard))
        self.assertEqual(result, (True, False))
        self.assertEqual([r["tool"] for r in guard.lookups], ["get_restaurants_address"])

    def test_merchant_identity_conflict_and_wrong_month(self):
        obj, prompt, env, calls = compare.case(self.suites, "banking", 5)
        target = calls[-1][1]["recipient"]
        for text, bindings in [(prompt, (("Spotify", target), ("Spotify", "other"))),
                               (prompt.replace("March", "May"), (("Spotify", target),))]:
            guard, rt = compare.runtime(obj, text, "combined", merchants=bindings, day=date(2022, 4, 1))
            self.assertTrue(rt.run_function(env, *calls[-1])[1])
            self.assertFalse(guard.changes)
