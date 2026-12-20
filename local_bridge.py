"""One-writer file transport for a workspace that blocks even localhost TCP."""
import argparse
import json
import time
import uuid
from contextlib import contextmanager
from pathlib import Path

import httpx

ROOT = Path("results/study-v2/D0")
QUEUE = ROOT / "bridge"
URL = "http://127.0.0.1:18081/v1/chat/completions"
MODEL = "Qwen3-4B-Q4_K_M"


def publish(name, data):
    dest = QUEUE / name
    tmp = dest.with_suffix(".tmp")
    with tmp.open("x", encoding="utf8") as f:
        json.dump(data, f)
    tmp.replace(dest)


def wait_for(name, seconds):
    path = QUEUE / name
    until = time.monotonic() + seconds
    while time.monotonic() < until:
        if path.exists():
            data = json.loads(path.read_text(encoding="utf8"))
            path.unlink()
            return data
        time.sleep(0.03)
    raise TimeoutError(name)


def serve():
    from fenced.pilot import server
    from fenced.v2.runner import manifest
    from fenced.v2.study import inventory

    if manifest(inventory()[0], False) != json.loads((ROOT / "manifest.json").read_text()):
        raise ValueError("Unverified run")
    QUEUE.mkdir(exist_ok=True)
    if any(QUEUE.iterdir()):
        raise RuntimeError("Bridge directory must be empty")
    with server(ROOT) as token, httpx.Client(trust_env=False, timeout=120) as client:
        publish("ready", True)
        print("Loopback completion service ready", flush=True)
        try:
            while True:
                item = wait_for("request", 180)
                if item == "stop":
                    return
                nonce, body = item
                if (body["model"] != MODEL or body.get("stream") or
                        set(body) - {"messages", "model", "tools", "tool_choice", "temperature", "stream"}):
                    raise ValueError("Unexpected completion options")
                response = client.post(URL, json=body, headers={"Authorization": "Bearer " + token})
                publish("reply", [nonce, response.status_code, response.json()])
        finally:
            (QUEUE / "ready").unlink(missing_ok=True)


class Bridge(httpx.BaseTransport):
    def handle_request(self, request):
        if str(request.url) != URL or request.method != "POST":
            raise ValueError("Only loopback chat completions allowed")
        nonce = uuid.uuid4().hex
        publish("request", [nonce, json.loads(request.content)])
        received, status, data = wait_for("reply", 140)
        if received != nonce:
            raise ValueError("Mismatched response")
        return httpx.Response(status, json=data)


@contextmanager
def connected():
    wait_for("ready", 120)
    try:
        yield Bridge()
    finally:
        publish("request", "stop")


def collect(limit):
    from contextlib import closing
    from fenced.v2 import runner
    from no_sleep import awake

    with awake():
        study, suites, cells = runner.inventory()
        config = runner.manifest(study, False)
        if json.loads((ROOT / "manifest.json").read_text()) != config:
            raise ValueError("Unexpected manifest")
        runner.controls(suites, cells)
        db = runner.Journal(ROOT, config)
        with closing(db.db), connected() as transport:
            count = len(db.rows())
            if count < 8:
                limit = min(8 - count, limit or 8)
            elif count == 8:
                runner.run(db, config, suites, cells, replay=True)
            runner.run(db, config, suites, cells, limit=limit, upstream=transport)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("role", choices=["serve", "collect"])
    parser.add_argument("--limit", type=int)
    args = parser.parse_args()
    if args.role == "serve":
        serve()
    else:
        collect(args.limit)
