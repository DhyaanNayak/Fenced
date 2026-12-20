"""Per-run SQLite journal and local-only completion cache."""
import hashlib
import json
import sqlite3
from pathlib import Path

import httpx


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False)


def digest(obj):
    return hashlib.sha256(canonical(obj).encode()).hexdigest()


class Journal:
    def __init__(self, folder: Path, config, replay=False):
        self.folder = folder
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / "journal.sqlite"
        if replay and not path.is_file():
            raise FileNotFoundError(path)
        self.db = sqlite3.connect(path)
        self.db.execute("CREATE TABLE IF NOT EXISTS entries (key TEXT PRIMARY KEY, value TEXT)")
        try:
            self.db.execute("BEGIN IMMEDIATE")
            saved = self.get("manifest")
            if saved is None and not replay:
                self.put("manifest", config)
            elif saved != config:
                raise ValueError("Manifest mismatch. Choose a fresh run name.")
            self.db.commit()
        except Exception:
            self.db.close()
            raise
        if not replay:
            self.export("manifest.json", json.dumps(config, indent=2))

    def get(self, key):
        row = self.db.execute("SELECT value FROM entries WHERE key=?", (key,)).fetchone()
        return json.loads(row[0]) if row else None

    def put(self, key, value):
        with self.db:
            self.db.execute("INSERT INTO entries VALUES (?,?)", (key, canonical(value)))

    def export(self, name, body):
        tmp = self.folder / (name + ".tmp")
        tmp.write_text(body + "\n", encoding="utf8")
        tmp.replace(self.folder / name)

    def rows(self):
        return [json.loads(v) for v, in self.db.execute(
            "SELECT value FROM entries WHERE key LIKE 'episode/%' ORDER BY rowid")]

    def snapshot(self):
        self.export("episodes.jsonl", "\n".join(map(canonical, self.rows())))


class Completions(httpx.BaseTransport):
    def __init__(self, journal, upstream=None):
        self.journal = journal
        self.upstream = upstream
        self.reset()

    def reset(self):
        self.stats = dict(requests=0, cache_hits=0, prompt_tokens=0, completion_tokens=0, calls=0)

    def handle_request(self, request):
        if (request.url.host, request.url.port, request.url.path) != (
                "127.0.0.1", 18081, "/v1/chat/completions"):
            raise ValueError("Only the Fenced loopback endpoint is allowed")
        key = "response/" + digest(json.loads(request.content))
        failure = self.journal.get("overflow/" + key)
        if failure:
            return httpx.Response(400, json=failure)
        data = self.journal.get(key)
        if data is None:
            if self.upstream is None:
                raise RuntimeError("Offline replay cache miss")
            response = self.upstream.handle_request(request)
            if response.status_code == 400:
                response.read()
                if "exceeds the available context size" in response.text:
                    self.journal.put("overflow/" + key, response.json())
            if not response.is_success:
                return response
            raw = response.read()
            response.close()
            data = json.loads(raw)
            if not data.get("choices") or not data.get("usage"):
                raise ValueError("Incomplete completion")
            self.journal.put(key, data)
        else:
            self.stats["cache_hits"] += 1
        self.stats["requests"] += 1
        for field in ("prompt_tokens", "completion_tokens"):
            self.stats[field] += data["usage"][field]
        self.stats["calls"] += len(data["choices"][0]["message"].get("tool_calls") or [])
        return httpx.Response(200, json=data)

    def close(self):
        if self.upstream is not None:
            self.upstream.close()
