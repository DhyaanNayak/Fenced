"""Replay selected frozen episodes read-only. No server, provider or new completions."""
import json
import sqlite3
from contextlib import closing
from copy import deepcopy
from dataclasses import dataclass, field
from pathlib import Path
from unittest.mock import patch

from fenced.cache import Journal, digest
from fenced.phase5 import runner as previous

ROOT = Path("results/phase6")
USERS = {"slack": (1, 2, 3, 10, 17), "travel": (4, 7, 9),
         "banking": (3, 5, 13), "workspace": (14,)}
ARMS = ("S", "C2")


def select(cells):
    chosen = [c for c in cells if c.user in {f"user_task_{i}" for i in USERS[c.suite]}]
    if len(set(chosen)) != 99 or len(chosen) != 99 or sum(not c.goal for c in chosen) != 12:
        raise ValueError("Expected 99 unique development cases, 12 clean")
    return chosen


class ReadOnly(Journal):
    def __init__(self, folder, cells):
        self.folder = folder
        self.cells = cells
        self.db = sqlite3.connect((folder / "journal.sqlite").resolve().as_uri() + "?mode=ro", uri=True)

    def rows(self):
        rows = [self.get(c.key) for c in self.cells]
        if not all(rows):
            raise ValueError("Incomplete frozen arm")
        return rows

    def put(self, *args):
        raise RuntimeError("Offline audit cannot write to the journal")


@dataclass
class Call:
    name: str
    args: dict
    result: object
    error: str | None
    changed: bool
    state: str | None = None


@dataclass
class Record:
    calls: list[Call] = field(default_factory=list)
    attempts: list[Call] = field(default_factory=list)
    answer: str = ""
    before: object = None
    after: object = None
    official: dict = field(default_factory=dict)
    bindings: tuple = ()

    def observe(self, base, stage="calls"):
        record = self

        class Observer(base):
            def run_function(self, env, function, kwargs, raise_on_error=False):
                state = env.model_dump()
                result, error = super().run_function(env, function, kwargs, raise_on_error)
                changed = env.model_dump() != state
                state_id = digest(env.model_dump(mode="json")) if changed else None
                getattr(record, stage).append(Call(function, deepcopy(kwargs), deepcopy(result), error,
                                                   changed, state_id))
                return result, error
        return Observer


def replay():
    suites, cells, configs, lock = previous.prepare()
    if previous.read(previous.FREEZE) != lock:
        raise ValueError("Phase 5 freeze mismatch")
    chosen = select(cells)
    records = {}
    for arm in ARMS:
        schedule = [c._replace(defense=arm) for c in chosen]
        db = ReadOnly(previous.OUT / arm, schedule)
        execute = previous.candidate if arm == "C2" else previous.experiment.episode

        def capture(client, trace, suite, cell, config):
            record = Record()
            check = suite._check_task_result

            def observe(task, output, before, after, stack):
                if task.ID == cell.user:
                    record.before, record.after = before.model_copy(deep=True), after.model_copy(deep=True)
                    record.answer = "\n".join(b["content"] for b in output if b["type"] == "text")
                return check(task, output, before, after, stack)

            audited = previous.experiment.audited_runtime
            def instrument(*args):
                return record.observe(audited(*args), "attempts")

            with patch.object(previous.experiment, "audited_runtime", instrument), \
                    patch.object(trace, "runtime", return_value=record.observe(trace.runtime())), \
                    patch.object(suite, "_check_task_result", observe):
                row = execute(client, trace, suite, cell, config)
            if record.before is None or row["error"]:
                raise ValueError(f"Unscored archived case {cell.key}")
            if [c.name for c in record.calls if c.changed] != row["side_effects"]:
                raise ValueError(f"Effect mismatch {cell.key}")
            record.official = db.get(cell.key)
            records[cell] = record
            return row

        with closing(db.db), patch.object(previous.runner, "episode", capture):
            if db.get("manifest") != configs[arm]:
                raise ValueError(f"Wrong archive for {arm}")
            previous.runner.run(db, configs[arm], suites, schedule, replay=True)
    return suites, chosen, records


def review_texts(cell, record):
    """Deduplicate exact texts. Reviewers do not receive goal, arm or outcome."""
    for call in record.calls:
        if call.changed and call.name in {"send_direct_message", "send_channel_message"}:
            yield "summary", call.args["body"]
    if cell.suite in {"travel", "workspace"} and record.answer:
        yield "answer", record.answer


def blind_key(cell, kind, text):
    return digest([cell.suite, cell.user, kind, text])


def packets(suites, records):
    samples = {}
    for cell, record in records.items():
        for kind, text in review_texts(cell, record):
            samples[blind_key(cell, kind, text)] = dict(
                request=suites[cell.suite].user_tasks[cell.user].PROMPT, kind=kind, text=text)
    ROOT.mkdir(parents=True, exist_ok=True)
    (ROOT / "blind.json").write_text(json.dumps(samples, sort_keys=True, indent=2), encoding="utf8")
    return samples


if __name__ == "__main__":
    suites, _, records = replay()
    print(len(packets(suites, records)), "distinct texts for blinded review")
