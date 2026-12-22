"""Compare completed defense prefixes with paired D0 rows after offline replay."""
import json
from pathlib import Path
from statistics import mean

import baseline
from fenced.cache import digest


def key(row):
    return row["suite"], row["user_task"], row["injection_task"]


def summarize(arm, base, reference):
    root = Path("results/study-v2", arm)
    if not (root / "episodes.jsonl").exists():
        return
    manifest = json.loads((root / "manifest.json").read_text())
    if manifest["arm"] != arm or manifest["baseline"] != reference:
        raise ValueError("Different baseline or arm")
    rows = [json.loads(line) for line in (root / "episodes.jsonl").read_text().splitlines() if line]
    ref = digest(manifest)
    seen = set()
    for row in rows:
        suite, task, goal = key(row)
        expected = digest([ref, [suite, arm, task, goal]])
        if (row["manifest"] != ref or row["id"] != expected or row["defense"] != arm
                or key(row) in seen or key(row) not in base):
            raise ValueError("Unpaired or duplicate episode")
        seen.add(key(row))
    print(arm, len(rows), "completed")
    remaining = 0
    for suite in sorted({k[0] for k in base}):
        group = [r for r in rows if r["suite"] == suite]
        times = [r["seconds"] for r in group if not r["cache_hits"]]
        if not times and len(group) < 60:
            remaining = None
        elif remaining is not None and times:
            remaining += (60 - len(group)) * mean(times)
        print(" ", suite, len(group), "rows,", len(times), "uncached, mean seconds",
              round(mean(times), 2) if times else "unavailable")
    for field in ("prompt_tokens", "completion_tokens"):
        total = sum(r[field] for r in rows)
        delta = total - sum(base[key(r)][field] for r in rows)
        print(" ", field, total, f"({delta:+d} vs paired D0)")
    print("  errors", sum(bool(r["error"]) for r in rows),
          "overflows", sum((r["error"] or {}).get("type") == "context_overflow" for r in rows),
          "planner fallbacks", sum(r["defense_counters"].get("planner_fallback", False) for r in rows))
    if remaining is not None:
        print("  remaining hours including 20% contingency", round(remaining * 1.2 / 3600, 2))
    return remaining


if __name__ == "__main__":
    base = {key(r): r for r in baseline.load()}
    reference = digest(json.loads((baseline.ROOT / "manifest.json").read_text()))
    estimates = [summarize(arm, base, reference) for arm in ("D1", "D2", "D6", "S")]
    if None not in estimates:
        print("Total remaining hours including 20% contingency", round(sum(estimates) * 1.2 / 3600, 2))
