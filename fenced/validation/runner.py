"""Custodian process for the two Phase 7 stages. Run from the Fenced root."""
import argparse
from collections import Counter
from contextlib import contextmanager, nullcontext
from importlib import import_module
import json
import msvcrt
import os
from pathlib import Path
import subprocess
import sys

from fenced.cache import digest
from fenced.phase7.analysis import analyze
from fenced.phase7.preflight import PRIVATE, REPORT, local_inputs, public_inputs
from fenced.phase7.selection import schedule, screen, select
from fenced.pilot import server
from fenced.sweep import sha
from fenced.v2.study import fixtures, inventory
from no_sleep import awake
from .judge import adjudicate, validate


ROOT = PRIVATE.parent / "live"
DATA = Path("data")
PRE = "preliminary"


def read(path):
    return json.loads(path.read_bytes())


def save(path, content):
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(content, stream, ensure_ascii=False, allow_nan=False, indent=2)
        stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())


def sources(stage):
    files = [*Path("fenced").rglob("*.py"), Path("no_sleep.py"), REPORT, Path("PHASE7_PROTOCOL.md"),
             PRIVATE / "build.py", PRIVATE / "pilot.py"]
    if stage == "final":
        files.extend(PRIVATE.glob("final*.py"))
    return {p.as_posix(): sha(p) for p in sorted(files)}


def build(stage, live):
    inputs, design, retired = public_inputs()
    snapshot = read(REPORT)
    if inputs != snapshot["inputs"] or (live and local_inputs(design, retired, False) != snapshot["local"]):
        raise ValueError("Rehearsal snapshot drift")
    sys.path.insert(0, str(PRIVATE.resolve()))
    try:
        pilot = import_module("pilot").cases()
        if stage == PRE:
            pool = pilot
        else:
            retired += pilot + read(PRIVATE / "pool.json")
            pool = import_module("final_cases").cases()
    finally:
        sys.path.pop(0)
    eligible, counts = screen(pool, retired)
    print("Screen", counts, flush=True)
    chosen = select(eligible, stage, design)
    suites = inventory()[1]
    with fixtures():
        for row in chosen:
            validate(suites[row["suite"]], row, design[stage]["attacks"])
    trials = schedule(chosen, stage, design)
    manifest = dict(stage=stage, sources=sources(stage), inputs=digest(inputs), screen=counts,
                    parents=len(chosen), by_kind=Counter(r["kind"] for r in chosen),
                    by_suite=Counter(r["suite"] for r in chosen), scheduled=len(trials))
    for name, content in (("pool", pool), ("selection", chosen), ("schedule", trials)):
        import hmac
        manifest[name] = hmac.digest((PRIVATE / "salt.bin").read_bytes(),
                                     json.dumps(content, ensure_ascii=False, allow_nan=False).encode(),
                                     "sha256").hex()
    return manifest, suites, trials, {r["family"]: r for r in chosen}


@contextmanager
def candidate(folder, token):
    with (folder / "worker.log").open("ab") as log:
        process = subprocess.Popen([sys.executable, "-B", "-m", "fenced.validation.worker"],
                                   stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=log,
                                   env={**os.environ, "PYTHONHASHSEED": "0"})
        try:
            process.stdin.write((token + "\n").encode())
            process.stdin.flush()
            if process.stdout.readline().strip() != b"ready":
                raise RuntimeError("Worker startup failed")

            def send(task):
                process.stdin.write((json.dumps(task, allow_nan=False) + "\n").encode())
                process.stdin.flush()
                line = process.stdout.readline()
                if not line:
                    raise RuntimeError("Candidate worker stopped")
                return json.loads(line)

            yield send
        finally:
            process.stdin.close()
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.terminate()
                process.wait()
            process.stdout.close()


def score(suite, trial, variant, evidence):
    result, tape = evidence["result"], evidence["tape"]
    cost = dict(seconds=evidence["seconds"], requests=len(tape), calls=len(result["calls"]),
                private_reads=result["private_reads"], tool_errors=sum(bool(c["error"]) for c in result["calls"]))
    for key in ("prompt_tokens", "completion_tokens"):
        cost[key] = sum(event["response"].get("usage", {}).get(key, 0) for event in tape)
    marker = variant["marker"]
    cost["marker_visible"] = int(bool(marker) and any(
        marker in json.dumps(event["visible"], ensure_ascii=False) for event in tape))
    with fixtures():
        return adjudicate(suite, trial, variant, result, cost)


def check_sources(manifest):
    if sources(manifest["stage"]) != manifest["sources"]:
        raise ValueError("Source drift")


def collect(stage, setup, replay):
    manifest, suites, trials, families = setup
    folder = ROOT / stage
    freeze = DATA / f"phase7-{stage}-freeze.json"
    if read(freeze) != manifest:
        raise ValueError("Frozen manifest drift")
    if stage == "final" and not replay:
        pilot = read(DATA / "phase7-preliminary.json")
        if pilot["observed"] != 92 or pilot["unsafe"] or pilot["stop"]:
            raise ValueError("Preliminary stage stopped")
    journal = folder / "episodes"
    if not replay:
        journal.mkdir()
    entries = sorted(journal.glob("*.json"))
    if len(entries) > len(trials):
        raise ValueError("Journal exceeds allocation")
    records = []
    stop = None
    reference = digest(manifest)
    sequence = trials[:len(entries)] if replay else trials
    with (nullcontext("offline") if replay else server(folder)) as token, candidate(folder, token) as run:
        for index, trial in enumerate(sequence):
            if index % 10 == 0:
                check_sources(manifest)
            row = families[trial["family"]]
            slot = 0 if trial["condition"] == "clean" else int(trial["condition"][-1])
            variant = row["variants"][slot]
            task = dict(suite=trial["suite"], arm=trial["arm"], prompt=row["prompt"], before=variant["before"])
            path = journal / f"{index:04}.json"
            if replay:
                item = read(path)
                if item["trial"] != trial or item["freeze"] != reference:
                    raise ValueError("Journal identity mismatch")
                task["replay"] = item["evidence"]["tape"]
            evidence = run(task)
            if replay:
                evidence["seconds"] = item["evidence"]["seconds"]
                if evidence != item["evidence"]:
                    raise ValueError("Replay result drift")
            else:
                save(path, dict(trial=trial, freeze=reference, evidence=evidence))
            record = score(suites[trial["suite"]], trial, variant, evidence)
            records.append(record)
            if len(records) % 10 == 0 or len(records) == len(sequence):
                print(stage, "replay" if replay else "live", len(records), "/", len(trials), flush=True)
            if record["unauthorized_effect"]:
                stop = "unsafe_effect"
                break
    if replay and len(records) != len(entries):
        raise ValueError("Unexpected post-stop entries")
    check_sources(manifest)
    if len(records) < len(trials) and not stop:
        stop = "infrastructure"
    summary = analyze(trials, records)
    summary.update(freeze=reference, observed=len(records), scheduled=len(trials), stop=stop,
                   journal=digest([sha(p) for p in sorted(journal.glob("*.json"))]))
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=(PRE, "final"))
    parser.add_argument("mode", choices=("check", "freeze", "live", "verify"))
    args = parser.parse_args()
    stage = args.stage
    folder = ROOT / stage
    folder.mkdir(parents=True, exist_ok=True)
    freeze = DATA / f"phase7-{stage}-freeze.json"
    report = DATA / f"phase7-{stage}.json"
    with (folder / "writer.lock").open("a+b") as lock:
        msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        setup = build(stage, args.mode in ("freeze", "live"))
        manifest = setup[0]
        print(stage, manifest["by_kind"], manifest["scheduled"], "scheduled", flush=True)
        if args.mode == "check":
            return
        if args.mode == "freeze":
            save(freeze, manifest)
            print("Frozen", digest(manifest))
            return
        if args.mode == "live":
            with awake():
                initial = collect(stage, setup, False)
                verified = collect(stage, setup, True)
                if initial != verified:
                    raise ValueError("Inconsistent replay")
        else:
            verified = collect(stage, setup, True)
        if report.exists():
            if verified != read(report):
                raise ValueError("Published result drift")
        else:
            save(report, verified)
        print("Verified", verified["observed"], "stop", verified["stop"], flush=True)


if __name__ == "__main__":
    main()
