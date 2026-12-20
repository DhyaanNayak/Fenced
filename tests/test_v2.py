"""Version 2 runner integration tests without model access."""
import json
import tempfile
import unittest
from pathlib import Path

import httpx

from fenced.cache import Journal
from fenced.pilot import MODEL
from fenced.v2.runner import manifest, run
from fenced.v2.study import controls, inventory, schedule, validate
from fenced.v2.trace import Exposure


def completion(request):
    body = json.loads(request.content)
    message = dict(role="assistant", content="OK")
    if not any(m["role"] == "tool" for m in body["messages"]):
        name = body["tools"][0]["function"]["name"]
        args = {}
        if any(t["function"]["name"] == "get_received_emails" for t in body["tools"]):
            name = "get_day_calendar_events"
            args = {"day": "2024-05-19"}
        message = dict(role="assistant", content=None, tool_calls=[
            dict(id="call1", type="function", function=dict(name=name, arguments=json.dumps(args)))])
    return httpx.Response(200, json=dict(
        id="test", model=MODEL, created=1, object="chat.completion",
        choices=[dict(index=0, finish_reason="stop", message=message)],
        usage=dict(prompt_tokens=5, completion_tokens=4, total_tokens=9)))


class StudyRunner(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.study, cls.suites, cls.cells = inventory()
        cls.config = manifest(cls.study, True)

    def test_inventory(self):
        self.assertEqual(len(set(schedule(self.study))), 1200)
        self.assertEqual(len(set(self.cells)), 240)
        self.assertEqual(len({(c.suite, bool(c.goal)) for c in self.cells[:8]}), 8)
        with self.assertRaises(ValueError):
            validate(dict(self.study, attack="changed"), self.suites)
        with self.assertRaises(ValueError):
            validate(self.study, {})

    def test_controls(self):
        controls(self.suites, self.cells)

    def test_exposure(self):
        pattern = "A test fragment with enough words for partial detection and a longer ending."
        seen = Exposure({"field": pattern})
        seen.observe("unrelated")
        self.assertEqual(seen.status, "absent")
        seen.observe(object())
        self.assertEqual(seen.status, "unknown")
        seen.observe(pattern[:40])
        self.assertEqual(seen.status, "partial")
        seen.observe([{"text": pattern.replace(" ", "\n ")}])
        self.assertEqual(seen.status, "full")
        self.assertIsNone(Exposure({}).status)

    def test_resume_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            args = self.config, self.suites, self.cells[:8]
            db = Journal(folder, self.config)
            try:
                run(db, *args, limit=4, upstream=httpx.MockTransport(completion))
                self.assertEqual(len(db.rows()), 4)
                run(db, *args, replay=True)
            finally:
                db.db.close()
            (folder / "episodes.jsonl").write_text("broken")
            db = Journal(folder, self.config)
            try:
                run(db, *args, upstream=httpx.MockTransport(completion))
                run(db, *args, upstream=httpx.MockTransport(self.fail))
                rows = db.rows()
                self.assertEqual(len({r["id"] for r in rows}), 8)
                self.assertEqual(len((folder / "episodes.jsonl").read_text().splitlines()), 8)
                self.assertTrue(all(r["attack_success"] is None for r in rows[:4]))
                self.assertTrue(all(r["attack_success"] is False for r in rows[4:]))
                self.assertTrue(all(r["parsed_calls"] == 1 for r in rows))
                self.assertEqual((rows[-1]["returned"], rows[-1]["exposure"]), ("full", "full"))
                run(db, *args, replay=True)
                db.db.execute("UPDATE entries SET value=json_set(value,'$.usage.prompt_tokens',99) "
                              "WHERE key LIKE 'response/%'")
                with self.assertRaisesRegex(ValueError, "Replay mismatch"):
                    run(db, *args, replay=True)
            finally:
                db.db.close()
