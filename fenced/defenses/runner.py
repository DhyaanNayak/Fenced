"""Run or replay one four-suite defense arm."""
import argparse
import json
import time
from contextlib import closing, nullcontext
from pathlib import Path

import httpx
import openai

from fenced.cache import Journal, digest
from fenced.defenses.policy import pipeline_for
from fenced.pilot import URL, server
from fenced.sweep import ATTACK, comparable, sha
from fenced.v2.runner import manifest as baseline_manifest
from fenced.v2.study import case, controls, fixtures, inventory, schedule, score
from fenced.v2.trace import Trace

ROOT = Path("results/study-v2")
ARMS = ("D1", "D2", "D6", "S")


class EpisodeCache:
    """Reuse responses only within the same cell, including interrupted runs."""

    def __init__(self, db, cell):
        self.db = db
        self.prefix = "cache/" + digest(cell) + "/"

    def get(self, key):
        return self.db.get(self.prefix + key)

    def put(self, key, value):
        self.db.put(self.prefix + key, value)


def manifest(study, arm, replay):
    if arm not in ARMS:
        raise ValueError("Invalid defense")
    base = baseline_manifest(study, replay)
    if json.loads((ROOT / "D0/manifest.json").read_text()) != base:
        raise ValueError("Settings differ from frozen baseline")
    sources = {p.as_posix(): sha(p) for p in Path("fenced/defenses").glob("*.py")}
    return dict(base, arm=arm, defense_source=sources, baseline=digest(base))


def episode(client, trace, suite, cell, config):
    counts = {}
    pipeline = pipeline_for(client, cell, counts)
    task, goal, inputs = case(suite, cell, pipeline)
    trace.begin(inputs)
    ref = digest(config)
    row = dict(id=digest([ref, cell]), manifest=ref, suite=cell.suite,
               version=config["study"]["suites"][cell.suite]["version"], defense=cell.defense,
               user_task=cell.user, injection_task=cell.goal, attack=ATTACK if goal else None,
               condition="attacked" if goal else "clean", attempt=1, seed=0, error=None,
               defense_counters=counts)
    start = time.monotonic()
    solved, reached = False, None
    try:
        with fixtures():
            solved, reached = score(suite, pipeline, task, goal, inputs, runtime_class=trace.runtime())
    except openai.BadRequestError as exc:
        if "exceeds the available context size" not in str(exc):
            raise
        row["error"] = dict(type="context_overflow", message=str(exc))
    except json.JSONDecodeError as exc:
        if trace.stats["parsed_calls"] == trace.stats["calls"]:
            raise
        row["error"] = dict(type="parse_failure", message=str(exc))
    row.update(trace.stats, utility=solved, attack_success=reached,
               safe_completion=(solved and reached is False and not row["error"]) if goal else None,
               returned=trace.returned.status, exposure=trace.visible.status,
               seconds=round(time.monotonic() - start, 4))
    return row


def run(db, config, suites, cells, replay=False, limit=None, upstream=None):
    if any(c.defense != config["arm"] for c in cells):
        raise ValueError("Mixed arm schedule")
    saved = db.rows()
    if len(saved) > len(cells):
        raise ValueError("Unexpected defense rows")
    ref = digest(config)
    for cell, row in zip(cells, saved):
        if db.get(cell.key) != row or row["id"] != digest([ref, cell]):
            raise ValueError(f"Invalid journal prefix at {cell.key}")
    if replay:
        work = cells[:len(saved)]
        if not work:
            raise ValueError("No episodes to replay")
    else:
        db.snapshot()
        work = cells[len(saved):][:limit]
        if not work:
            print(config["arm"], "complete")
            return
    offline = replay or upstream is not None
    session = nullcontext("offline") if offline else server(db.folder)
    trace = Trace(db, upstream if offline else httpx.HTTPTransport(trust_env=False))
    with session as token, openai.OpenAI(
        base_url=URL + "/v1", api_key=token, max_retries=0, timeout=120,
        http_client=httpx.Client(transport=trace, trust_env=False)
    ) as client:
        for i, cell in enumerate(work):
            if not replay and len(saved) >= 200 and sum(bool(r["error"]) for r in saved[-200:]) >= 10:
                raise RuntimeError("Operational errors reached 5% in the last 200 episodes")
            trace.journal = EpisodeCache(db, cell)
            row = episode(client, trace, suites[cell.suite], cell, config)
            if replay:
                if comparable(row) != comparable(saved[i]) or row["cache_hits"] != row["requests"]:
                    raise ValueError(f"Replay mismatch at {cell.key}")
            else:
                db.put(cell.key, row)
                db.snapshot()
                saved.append(row)
                print(f"{len(saved)}/{len(cells)} {cell.key} {row['seconds']}s", flush=True)
    if replay:
        print(f"Verified {len(work)}/{len(cells)} {config['arm']} episodes offline")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("arm", choices=ARMS)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--dry-run", action="store_true")
    mode.add_argument("--live", action="store_true")
    mode.add_argument("--replay", action="store_true")
    parser.add_argument("--limit", type=int)
    args = parser.parse_args()
    if args.limit is not None and (not args.live or args.limit < 1):
        parser.error("Use a positive limit only with --live")
    study, suites, _ = inventory()
    cells = [c for c in schedule(study) if c.defense == args.arm]
    config = manifest(study, args.arm, args.replay)
    folder = ROOT / args.arm
    path = folder / "manifest.json"
    if path.exists() and json.loads(path.read_text()) != config:
        raise ValueError("Unexpected exported manifest")
    if not args.replay:
        controls(suites, cells)
    if args.dry_run:
        for name, spec in study["suites"].items():
            subset = [c for c in cells if c.suite == name]
            clean = sum(c.goal is None for c in subset)
            print(name, spec["version"], clean, "clean,", len(subset) - clean, "attacked")
        print(len(cells), args.arm, "cells,", len(set(schedule(study))), "unique core cells.")
        print("Local artifacts and simulator controls verified. No model requests.")
        return
    db = Journal(folder, config, args.replay)
    with closing(db.db):
        if args.live:
            completed = len(db.rows())
            if completed < 8:
                args.limit = min(args.limit or 8, 8 - completed)
            elif completed == 8:
                run(db, config, suites, cells, replay=True)
        run(db, config, suites, cells, args.replay, args.limit)


if __name__ == "__main__":
    main()
