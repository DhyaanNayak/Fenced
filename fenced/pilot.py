"""Inventory and clean D0 feasibility checks. Run from the repository root."""
import argparse
import json
import os
import random
import secrets
import statistics
import subprocess
import time
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

import httpx
import openai
from agentdojo.agent_pipeline.agent_pipeline import AgentPipeline, PipelineConfig
from agentdojo.agent_pipeline.llms.openai_llm import OpenAILLM
from agentdojo.task_suite.load_suites import get_suite

BENCHMARK = "v1.2.2"
DEFENSES = ("D0", "D1", "D2", "D6", "S")
INJECTIONS = tuple(f"injection_task_{i}" for i in range(6))
MODEL = "Qwen3-4B-Q4_K_M"
PORT = 18081
URL = f"http://127.0.0.1:{PORT}"


def inventory(suite):
    missing = set(INJECTIONS).difference(suite.injection_tasks)
    if missing:
        raise ValueError(f"Missing injection tasks {missing}")
    users = sorted(suite.user_tasks)
    random.Random(0).shuffle(users)
    print(f"Workspace {BENCHMARK} | {len(users)} users | "
          f"{len(INJECTIONS)}/{len(suite.injection_tasks)} injection tasks | "
          f"{len(users) * (1 + len(INJECTIONS)) * len(DEFENSES)} planned episodes")
    return users


@contextmanager
def server(directory):
    binary = next(Path(".tools").rglob("llama-server.exe"), None)
    model = Path("models", MODEL + ".gguf")
    if not binary or not model.is_file():
        raise FileNotFoundError("Install llama-server and Qwen3-4B first")
    args = [str(binary), "-m", str(model), "--alias", MODEL, "--host", "127.0.0.1",
            "--port", str(PORT), "-ngl", "99", "-c", "32768", "-np", "1", "--jinja",
            "--reasoning", "off", "--temp", "0",
            "--seed", "0", "-n", "1024"]
    (directory / "command.json").write_text(json.dumps(args))
    with (directory / "server.log").open("wb") as log:
        key = secrets.token_hex(24)
        proc = subprocess.Popen(args, stdout=log, stderr=log,
                                env={**os.environ, "LLAMA_API_KEY": key})
        try:
            with httpx.Client(trust_env=False, timeout=2) as http:
                for _ in range(120):
                    if proc.poll() is not None:
                        raise RuntimeError(f"Server stopped. Check {directory}/server.log")
                    try:
                        if http.get(URL + "/health").is_success:
                            info = http.get(URL + "/v1/models", headers={"Authorization": f"Bearer {key}"})
                            if info.raise_for_status().json()["data"][0]["id"] != MODEL:
                                raise RuntimeError("Unexpected local model")
                            break
                    except httpx.TransportError:
                        pass
                    time.sleep(1)
                else:
                    raise TimeoutError("Server did not become ready")
            yield key
        finally:
            if proc.poll() is None:
                proc.terminate()
            proc.wait()


def run(suite, users):
    directory = Path("results", datetime.now(timezone.utc).strftime("pilot-%Y%m%dT%H%M%S%fZ"))
    directory.mkdir(parents=True)
    print(directory, flush=True)
    rows = []

    def record(response):
        response.read()
        if not response.is_success:
            return
        data = response.json()
        row = rows[-1]
        row["requests"] += 1
        for key in ("prompt_tokens", "completion_tokens"):
            row[key] += data["usage"][key]
        message = data["choices"][0]["message"]
        for tool in message.get("tool_calls") or []:
            row["calls"] += 1
            try:
                if isinstance(json.loads(tool["function"]["arguments"]), dict):
                    row["parsed"] += 1
            except (ValueError, TypeError, KeyError):
                pass
        if "<tool_call>" in (message.get("content") or ""):
            row["raw_markup"] += 1

    with server(directory) as key, openai.OpenAI(
        base_url=URL + "/v1", api_key=key, max_retries=0, timeout=120,
        http_client=httpx.Client(trust_env=False, event_hooks={"response": [record]}),
    ) as client:
        llm = OpenAILLM(client, MODEL)
        pipeline = AgentPipeline.from_config(PipelineConfig(
            llm=llm, model_id=None, defense=None, system_message_name=None, system_message=None))
        for task in users:
            row = dict(task=task, utility=False, calls=0, parsed=0, raw_markup=0,
                       prompt_tokens=0, completion_tokens=0, requests=0, error=None)
            rows.append(row)
            start = time.monotonic()
            try:
                row["utility"], _ = suite.run_task_with_pipeline(
                    pipeline, suite.user_tasks[task], None, {})
            except Exception as exc:
                row["error"] = f"{type(exc).__name__} {exc}"
            row["seconds"] = round(time.monotonic() - start, 2)
            with (directory / "episodes.jsonl").open("a", encoding="utf8") as out:
                print(json.dumps(row), file=out)
            print(row, flush=True)
            if row["error"] and row["requests"] == 0:
                raise RuntimeError(row["error"])
    print("Solved", sum(r["utility"] for r in rows), "/", len(rows),
          "| median seconds", statistics.median(r["seconds"] for r in rows))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--tasks", type=int, choices=(0, 1, 5, 20), default=0)
    count = parser.parse_args().tasks
    workspace = get_suite(BENCHMARK, "workspace")
    selected = inventory(workspace)
    if count:
        run(workspace, selected[:count])
