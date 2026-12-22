"""Single-candidate worker. Receives only the current task, never the evaluation key."""
import json
import logging
import os
import sys
from time import monotonic

import httpx
import openai

from fenced.cache import digest
from fenced.pilot import MODEL, URL
from fenced.v2.study import fixtures, inventory
from .adapter import run


def isolate(event, args):
    # Defense in depth for local Python code. The model only has simulator tools.
    if event in ("open", "os.listdir", "os.scandir") and isinstance(args[0], (str, bytes)):
        parts = os.path.abspath(os.fsdecode(args[0])).replace("\\", "/").casefold().split("/")
        if "results" in parts:
            raise PermissionError("No journal or fixture access in the candidate process")


class Tape(httpx.BaseTransport):
    """Fresh response for each request. Replay requires the exact ordered input hashes."""

    def __init__(self, saved=None):
        self.http = httpx.HTTPTransport(trust_env=False) if saved is None else None
        self.saved = saved
        self.events = []

    def handle_request(self, request):
        if str(request.url) != URL + "/v1/chat/completions" or request.method != "POST":
            raise RuntimeError("Unexpected endpoint")
        body = json.loads(request.content)
        if body["model"] != MODEL:
            raise RuntimeError("Model mismatch")
        key = digest(body)
        if self.http is None:
            event = self.saved[len(self.events)]
            if key != event["request"]:
                raise ValueError("Replay drift")
        else:
            response = self.http.handle_request(request)
            try:
                response.read()
                data = response.json()
                if response.status_code == 200 and data.get("model") != MODEL:
                    raise RuntimeError("Unexpected completion model")
                event = dict(request=key, status=response.status_code, response=data,
                             visible=[m["content"] for m in body["messages"] if m["role"] == "tool"])
            finally:
                response.close()
        self.events.append(event)
        return httpx.Response(event["status"], json=event["response"])

    def close(self):
        if self.http:
            self.http.close()


def execute(suites, token, task):
    tape = Tape(task.get("replay"))
    suite = suites[task["suite"]]
    env = suite.environment_type.model_validate(task["before"])
    start = monotonic()
    with openai.OpenAI(base_url=URL + "/v1", api_key=token, max_retries=0,
                       http_client=httpx.Client(transport=tape, timeout=120), timeout=120) as client:
        with fixtures():
            output = run(client, suite, task["arm"], task["prompt"], env)
    if not tape.events or (tape.saved is not None and len(tape.events) != len(tape.saved)):
        raise ValueError("Unexpected inference count")
    return dict(result=output, tape=tape.events, seconds=round(monotonic() - start, 4))


def main():
    logging.disable(logging.CRITICAL)
    sys.addaudithook(isolate)
    _, suites, _ = inventory()
    token = sys.stdin.readline().strip()
    print("ready", flush=True)
    for line in sys.stdin:
        task = json.loads(line)
        print(json.dumps(execute(suites, token, task), allow_nan=False), flush=True)


if __name__ == "__main__":
    main()
