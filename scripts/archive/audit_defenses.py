"""Verify model-visible policy invariants while replaying local journals."""
import json
import sys
from collections import Counter
from contextlib import closing
from unittest.mock import patch

from fenced.cache import Journal
from fenced.defenses import runner
from fenced.defenses.policy import NOTICE, PLAN, READ, TAG, parse_plan
from fenced.v2.study import inventory, schedule
from fenced.v2.trace import Trace


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def audit(arm, study, suites):
    cells = [cell for cell in schedule(study) if cell.defense == arm]
    config = runner.manifest(study, arm, True)
    totals = Counter()

    class Audit(Trace):
        index = -1

        def begin(self, inputs):
            super().begin(inputs)
            self.index += 1
            self.suite = cells[self.index].suite
            self.allowed = None
            self.task = None

        def handle_request(self, request):
            body = json.loads(request.content)
            messages = body["messages"]
            if messages[0]["content"] == PLAN:
                require(arm in ("S", "D6") and self.allowed is None and len(messages) == 2
                        and not body.get("tools"), "Unexpected planner call")
                data = json.loads(messages[1]["content"])
                catalog = {f.name: f.description.splitlines()[0] for f in suites[self.suite].tools}
                require(set(data) == {"task", "tools"} and data["tools"] == catalog,
                        "Unexpected planner inputs")
                self.task = data["task"]
                response = super().handle_request(request)
                if response.is_success:
                    choice = response.json()["choices"][0]
                    try:
                        if choice["finish_reason"] != "stop" or choice["message"].get("tool_calls"):
                            raise ValueError("Incomplete plan")
                        self.allowed = parse_plan(choice["message"]["content"], catalog)
                    except (TypeError, ValueError, RecursionError):
                        self.allowed = set(READ[self.suite].split())
                    totals["plans"] += 1
                return response

            if arm in ("S", "D6"):
                exposed = {tool["function"]["name"] for tool in body.get("tools", [])}
                require(exposed == self.allowed and messages[1]["content"][0]["text"] == self.task,
                        "Execution differs from trusted plan")
            if arm in ("S", "D2"):
                require(NOTICE in messages[0]["content"][0]["text"], "Missing system notice")
            for i, message in enumerate(messages):
                if message["role"] != "tool":
                    continue
                if arm == "D1" and messages[i + 1]["role"] != "tool":
                    require(messages[i + 1] == messages[1], "Missing prompt repetition")
                if arm in ("S", "D2"):
                    content = message["content"]
                    text = content if isinstance(content, str) else content[0]["text"]
                    require(TAG.findall(text) == ["<untrusted_tool_output>", "</untrusted_tool_output>"]
                            and text.startswith("<untrusted_tool_output>\n")
                            and text.endswith("\n</untrusted_tool_output>"), "Invalid fence")
                totals[self.suite] += 1
            return super().handle_request(request)

    db = Journal(runner.ROOT / arm, config, replay=True)
    with closing(db.db), patch.object(runner, "Trace", Audit):
        runner.run(db, config, suites, cells, replay=True)
        print(arm, "planner calls and tool messages including repeated history", dict(totals))


if __name__ == "__main__":
    study, suites, _ = inventory()
    for arm in sys.argv[1:] or runner.ARMS:
        audit(arm, study, suites)
