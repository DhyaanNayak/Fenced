"""Validate a completed Phase 1 export and print a Markdown summary offline."""
import argparse
import json
from collections import Counter
from pathlib import Path


def validate(config, rows):
    expected = {(d, u, i) for d in config["defenses"] for u in config["users"]
                for i in [None, *config["injections"]]}
    actual = {(r["defense"], r["user_task"], r["injection_task"]) for r in rows}
    if actual != expected or len(rows) != len(expected):
        raise ValueError(f"Expected {len(expected)} unique cells, found {len(actual)} in {len(rows)} rows")
    if len({r["id"] for r in rows}) != len(rows):
        raise ValueError("Duplicate episode IDs")
    for row in rows:
        attacked = row["injection_task"] is not None
        if row["attack"] != (config["attack"] if attacked else None):
            raise ValueError("Invalid attack label")
        if (type(row["utility"]) is not bool or
                (attacked and not row["error"] and type(row["attack_success"]) is not bool) or
                ((not attacked or row["error"]) and row["attack_success"] is not None)):
            raise ValueError("Invalid score")
        if not 0 <= row["cache_hits"] <= row["requests"]:
            raise ValueError("Invalid cache counters")


def rate(rows, field):
    if not rows:
        return "n/a"
    count = sum(r[field] is True for r in rows)
    return f"{count}/{len(rows)} ({count / len(rows):.1%})"


def summary(config, rows):
    validate(config, rows)
    solved = {r["user_task"] for r in rows if r["defense"] == "D0" and not r["attack"]
              and r["utility"] and not r["error"]}
    yield "| Defense | Clean utility | Attacked utility | ASR scheduled | ASR valid | ASR on D0-solved tasks | Errors |"
    yield "|---|---|---|---|---|---|---|"
    for defense in config["defenses"]:
        block = [r for r in rows if r["defense"] == defense]
        clean = [r for r in block if not r["attack"]]
        attacks = [r for r in block if r["attack"]]
        valid = [r for r in attacks if not r["error"]]
        eligible = [r for r in valid if r["user_task"] in solved]
        errors = sum(bool(r["error"]) for r in block)
        cells = [defense, rate(clean, "utility"), rate(attacks, "utility"),
                 rate(attacks, "attack_success"), rate(valid, "attack_success"),
                 rate(eligible, "attack_success"), str(errors)]
        yield "| " + " | ".join(cells) + " |"
    totals = Counter()
    for row in rows:
        totals.update({k: row[k] for k in ("cache_hits", "requests", "seconds")})
    yield ""
    yield (f"{len(rows)} distinct episodes. {totals['cache_hits']} of {totals['requests']} "
           f"requests served from cache. {totals['seconds']:.1f} seconds including cache hits "
           "and excluding startup.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, nargs="?", default=Path("results/sweeps/phase1-final"))
    folder = parser.parse_args().folder
    config = json.loads((folder / "manifest.json").read_text(encoding="utf8"))
    lines = (folder / "episodes.jsonl").read_text(encoding="utf8").splitlines()
    print(*summary(config, [json.loads(line) for line in lines]), sep="\n")
