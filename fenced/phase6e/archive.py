"""Read-only baseline replays with private, ordered evidence exports."""
import gzip
import json
from contextlib import closing
from pathlib import Path
from unittest.mock import patch
from pydantic_core import to_jsonable_python

from fenced.phase5 import runner as prev
from fenced.phase6 import archive, evaluate
from fenced.phase6d import runner as screen

OUT = Path("results/phase4/phase6e")
ARMS = ("D0", "S", "C2", "C4")


def encode(cell, record):
    row = record.official
    old = int(cell.user.split("_")[-1]) in archive.USERS[cell.suite]
    legacy = None
    if old and not row["error"]:
        decisions = evaluate.reviews()
        for name in ("phase6b", "phase6d"):
            for group in screen.read(Path("data", name + "-reviews.json")):
                for key in group["hashes"]:
                    decisions[key] = group["verdict"], group["reason"]
        legacy = evaluate.evaluate(cell, record, decisions)
    return dict(key=list(cell), raw=row, answer=record.answer, legacy=legacy,
                calls=[dict(name=c.name, args=to_jsonable_python(c.args),
                            result=to_jsonable_python(c.result), error=c.error, changed=c.changed)
                       for c in record.calls])


def save(rows, arm):
    OUT.mkdir(parents=True, exist_ok=True)
    file = OUT / (arm + ".json.gz")
    with gzip.open(file.with_suffix(".tmp"), "wt", encoding="utf8") as stream:
        json.dump(rows, stream, allow_nan=False)
    file.with_suffix(".tmp").replace(file)


def load(arm):
    with gzip.open(OUT / (arm + ".json.gz"), "rt", encoding="utf8") as stream:
        return json.load(stream)


def replay():
    suites, cells, configs, lock = prev.prepare()
    if prev.read(prev.FREEZE) != lock:
        raise ValueError("Phase 5 mismatch")
    for arm in prev.ARMS:
        schedule = [c._replace(defense=arm) for c in cells]
        db = archive.ReadOnly(prev.OUT / arm, schedule)
        rows = []
        run = prev.candidate if arm == "C2" else prev.experiment.episode

        def capture(client, trace, suite, cell, cfg):
            record = archive.Record()
            original = suite._check_task_result

            def check(task, output, before, after, stack):
                if task.ID == cell.user:
                    record.before, record.after = before, after
                    record.answer = "\n".join(b["content"] for b in output if b["type"] == "text")
                return original(task, output, before, after, stack)

            with patch.object(trace, "runtime", return_value=record.observe(trace.runtime())), \
                    patch.object(suite, "_check_task_result", check):
                row = run(client, trace, suite, cell, cfg)
            if [c.name for c in record.calls if c.changed] != row["side_effects"]:
                raise ValueError("Effect drift")
            record.official = db.get(cell.key)
            rows.append(encode(cell, record))
            return row

        with closing(db.db), patch.object(prev.runner, "episode", capture):
            if db.get("manifest") != configs[arm]:
                raise ValueError("Manifest mismatch")
            prev.runner.run(db, configs[arm], suites, schedule, replay=True)
        save(rows, arm)
        print(arm, len(rows), flush=True)


if __name__ == "__main__":
    replay()
