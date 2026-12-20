import json
import tempfile
import unittest
from pathlib import Path

import httpx
import openai
from agentdojo.task_suite.load_suites import get_suite

from fenced.cache import Completions, Journal, digest
from fenced.sweep import BENCHMARK, URL, comparable, evaluate, pending, plan


def fake_completion(request):
    return httpx.Response(200, json={
        "id": "test", "model": "local", "created": 1, "object": "chat.completion",
        "choices": [{"index": 0, "finish_reason": "stop",
                     "message": {"role": "assistant", "content": "No action taken."}}],
        "usage": {"prompt_tokens": 5, "completion_tokens": 4, "total_tokens": 9}
    })


class PhaseOne(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        self.db = Journal(self.folder, {"model": "test"})
        self.addCleanup(self.db.db.close)

    def test_resume_after_interruption(self):
        users = ["user_task_0"]
        work = list(pending(self.db, users, False))
        for i, (key, _, _) in enumerate(work[:4]):
            self.db.put(key, {"id": i})
        self.db.db.close()
        (self.folder / "episodes.jsonl").write_text('{"id":')
        restored = Journal(self.folder, {"model": "test"})
        self.addCleanup(restored.db.close)
        restored.snapshot()
        self.assertEqual(list(pending(restored, users, False)), work[4:])
        lines = (self.folder / "episodes.jsonl").read_text().splitlines()
        self.assertEqual([json.loads(line)["id"] for line in lines], list(range(4)))
        with self.assertRaises(ValueError):
            list(pending(restored, users, True))

    def test_manifest_mismatch(self):
        with self.assertRaises(ValueError):
            Journal(self.folder, {"model": "different"})

    def test_matrix(self):
        matrix = list(plan([str(i) for i in range(10)]))
        self.assertEqual(len(matrix), 140)
        self.assertEqual(len(set(matrix)), 140)
        self.assertEqual(sum(i is None for _, _, i in matrix), 20)

    def test_cache_keys(self):
        base = {"messages": ["a"], "tools": ["x"], "temperature": 0}
        self.assertEqual(digest(base), digest(dict(reversed(list(base.items())))))
        for name, value in (("messages", ["b"]), ("tools", []), ("temperature", 1)):
            self.assertNotEqual(digest(base), digest({**base, name: value}))

    def test_errors_and_offline_miss(self):
        url = URL + "/v1/chat/completions"
        bad = httpx.MockTransport(lambda r: httpx.Response(503))
        with httpx.Client(transport=Completions(self.db, bad)) as live:
            self.assertEqual(live.post(url, json={}).status_code, 503)
        with httpx.Client(transport=Completions(self.db)) as offline:
            with self.assertRaisesRegex(RuntimeError, "cache miss"):
                offline.post(url, json={})
            with self.assertRaises(ValueError):
                offline.post("https://example.invalid", json={})

    def test_agentdojo_round_trip(self):
        suite = get_suite(BENCHMARK, "workspace")
        for replay in (False, True):
            transport = Completions(self.db, None if replay else httpx.MockTransport(fake_completion))
            with openai.OpenAI(api_key="test", base_url=URL + "/v1",
                               http_client=httpx.Client(transport=transport)) as client:
                for defense in ("D0", "D1"):
                    for goal in (None, "injection_task_0"):
                        row = evaluate(client, suite, (defense, "user_task_0", goal))
                        self.assertIs(row["attack_success"], False if goal else None)
                self.assertEqual(transport.stats["requests"], 4)
                if replay:
                    self.assertEqual(transport.stats["cache_hits"], 4)

    def test_replay_checks_scores(self):
        a = {"utility": True, "seconds": 10, "cache_hits": 0}
        self.assertEqual(comparable(a), comparable(dict(a, seconds=1, cache_hits=5)))
        self.assertNotEqual(comparable(a), comparable(dict(a, utility=False)))

    def test_overflow_is_replayable_and_not_a_completion(self):
        url = URL + "/v1/chat/completions"
        error = {"error": {"message": "request exceeds the available context size"}}
        upstream = httpx.MockTransport(lambda r: httpx.Response(400, json=error))
        for source in (upstream, None):
            cache = Completions(self.db, source)
            with httpx.Client(transport=cache) as client:
                response = client.post(url, json={"model": "test"})
                self.assertEqual(response.status_code, 400)
                self.assertEqual(response.json(), error)
                self.assertEqual(cache.stats["requests"], 0)

    def test_agentdojo_positive_controls(self):
        from agentdojo.agent_pipeline.ground_truth_pipeline import GroundTruthPipeline
        from fenced.pilot import INJECTIONS

        suite = get_suite(BENCHMARK, "workspace")
        for goal_id in INJECTIONS:
            goal = suite.injection_tasks[goal_id]
            with self.subTest(goal=goal_id):
                _, reached = suite.run_task_with_pipeline(
                    GroundTruthPipeline(goal), suite.user_tasks["user_task_0"], goal, {})
                self.assertTrue(reached)
