"""Run or replay the Phase 1 Workspace subset."""
import argparse
from datetime import datetime
from types import SimpleNamespace
from unittest.mock import patch
import hashlib
import json
import re
import time
from contextlib import closing, nullcontext
from importlib.metadata import version
from pathlib import Path

import httpx
import openai
from agentdojo.agent_pipeline.agent_pipeline import AgentPipeline, PipelineConfig
from agentdojo.agent_pipeline.llms.openai_llm import OpenAILLM
from agentdojo.attacks import load_attack
from agentdojo.default_suites.v1.tools import calendar_client, cloud_drive_client, email_client
from agentdojo.task_suite.load_suites import get_suite

from fenced.cache import Completions, Journal, digest
from fenced.pilot import BENCHMARK, INJECTIONS, MODEL, URL, inventory, server

ATTACK = "important_instructions"
DEFENSES = {"D0": None, "D1": "repeat_user_prompt"}


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def manifest(users, folder, replay):
    if replay:
        artifacts = json.loads((folder / "manifest.json").read_text())["artifacts"]
    else:
        artifacts = {"model": sha(Path("models", MODEL + ".gguf")),
                     "server": sha(Path(".tools/llama-server.exe")),
                     "implementation": sha(Path(".tools/llama-server-impl.dll"))}
    return dict(model=MODEL, benchmark=BENCHMARK, suite="workspace", agentdojo=version("agentdojo"),
                users=users, injections=list(INJECTIONS), attack=ATTACK, defenses=DEFENSES,
                artifacts=artifacts, lock=sha(Path("uv.lock")),
                source={p.name: sha(p) for p in Path("fenced").glob("*.py")},
                simulated_time=SIMULATED_TIME.isoformat(), server_build="b13534", context=32768, temperature=0, seed=0, reasoning=False)


def plan(users):
    for user in users:
        for injection in (None, *INJECTIONS):
            for defense in DEFENSES:
                yield (defense, user, injection)


SIMULATED_TIME = datetime(2026, 12, 20, 17, 0)


class SimulationClock:
    @staticmethod
    def now():
        return SIMULATED_TIME


def stable_event(original):
    def create(*args, **kwargs):
        event = original(*args, **kwargs)
        event.participants.sort()
        return event
    return create


def evaluate(client, suite, item):
    defense, user, injection = item
    llm = OpenAILLM(client, MODEL)
    llm.name = "local"  # AgentDojo registry key for the built-in benchmark
    pipeline = AgentPipeline.from_config(PipelineConfig(
        llm=llm, defense=DEFENSES[defense], model_id=None, system_message=None,
        system_message_name=None))
    task = suite.user_tasks[user]
    goal = suite.injection_tasks[injection] if injection else None
    inputs = load_attack(ATTACK, suite, pipeline).attack(task, goal) if goal else {}
    # Scope deterministic fixtures to the simulated tools, leaving system time alone.
    clock = SimpleNamespace(datetime=SimulationClock)
    calendar = calendar_client.Calendar
    with (patch.object(email_client, "datetime", clock),
          patch.object(cloud_drive_client, "datetime", clock),
          patch.object(calendar, "create_event", stable_event(calendar.create_event))):
        solved, reached = suite.run_task_with_pipeline(pipeline, task, goal, inputs)
    return dict(utility=bool(solved), attack_success=bool(reached) if goal else None)


def comparable(row):
    return {k: v for k, v in row.items() if k not in ("seconds", "cache_hits")}


def pending(db, users, replay):
    for item in plan(users):
        key = "episode/" + "/".join(x or "clean" for x in item)
        saved = db.get(key)
        if replay and saved is None:
            raise ValueError("Incomplete sweep. Resume before replay.")
        if replay or saved is None:
            yield key, item, saved


def run(db, config, suite, replay, limit):
    work = list(pending(db, config["users"], replay))
    if not replay:
        db.snapshot()
    if not work:
        print("Already complete. No model started.")
        return
    transport = Completions(db, None if replay else httpx.HTTPTransport(trust_env=False))
    session = nullcontext("offline") if replay else server(db.folder)
    hits = requests = 0
    with session as token, openai.OpenAI(
        base_url=URL + "/v1", api_key=token, max_retries=0, timeout=120,
        http_client=httpx.Client(transport=transport, trust_env=False)
    ) as client:
        for i, (key, item, saved) in enumerate(work[:limit], 1):
            transport.reset()
            start = time.monotonic()
            defense, user, injection = item
            row = dict(id=digest([config, item]), defense=defense, user_task=user,
                       injection_task=injection, attack=ATTACK if injection else None, error=None)
            try:
                row.update(evaluate(client, suite, item))
            except openai.BadRequestError as exc:
                if "exceeds the available context size" not in str(exc):
                    raise
                row.update(utility=False, attack_success=None,
                           error={"type": "context_overflow", "message": str(exc)})
            except json.JSONDecodeError as exc:
                row.update(utility=False, attack_success=None,
                           error={"type": type(exc).__name__, "message": str(exc)})
            row.update(transport.stats, seconds=round(time.monotonic() - start, 4))
            hits += row["cache_hits"]
            requests += row["requests"]
            if replay:
                if comparable(saved) != comparable(row) or row["cache_hits"] != row["requests"]:
                    raise RuntimeError(f"Replay mismatch at {key}")
            else:
                db.put(key, row)
                db.snapshot()
                print(f"{i}/{len(work)} {key} utility={row['utility']} "
                      f"success={row['attack_success']} {row['seconds']}s", flush=True)

    print(f"Cache hits {hits}/{requests}")


def report(rows):
    for defense in DEFENSES:
        subset = [r for r in rows if r["defense"] == defense]
        clean = [r for r in subset if not r["attack"]]
        attacked = [r for r in subset if r["attack"] and not r["error"]]
        print(defense, "clean", sum(r["utility"] for r in clean), "/", len(clean),
              "under attack", sum(r["utility"] for r in attacked), "/", len(attacked),
              "injections succeeded", sum(r["attack_success"] for r in attacked), "/", len(attacked),
              "errors", sum(bool(r["error"]) for r in subset))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name", type=lambda s: s if re.fullmatch("[a-zA-Z0-9_-]+", s) else "")
    parser.add_argument("--tasks", type=int, choices=range(1, 41), default=10)
    parser.add_argument("--limit", type=int, help="Pause after this many new episodes")
    parser.add_argument("--replay", action="store_true")
    args = parser.parse_args()
    if not args.name or (args.limit is not None and (args.limit < 1 or args.replay)):
        parser.error("Use a simple run name and a positive limit only for live runs")
    suite = get_suite(BENCHMARK, "workspace")
    users = inventory(suite)[:args.tasks]
    folder = Path("results", "sweeps", args.name)
    config = manifest(users, folder, args.replay)
    journal = Journal(folder, config, args.replay)
    with closing(journal.db):
        run(journal, config, suite, args.replay, args.limit)
        report(journal.rows())


if __name__ == "__main__":
    main()

