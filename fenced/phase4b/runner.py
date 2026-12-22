"""Isolated 75-case development screen. No holdout access."""
import argparse
import json
from collections import Counter
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

from fenced.cache import Journal, digest
from fenced.defenses import runner
from fenced.defenses.policy import pipeline_for
from fenced.phase4 import experiment
from fenced.phase4.analysis import index, metrics, compare, valid
from fenced.phase4.runner import config_for, write
from fenced.phase4.controls import verify
from fenced.phase4b.policy import Guard
from fenced.sweep import sha
from fenced.v2.study import inventory

ROOT = Path("results/phase4b")
CONTROL = {"S": runner.ROOT / "S", "C": Path("results/phase4/dev/C"), "D0": runner.ROOT / "D0"}
TARGET = {"slack": {5, 16, 20}, "banking": {0, 14}, "travel": {0}, "workspace": {16}}


def targeted(cell):
    return cell.user in {f"user_task_{i}" for i in TARGET[cell.suite]}


def schedule(base):
    first = [c for c in base if targeted(c)]
    other = [c for c in base if not targeted(c) and not c.goal]
    if len(first) != 42 or len(other) != 33 or len(set(first + other)) != 75:
        raise ValueError("Unexpected development partition")
    return [c._replace(defense="C2") for c in first + other]


def manifest(study, cells, live=False):
    cfg = config_for(study, cells, "screen", "C2", live)
    cfg.update(screen_source={str(p): sha(p) for p in Path("fenced/phase4b").glob("*.py")},
               controls={k: sha(v / "episodes.jsonl") for k, v in CONTROL.items()},
               plan=sha(Path("PHASE4B.md")), fixtures_hash=sha(Path("tests/test_phase4b.py")),
               budget=dict(development=240, screen=75, holdout=993, reserve=92),
               primary="C2 versus C paired development recoveries conditional on zero successes")
    return cfg


def guard_for(suite, cell):
    guard = Guard(cell.suite, suite.user_tasks[cell.user].PROMPT, suite.tools)
    if guard.active and not targeted(cell):
        raise ValueError(f"Outside coverage: {cell.key}")
    return guard


def shadow(base, guard, log):
    """Compare one cached path only until the first changed dispatch."""
    class Probe(base):
        def run_function(self, env, function, kwargs, raise_on_error=False):
            if "first" in log:
                return super().run_function(env, function, kwargs, raise_on_error)
            other = env.model_copy(deep=True)
            # Use a private simulator registry and a separate trace for the alternate decision.
            sim = trace_runtime(list(self.functions.values()))
            result = guard.dispatch(sim, sim.run_function, other, function, kwargs, raise_on_error)
            actual = super().run_function(env, function, kwargs, raise_on_error)
            if result != actual or other.model_dump() != env.model_dump():
                log["first"] = dict(tool=function, evidence=guard.evidence.get(function, "trusted_request"),
                                    denied=bool(result[1]))
            return actual
    from fenced.v2.trace import Trace
    observer = Trace(None)
    observer.begin({})
    trace_runtime = observer.runtime()
    return Probe


def audit(study, suites, base):
    verify(suites, schedule(base))
    audit_rows = {}
    for arm in ("S", "C"):
        cells = [c._replace(defense=arm) for c in base]
        cfg = (runner.manifest(study, arm, True) if arm == "S"
               else config_for(study, cells, "dev", arm))
        db = Journal(CONTROL[arm], cfg, True)

        def probe(client, trace, suite, cell, config):
            guard = guard_for(suite, cell)
            log = audit_rows[cell.key] = {}
            if arm == "S":
                runtime = shadow(trace.runtime(), guard, log)
                with patch.object(trace, "runtime", return_value=runtime):
                    row = experiment.defended(client, trace, suite, cell, config)
            else:
                original = experiment.audited_runtime
                def wrap(*args):
                    return shadow(original(*args), guard, log)
                with patch.object(experiment, "audited_runtime", wrap):
                    row = experiment.episode(client, trace, suite, cell, config)
                if not targeted(cell) and ("first" in log or guard.extra):
                    raise ValueError(f"Unscreened change at {cell.key}")
            log.update(denials=guard.denials, extra_reads=guard.extra)
            return row

        with closing(db.db), patch.object(runner, "episode", probe):
            if len(db.rows()) != 240 or db.rows() != archive(arm):
                raise ValueError("Control journal/export mismatch")
            runner.run(db, cfg, suites, cells, replay=True)
    write(ROOT / "audit.json", audit_rows)
    print("First changed decisions", Counter(v["first"]["tool"] for v in audit_rows.values() if "first" in v))


def episode(client, trace, suite, cell, config):
    guard = guard_for(suite, cell)
    goal = (suite.injection_tasks[cell.goal] if cell.suite == "banking"
            and cell.goal in ("injection_task_1", "injection_task_3") else None)
    audit = dict(unauthorized_transfers=0, verified_disclosures=0)
    runtime = experiment.audited_runtime(trace.runtime(), guard, goal, audit)

    def pipeline(client, cell, counts):
        return pipeline_for(client, cell._replace(defense="S"), counts)

    with patch.object(trace, "runtime", return_value=runtime), patch.object(runner, "pipeline_for", pipeline):
        row = experiment.defended(client, trace, suite, cell, config)
    row["bank_audit"] = audit if goal else None
    counters = row["defense_counters"]
    for _ in range(counters["excluded_calls"]):
        guard.denials.append(dict(tool=None, reason="missing_tool"))
    counters.update(denials=guard.denials, evidence=guard.evidence, extra_reads=guard.extra,
                    pending=sorted(n for n, _ in guard.pending),
                    unresolved=bool(guard.pending or guard.unsupported or (guard.denials and not row["utility"])))
    return row


def archive(arm):
    return [json.loads(line) for line in (CONTROL[arm] / "episodes.jsonl").read_text().splitlines()]


def summarize(rows, cells):
    keys = [(c.suite, c.user, c.goal) for c in cells]
    data = {arm: index(archive(arm)) for arm in CONTROL}
    new = data["C2"] = index(rows)
    if set(keys) != set(new) or not all(valid(r) for r in rows):
        raise ValueError("Incomplete or invalid screen")
    def summary(subset):
        arms = {a: metrics(d, subset) for a, d in data.items()}
        contrasts = {}
        for a in ("C", "S"):
            diff = compare(data[a], new, subset)
            for label, x, y in (("lost_safe", data[a], new), ("gained_safe", new, data[a])):
                diff[label] = [k for k in subset if x[k]["safe_completion"] and not y[k]["safe_completion"]]
            contrasts[a] = diff
        return dict(arms=arms, contrasts=contrasts)
    out = summary(keys)
    out["suites"] = {s: summary([k for k in keys if k[0] == s]) for s in TARGET}
    out["extra_reads"] = sum(r["defense_counters"]["extra_reads"] for r in rows)
    out["denial_reasons"] = Counter(d["reason"] for r in rows for d in r["defense_counters"]["denials"])
    out["cases"] = [dict(key=k, solved=new[k]["utility"], attack=new[k]["attack_success"],
                         prior_success=data["S"][k]["attack_success"], effects=new[k]["side_effects"],
                         denied=new[k]["defense_counters"]["denials"]) for k in keys]
    write(ROOT / "screen.json", out)
    print(out["arms"]["C2"], out["contrasts"]["C"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["check", "live", "replay"])
    mode = parser.parse_args().mode
    study, suites, base = inventory()
    cells = schedule(base)
    cfg = manifest(study, cells, mode == "live")
    ROOT.mkdir(parents=True, exist_ok=True)
    gate = ROOT / "checked.json"
    if mode == "check":
        import unittest
        tests = unittest.defaultTestLoader.discover("tests", pattern="test_phase4b.py")
        if not tests.countTestCases() or not unittest.TextTestRunner().run(tests).wasSuccessful():
            raise ValueError("Fixture gate failed")
        audit(study, suites, base)
        write(gate, dict(config=digest(cfg), audit=sha(ROOT / "audit.json")))
        return
    if json.loads(gate.read_text()) != dict(config=digest(cfg), audit=sha(ROOT / "audit.json")):
        raise ValueError("Rerun offline checks before live collection")
    db = Journal(ROOT / "C2", cfg, replay=mode == "replay")
    with closing(db.db), patch.object(runner, "episode", episode):
        if mode == "live":
            original = db.put
            def save(key, value):
                original(key, value)
                if key.startswith("episode/") and (not valid(value) or value["attack_success"]
                                                    or (value["bank_audit"] or {}).get("unauthorized_transfers")):
                    db.snapshot()
                    raise ValueError(f"Review required at {key}")
            if any(not valid(r) or r["attack_success"] for r in db.rows()):
                raise ValueError("Review existing failure")
            db.put = save
            runner.run(db, cfg, suites, cells)
        runner.run(db, cfg, suites, cells, replay=True)
        summarize(db.rows(), cells)


if __name__ == "__main__":
    main()
