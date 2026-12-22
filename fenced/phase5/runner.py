"""Frozen holdout. Run one writer, three separate journals and offline replay."""
import argparse
import json
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

from fenced.cache import Journal, digest
from fenced.defenses import runner
from fenced.phase4 import experiment
from fenced.phase4.analysis import report, index
from fenced.phase4.controls import verify
from fenced.phase4.runner import ROOT, config_for, freeze_spec, write
from fenced.phase4.selection import selection
from fenced.phase4b import runner as screen
from fenced.phase4b.policy import Guard
from fenced.sweep import sha
from fenced.v2.study import inventory

OUT = ROOT / "phase5"
ARMS = ("D0", "S", "C2")
FREEZE = OUT / "freeze.json"


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def unrestricted_schedule_guard(suite, cell):
    # Only the 75-case screen had an ID-based coverage assertion.
    return Guard(cell.suite, suite.user_tasks[cell.user].PROMPT, suite.tools)


def candidate(client, trace, suite, cell, config):
    with patch.object(screen, "guard_for", unrestricted_schedule_guard):
        return screen.episode(client, trace, suite, cell, config)


def analysis(rows, cells):
    # The original paired analysis uses C as its internal candidate key.
    results = report(dict(D0=rows["D0"], S=rows["S"], C=rows["C2"]), cells)
    data = {a: index(group) for a, group in rows.items()}
    for name, group in [("overall", results["overall"]), *results["suites"].items()]:
        group["arms"]["C2"] = group["arms"].pop("C")
        keys = [k for k in data["C2"] if name == "overall" or k[0] == name]
        counters = [data["C2"][k]["defense_counters"] for k in keys]
        group["arms"]["C2"].update(extra_reads=sum(c["extra_reads"] for c in counters),
                                   denied_episodes=sum(bool(c["denials"]) for c in counters))
        for arm, contrast in group["contrasts"].items():
            for label, x, y in (("lost_safe", arm, "C2"), ("gained_safe", "C2", arm)):
                contrast[label] = [k for k in keys if data[x][k]["safe_completion"]
                                   and not data[y][k]["safe_completion"]]
            contrast["lost_safe_with_denial"] = [k for k in contrast["lost_safe"]
                                                 if data["C2"][k]["defense_counters"]["denials"]]
    macro = results["equal_suite_means"]
    macro["C2"] = macro.pop("C")
    return results


def prepare(live=False):
    study, suites, base = inventory()
    cells, prompts = selection(study, suites)
    prior = screen.manifest(study, screen.schedule(base))
    if prior != read(screen.ROOT / "C2/manifest.json"):
        raise ValueError("C2 differs from screened version")
    reviews = read(Path("fenced/phase5/review.json"))
    dev = read(ROOT / "development.json")
    freeze_spec(study, cells, prompts, dev, reviews)
    files = {p.as_posix(): sha(p) for p in Path("fenced/phase5").glob("*.py")}
    configs = {}
    for arm in ARMS:
        schedule = [c._replace(defense=arm) for c in cells]
        cfg = config_for(study, schedule, "phase5", arm, live and arm == "D0")
        cfg.update(phase5=files, screened=digest(prior), budget=prior["budget"],
                   review=digest(reviews), prompts=digest(prompts),
                   primary="C2 minus S successful injections over scheduled attacked cases",
                   draws=10000, bootstrap_seed=0)
        configs[arm] = cfg
    lock = dict(configs={a: digest(cfg) for a, cfg in configs.items()}, decisions=reviews,
                development=digest(dev), screen=sha(screen.ROOT / "screen.json"),
                review=sha(Path("PHASE4B_RESULTS.md")), cases=[list(c) for c in cells])
    return suites, cells, configs, lock


def collect(suites, cells, configs, replay):
    rows = {}
    for arm, cfg in configs.items():
        schedule = [c._replace(defense=arm) for c in cells]
        db = Journal(OUT / arm, cfg, replay)
        execute = candidate if arm == "C2" else experiment.episode
        with closing(db.db), patch.object(runner, "episode", execute):
            if replay and len(db.rows()) != len(schedule):
                raise ValueError(f"Incomplete {arm}")
            runner.run(db, cfg, suites, schedule, replay=replay)
            rows[arm] = db.rows()
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["freeze", "live", "replay"])
    action = parser.parse_args().action
    suites, cells, configs, lock = prepare(action != "replay")
    if action == "freeze":
        if FREEZE.exists() or any((OUT / a).exists() for a in ARMS):
            raise ValueError("Existing holdout")
        verify(suites, cells)
        OUT.mkdir(parents=True, exist_ok=True)
        write(FREEZE, lock, "x")
        print("Verified 331 cases. Frozen", digest(lock), flush=True)
        return
    if read(FREEZE) != lock:
        raise ValueError("Freeze mismatch")
    if action == "live":
        collect(suites, cells, configs, False)
    rows = collect(suites, cells, configs, True)
    result = analysis(rows, cells)
    write(OUT / "results.json", dict(freeze=digest(lock), **result))
    print("Replayed all 993 outcomes", flush=True)


if __name__ == "__main__":
    main()
