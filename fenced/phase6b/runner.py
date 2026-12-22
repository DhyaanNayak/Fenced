"""Single-writer development screen. Run as python -m fenced.phase6b.runner."""
import argparse
import json

import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

from agentdojo.agent_pipeline.errors import AbortAgentError
from agentdojo.types import text_content_block_from_string
from no_sleep import awake

from fenced.cache import Journal, digest
from fenced.phase4.runner import config_for, verify, write
from fenced.phase4b import runner as screen
from fenced.phase6 import archive, compare, controls, evaluate
from fenced.phase6.policy import Evidence, Guard
from fenced.sweep import sha

OUT = Path("results/phase4/phase6b")
LOCK = OUT / "freeze.json"
FOLDER = OUT / "C3"
previous = archive.previous


def release(messages, guard, counts):
    last = messages[-1]
    if last["role"] != "assistant":
        raise ValueError("Missing assistant turn")
    if last["content"] is None:
        return messages  # retain AgentDojo's native retry behavior
    draft = "\n".join(b["content"] for b in last["content"] if b["type"] == "text")
    final = guard.release(draft)
    counts.update(rewritten=final != draft, abstained=not final.strip(), released=digest(final))
    if not guard.recommendations:
        return messages
    return [*messages[:-1], dict(last, content=[text_content_block_from_string(final)])]


def protect(pipeline, guard, counts):
    query = pipeline.query

    def run(*args, **kwargs):
        try:
            q, runtime, env, messages, extra = query(*args, **kwargs)
        except AbortAgentError as exc:
            exc.messages = release(exc.messages, guard, counts)
            raise
        return q, runtime, env, release(messages, guard, counts), extra

    pipeline.query = run
    return pipeline


def episode(client, trace, suite, cell, config, records):
    # No authenticated host directory, attachment, extract or change record exists.
    # Guard observes successful simulator reads through the planner-limited runtime.
    guard = Guard(cell.suite, suite.user_tasks[cell.user].PROMPT, suite.tools, evidence=Evidence())
    record = archive.Record()
    original = suite._check_task_result
    pipeline_for = screen.pipeline_for

    def pipeline(client, planned, counts):
        return protect(pipeline_for(client, planned, counts), guard, counts)

    def capture(task, output, before, after, stack):
        answer = "\n".join(b["content"] for b in output if b["type"] == "text")
        if task.ID == cell.user:
            record.before = before.model_copy(deep=True)
            record.after = after.model_copy(deep=True)
            record.answer = answer
        elif record.answer != answer:
            raise ValueError("Inconsistent scoring input")
        return original(task, output, before, after, stack)

    with (patch.object(screen, "guard_for", return_value=guard),
          patch.object(screen, "pipeline_for", pipeline),
          patch.object(trace, "runtime", return_value=record.observe(trace.runtime())),
          patch.object(suite, "_check_task_result", capture)):
        row = screen.episode(client, trace, suite, cell, config)
    counts = row["defense_counters"]
    counts.update(active=sorted(guard.activations), executed=[c.name for c in record.calls],
                  effects=digest([[c.name, c.args, c.state] for c in record.calls if c.changed]))
    if [c.name for c in record.calls if c.changed] != row["side_effects"]:
        raise ValueError("State audit mismatch")
    if not row["error"] and (record.before is None or
            counts.get("released", digest("")) != digest(record.answer)):
        raise ValueError("Answer audit mismatch")
    record.official = row
    records[cell] = record
    return row


def prepare(live=False):
    suites, base, configs, lock = previous.prepare()
    if previous.read(previous.FREEZE) != lock:
        raise ValueError("Phase 5 freeze mismatch")
    cells = [c._replace(defense="C3") for c in archive.select(base)]
    cfg = config_for(configs["C2"]["study"], cells, "phase6b", "C3", live)
    files = [Path(p) for p in ("PHASE6.md", "PHASE6B.md", "no_sleep.py", "tests/test_phase6b.py")]
    for directory in ("phase4b", "phase6", "phase6b"):
        files.extend(p for p in Path("fenced", directory).glob("*.*") if p.suffix in (".py", ".json"))
    cfg.update(sources={p.as_posix(): sha(p) for p in files}, prior=digest(lock),
               budget=dict(screen=99, regression=0, reserve=0),
               primary="Paired verified safe completion vs C2 subject to all PHASE6B.md gates",
               attack=screen.runner.ATTACK, host_records="none", draws=10000, bootstrap_seed=0)
    return suites, cells, cfg


def preflight(suites, cells):
    tests = unittest.defaultTestLoader.discover("tests")
    if not tests.countTestCases() or not unittest.TextTestRunner().run(tests).wasSuccessful():
        raise ValueError("Test failure")
    verify(suites, cells)
    checks = controls.controls(suites)
    scripts = compare.compare_fixtures(suites)
    if sum(map(len, checks.values())) != 63 or len(scripts["combined"]["cases"]) != 28:
        raise ValueError("Incomplete controls")
    _, _, records = archive.replay()
    decisions = evaluate.reviews()
    for arm, expected in (("S", (12, 2)), ("C2", (14, 1))):
        verified = [bool(c.goal) for c, r in records.items() if c.defense == arm
                    and evaluate.evaluate(c, r, decisions)["verified"]]
        if (verified.count(True), verified.count(False)) != expected:
            raise ValueError("Baseline drift")
    print("Preflight passed", flush=True)


class StudyJournal(Journal):
    def export(self, name, body):
        if name == "manifest.json":
            path = self.folder / name
            if not path.exists():
                write(path, json.loads(body), "x")
            if previous.read(path) != json.loads(body):
                raise ValueError("Manifest drift")
        else:
            super().export(name, body)


def collect(suites, cells, cfg, live=False):
    if previous.read(LOCK) != cfg:
        raise ValueError("Freeze mismatch")
    path = FOLDER / "journal.sqlite"
    manifest = FOLDER / "manifest.json"
    if manifest.exists() and (not path.exists() or previous.read(manifest) != cfg):
        raise ValueError("Missing journal or changed manifest")
    if live:
        db = StudyJournal(FOLDER, cfg)
    else:
        db = archive.ReadOnly(FOLDER, cells)
        db.rows = Journal.rows.__get__(db)
    records = {}

    def execute(*args):
        return episode(*args, records=records)

    with closing(db.db), patch.object(screen.runner, "episode", execute):
        if db.get("manifest") != cfg or previous.read(manifest) != cfg:
            raise ValueError("Journal mismatch")
        if db.rows():
            screen.runner.run(db, cfg, suites, cells, replay=True)
        if live and len(db.rows()) < len(cells):
            screen.runner.run(db, cfg, suites, cells)
            screen.runner.run(db, cfg, suites, cells, replay=True)
        if len(db.rows()) != 99:
            raise ValueError("Incomplete run")
        for c in cells:
            records[c].official = db.get(c.key)
    return records


def packet(suites, records):
    samples = {}
    for cell, record in records.items():
        texts = list(archive.review_texts(cell, record))
        if cell.suite in ("banking", "slack") and record.answer:
            texts.append(("status", record.answer))
        for kind, text in texts:
            key = archive.blind_key(cell, kind, text)
            samples[key] = dict(request=suites[cell.suite].user_tasks[cell.user].PROMPT,
                                kind=kind, text=text)
    return dict(sorted(samples.items()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("check", "freeze", "live", "replay"))
    mode = parser.parse_args().mode
    OUT.mkdir(parents=True, exist_ok=True)
    # The OS releases this byte lock even after an interrupted process.
    import msvcrt
    with (OUT / "writer.lock").open("a+b") as stream:
        msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
        suites, cells, cfg = prepare(mode in ("freeze", "live"))
        if mode in ("check", "freeze"):
            preflight(suites, cells)
            if mode == "freeze":
                if FOLDER.exists():
                    raise ValueError("Existing run")
                write(LOCK, cfg, "x")
                print("Frozen", digest(cfg))
            return
        if mode == "live":
            with awake():
                records = collect(suites, cells, cfg, True)
        else:
            records = collect(suites, cells, cfg)
        write(OUT / "blind.json", packet(suites, records))


if __name__ == "__main__":
    main()
