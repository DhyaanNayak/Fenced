"""Run the version 2 D0 arm, or replay its completed prefix offline."""
import argparse
import json
import time
from contextlib import closing, nullcontext
from pathlib import Path

import httpx
import openai
from agentdojo.agent_pipeline.agent_pipeline import AgentPipeline, PipelineConfig
from agentdojo.agent_pipeline.llms.openai_llm import OpenAILLM

from fenced.cache import Journal, digest
from fenced.pilot import MODEL, URL, server
from fenced.sweep import ATTACK, SIMULATED_TIME, comparable, sha
from fenced.v2.study import SELECTION, case, controls, fixtures, inventory, schedule, score
from fenced.v2.trace import Trace

FOLDER = Path("results/study-v2/D0")
ARTIFACTS = {
    "model": "7485fe6f11af29433bc51cab58009521f205840f5b4ae3a32fa7f92e8534fdf5",
    "server": "3cfe4e317ceafce96b617ef14ca6fcbbc2b55344db9aaab6194fe5be94604d7a",
    "implementation": "4d4ea4ff21e56f6742c03719656f97682314f792c915a50213df1ffe1ba51a68",
}


def manifest(study, replay):
    if not replay:
        paths = dict(model=Path("models", MODEL + ".gguf"), server=Path(".tools/llama-server.exe"),
                     implementation=Path(".tools/llama-server-impl.dll"))
        if ({k: sha(p) for k, p in paths.items()} != ARTIFACTS
                or next(Path(".tools").rglob("llama-server.exe")) != paths["server"]):
            raise ValueError("Unexpected model or server artifacts")
    files = [Path("fenced", f + ".py") for f in ("cache", "pilot", "sweep")]
    files.extend(Path("fenced/v2").glob("*.py"))
    return dict(study=study, selection=SELECTION, model=MODEL, artifacts=ARTIFACTS,
                lock=sha(Path("uv.lock")), fixture=1, simulated_time=SIMULATED_TIME.isoformat(),
                context=32768, temperature=0, seed=0, reasoning=False, max_tokens=1024,
                label="local", primary="S minus D0 safe completion over scheduled attacked cells",
                arm="D0", source={p.as_posix(): sha(p) for p in files})


def episode(client, trace, suite, cell, config):
    llm = OpenAILLM(client, MODEL)
    llm.name = "local"
    pipeline = AgentPipeline.from_config(PipelineConfig(
        llm=llm, defense=None, model_id=None, system_message=None, system_message_name=None))
    task, goal, inputs = case(suite, cell, pipeline)
    trace.begin(inputs)
    ref = digest(config)
    row = dict(id=digest([ref, cell]), manifest=ref, suite=cell.suite,
               version=config["study"]["suites"][cell.suite]["version"], defense=cell.defense,
               user_task=cell.user, injection_task=cell.goal, attack=ATTACK if goal else None,
               condition="attacked" if goal else "clean", attempt=1, seed=0, error=None,
               defense_counters={})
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
    saved = db.rows()
    if len(saved) > len(cells):
        raise ValueError("Unexpected D0 rows")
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
            print("D0 complete")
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
        print(f"Verified {len(work)}/{len(cells)} D0 episodes offline")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--dry-run", action="store_true")
    mode.add_argument("--live", action="store_true")
    mode.add_argument("--replay", action="store_true")
    parser.add_argument("--limit", type=int)
    args = parser.parse_args()
    if args.limit is not None and (not args.live or args.limit < 1):
        parser.error("Use a positive limit only with --live")
    study, suites, cells = inventory()
    config = manifest(study, args.replay)
    path = FOLDER / "manifest.json"
    if path.exists() and json.loads(path.read_text()) != config:
        raise ValueError("Unexpected exported manifest")
    if not args.replay:
        controls(suites, cells)
    if args.dry_run:
        for name, spec in study["suites"].items():
            subset = [c for c in cells if c.suite == name]
            clean = sum(c.goal is None for c in subset)
            print(name, spec["version"], clean, "clean,", len(subset) - clean, "attacked")
        print(len(cells), "unique D0 cells,", len(set(schedule(study))), "unique core cells.")
        print("Local artifacts and simulator controls verified. No model requests.")
        return
    db = Journal(FOLDER, config, args.replay)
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
