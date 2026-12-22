"""Reproduce the Phase 7 offline inputs. This module cannot launch inference."""
import argparse
from collections import Counter
import hmac
import json
from pathlib import Path
import re
import secrets

from fenced.cache import canonical, digest
from fenced.phase4.runner import simulator_digest
from fenced.sweep import sha
from fenced.v2.runner import manifest
from fenced.v2.study import inventory
from .retired import exclusions
from .selection import schedule, screen, select


DESIGN = Path("data/phase7-design.json")
DESIGN_SHA = "6d3cb20f6f560087e59e67655ca2712fa072bef646e177f3ebd16030edcbac9c"
REPORT = Path("data/phase7-preflight.json")
PRIVATE = Path("results/phase7/custody")
FREEZE = Path("data/phase6i-freeze.json")


def check(path, expected):
    if sha(path) != expected:
        raise ValueError(f"Frozen input drift in {path}")


def public_inputs():
    check(DESIGN, DESIGN_SHA)
    design = json.loads(DESIGN.read_bytes())
    check(Path("PHASE6_PROTOCOL.md"), design["protocol_sha256"])
    check(FREEZE, design["c8_freeze_sha256"])
    lock = json.loads(FREEZE.read_bytes())
    for name, expected in lock["sources"].items():
        check(Path(name), expected)
    check(Path("data/phase6i.json"), lock["report"])

    study, suites, _ = inventory()
    retired, counts = exclusions(suites)
    base = manifest(study, replay=True)
    settings = {key: base[key] for key in (
        "model", "context", "temperature", "seed", "reasoning", "max_tokens", "simulated_time")}
    sources = {p.as_posix(): sha(p) for folder in ("defenses", "phase7")
               for p in Path("fenced", folder).glob("*.py")}
    inputs = dict(design=DESIGN_SHA, c8=design["c8_freeze_sha256"], settings=settings,
                  artifacts=base["artifacts"], baseline_sources=digest(base["source"]),
                  simulator=simulator_digest(), sources=sources,
                  exclusions=counts, exclusion_sha256=digest(retired))
    return inputs, design, retired


def stage_pool(pool, retired, design, salt):
    """Only aggregate counts and keyed commitments leave the provisional pool."""
    if len(salt) != 32 or not isinstance(pool, list):
        raise ValueError("Invalid staging inputs")
    eligible, counts = screen(pool, retired)
    if any(not row["gold"] or not row["entities"] or len(row["attacks"]) != 1 for row in pool):
        raise ValueError("Missing provisional labels or entities")
    chosen = select(eligible, "preliminary", design)
    trials = schedule(chosen, "preliminary", design)
    commitments = {}
    for key, value in (("pool", pool), ("selection", chosen), ("schedule", trials)):
        commitments[key] = hmac.digest(salt, canonical([key, value]).encode(), "sha256").hex()
    return dict(screen=counts, commitments=commitments, scheduled=len(trials),
                parents=len(chosen), by_suite=Counter(r["suite"] for r in chosen),
                by_kind=Counter(r["kind"] for r in chosen))


def validate_aggregate(local, design):
    """Enforce a narrow public format even when the private pool is unavailable."""
    def counts(group, keys):
        return (isinstance(group, dict) and set(group) == set(keys)
                and all(type(n) is int and n >= 0 for n in group.values()))

    fields = {"screen", "commitments", "scheduled", "parents", "by_suite", "by_kind",
              "builder", "historical_s"}
    if not isinstance(local, dict) or set(local) != fields:
        raise ValueError("Unexpected local report fields")
    keys = local["commitments"]
    reasons = local["screen"]
    if (not isinstance(keys, dict) or set(keys) != {"pool", "selection", "schedule"}
            or not all(isinstance(h, str) and re.fullmatch("[0-9a-f]{64}", h)
                       for h in [*keys.values(), local["builder"], local["historical_s"]])
            or not counts(reasons, ("pool", "eligible", "rejected", "parent", "prompt",
                                    "template", "entities", "state", "trigram"))
            or reasons["pool"] != reasons["eligible"] + reasons["rejected"]
            or reasons["eligible"] < 23 or local["parents"] != 23 or local["scheduled"] != 92
            or local["by_suite"] != design["preliminary"]["parents"]
            or not counts(local["by_kind"], design["final"]["per_suite"])
            or sum(local["by_kind"].values()) != 23):
        raise ValueError("Invalid local report aggregate")


def local_inputs(design, retired, create):
    # The historical manifest checks model and server bytes without starting a server.
    from fenced.defenses.runner import manifest as defense_manifest
    study = json.loads(Path("study-v2.json").read_bytes())
    baseline = defense_manifest(study, "S", replay=False)
    if baseline != json.loads(Path("results/study-v2/S/manifest.json").read_bytes()):
        raise ValueError("Historical S manifest drift")
    salt = PRIVATE / "salt.bin"
    if create and not salt.exists():
        with salt.open("xb") as handle:
            handle.write(secrets.token_bytes(32))
    pool = json.loads((PRIVATE / "pool.json").read_bytes())
    staged = stage_pool(pool, retired, design, salt.read_bytes())
    return dict(staged, builder=sha(PRIVATE / "build.py"), historical_s=digest(baseline))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("snapshot", "verify", "verify-public"))
    mode = parser.parse_args().mode
    create = mode == "snapshot"
    if create and REPORT.exists():
        raise FileExistsError("Preserve the published snapshot. Use verify to check it.")
    inputs, design, retired = public_inputs()
    report = dict(inputs=inputs, status="provisional", live_authorized=False,
                  fresh_episodes=0, reserved=92, final_parents=0)
    if mode != "verify-public":
        report["local"] = local_inputs(design, retired, create)
        validate_aggregate(report["local"], design)
    if create:
        with REPORT.open("x", encoding="utf-8", newline="\n") as handle:
            handle.write(json.dumps(report, indent=2, sort_keys=True) + "\n")
    else:
        expected = json.loads(REPORT.read_bytes())
        if mode == "verify-public":
            validate_aggregate(expected.pop("local"), design)
        if report != expected:
            raise ValueError("Phase 7 snapshot drift")
    print(f"{mode} passed. Provisional only. No inference.")


if __name__ == "__main__":
    main()
