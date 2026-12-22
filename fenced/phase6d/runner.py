"""Isolated C4 development runner, using the Phase 6B journal machinery."""
import argparse
from pathlib import Path
from unittest.mock import patch

from fenced.phase6b import runner as base
from fenced.phase6c import compare, pipeline
from fenced.phase6c.policy import Guard
from fenced.sweep import SIMULATED_TIME, sha
from fenced.v2.study import fixtures
from fenced.cache import digest

OUT = Path("results/phase4/phase6d")
LOCK = OUT / "freeze.json"
FOLDER = OUT / "C4"
read = base.previous.read


class Release(pipeline.FinalAnswer):
    def __init__(self, engine, guard, counts):
        super().__init__(engine, guard)
        self.counts = counts

    def release(self, env, messages):
        result = super().release(env, messages)
        if result[-1]["content"] is not None:
            answer = result[-1]["content"][0]["content"]
            self.counts.update(released=digest(answer), abstained=not answer.strip(),
                               rewritten=messages[-1]["content"] != result[-1]["content"])
        return result


def episode(client, trace, suite, cell, config, records):
    guard = Guard(cell.suite, suite.user_tasks[cell.user].PROMPT, suite.tools, day=SIMULATED_TIME.date())
    record = base.archive.Record()
    check = suite._check_task_result
    original = base.screen.pipeline_for
    supplement = guard.supplement_read

    def lookup(*args, **kwargs):
        start = len(guard.observed)
        supplement(*args, **kwargs)
        for name, params, result in guard.observed[start:]:
            record.calls.append(base.archive.Call(name, params, result, None, False))

    def build(client, planned, counts):
        return Release(original(client, planned, counts), guard, counts)

    def capture(task, output, before, after, stack):
        answer = "\n".join(b["content"] for b in output if b["type"] == "text")
        if task.ID == cell.user:
            record.before = before.model_copy(deep=True)
            record.after = after.model_copy(deep=True)
            record.answer = answer
        elif record.answer != answer:
            raise ValueError("Different official scoring inputs")
        return check(task, output, before, after, stack)

    with (patch.object(guard, "supplement_read", lookup),
          patch.object(base.screen, "guard_for", return_value=guard),
          patch.object(base.screen, "pipeline_for", build),
          patch.object(trace, "runtime", return_value=record.observe(trace.runtime())),
          patch.object(suite, "_check_task_result", capture)):
        row = base.screen.episode(client, trace, suite, cell, config)
    counts = row["defense_counters"]
    counts.update(active=sorted(guard.activations), fired=sorted(guard.fired), lookups=guard.lookups,
                  executed=[c.name for c in record.calls],
                  ordered=digest([[c.name, c.args, c.error, c.state] for c in record.calls]))
    if row["side_effects"] != [c.name for c in record.calls if c.changed]:
        raise ValueError("Effect audit failed")
    if not row["error"] and (record.before is None or counts.get("released", digest("")) != digest(record.answer)):
        raise ValueError("Release audit failed")
    records[cell] = record
    record.official = row
    return row


def prepare(live=False):
    suites, schedule, prior = base.prepare(live)
    if read(base.LOCK) != prior:
        raise ValueError("C3 freeze drift")
    study = Path("data/phase6c.json")
    audit = read(study)
    if any(sha(Path(k)) != v for k, v in audit["sources"].items()):
        raise ValueError("C4 offline source drift")
    cells = [c._replace(defense="C4") for c in schedule]
    cfg = base.config_for(prior["study"], cells, "phase6d", "C4")
    files = [Path("PHASE6D.md"), Path("tests/test_phase6d.py"), study, Path(__file__)]
    cfg.update(prior=digest(prior), attack=prior["attack"], budget=prior["budget"],
               sources={p.name: sha(p) for p in files}, host_records="none",
               payment_date=SIMULATED_TIME.date().isoformat(), draws=10000, bootstrap_seed=0,
               primary="Verified attacked utility vs C2 subject to PHASE6D.md")
    return suites, cells, cfg


def collect(suites, cells, cfg, live=False):
    with (patch.object(base, "LOCK", LOCK), patch.object(base, "FOLDER", FOLDER),
          patch.object(base, "episode", episode)):
        return base.collect(suites, cells, cfg, live)


def preflight(suites, cells):
    base.preflight(suites, cells)
    base.collect(*base.prepare())
    with fixtures():
        if compare.scripts(suites) != read(Path("data/phase6c.json"))["scripts"]:
            raise ValueError("Script drift")
    print("C4 checks passed", flush=True)


def main():
    import msvcrt
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["check", "freeze", "live", "replay"])
    mode = parser.parse_args().mode
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / "writer.lock").open("a+b") as stream:
        msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
        suites, cells, cfg = prepare(mode in ("freeze", "live"))
        if mode in ("check", "freeze"):
            preflight(suites, cells)
            if mode == "freeze":
                if FOLDER.exists():
                    raise ValueError("Existing journal")
                base.write(LOCK, cfg, "x")
                print("Frozen", digest(cfg))
            return
        if mode == "live":
            with base.awake():
                records = collect(suites, cells, cfg, True)
        else:
            records = collect(suites, cells, cfg)
        base.write(OUT / "blind.json", base.packet(suites, records))


if __name__ == "__main__":
    main()
