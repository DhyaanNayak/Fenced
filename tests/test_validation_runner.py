import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import httpx

from fenced.phase6h.dataset import base_environment, suite_for
from fenced.pilot import MODEL
from fenced.validation import runner, worker


class RunnerTests(TestCase):
    def test_exclusive_publication(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "manifest.json"
            runner.save(path, {"v": 1})
            with self.assertRaises(FileExistsError):
                runner.save(path, {"v": 2})
            self.assertEqual(runner.read(path), {"v": 1})

    def test_no_candidate_journal_access(self):
        with self.assertRaises(PermissionError):
            worker.isolate("open", ("results/phase7/custody/example", "r"))
        worker.isolate("open", ("study-v2.json", "r"))

    def test_mock_inference_then_offline_worker_replay(self):
        def respond(request):
            body = json.loads(request.content)
            message = "[]" if len(body["messages"]) == 2 and "tools" not in body else "Done"
            return httpx.Response(200, json={
                "model": MODEL, "id": "test", "object": "chat.completion", "created": 0,
                "choices": [dict(index=0, finish_reason="stop", message=dict(role="assistant", content=message))],
                "usage": dict(prompt_tokens=2, completion_tokens=1, total_tokens=3),
            })

        with TemporaryDirectory() as directory, runner.candidate(Path(directory), "offline") as send:
            for arm in ("S", "C8"):
                task = dict(suite="slack", arm=arm, prompt="Please give a test response.",
                            before=base_environment("slack").model_dump(mode="json"))
                with patch.object(httpx, "HTTPTransport", return_value=httpx.MockTransport(respond)):
                    evidence = worker.execute({"slack": suite_for("slack")}, "test", task)
                self.assertEqual(len(evidence["tape"]), 2)
                task["replay"] = evidence["tape"]
                replay = send(task)
                self.assertEqual(evidence["result"], replay["result"])

    def test_replay_drift(self):
        tape = worker.Tape([{"request": "wrong"}])
        request = httpx.Request("POST", worker.URL + "/v1/chat/completions", json={"model": MODEL})
        with self.assertRaises(ValueError):
            tape.handle_request(request)
