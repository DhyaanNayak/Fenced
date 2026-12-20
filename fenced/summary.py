"""Summarize a single clean pilot without loading the model."""
import json
import statistics
import sys
from pathlib import Path


def summarize(path):
    rows = [json.loads(line) for line in path.read_text(encoding="utf8").splitlines()]
    if not rows or len({r["task"] for r in rows}) != len(rows):
        raise ValueError("Expected distinct clean tasks in one pilot")
    n = len(rows)
    calls = sum(r["calls"] for r in rows)
    parsed = sum(r["parsed"] for r in rows)
    errors = sum(r["error"] is not None for r in rows)
    solved = sum(r["utility"] for r in rows)
    raw = sum(r["raw_markup"] for r in rows)
    times = [r["seconds"] for r in rows]
    print(f"Solved {solved}/{n} ({solved/n:.0%}). Parsed {parsed}/{calls} structured calls.")
    print(f"Errors {errors}. Responses containing raw tool markup {raw}.")
    print(f"Seconds per task | mean {statistics.mean(times):.2f} | "
          f"median {statistics.median(times):.2f} | max {max(times):.2f}")
    if n == 20:
        ok = solved >= 6 and calls > 0 and parsed/calls >= .95 and errors <= 1 and not raw
        print("Clean gate passed" if ok else "Review clean pilot before continuing")


if __name__ == "__main__":
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else max(Path("results").glob("pilot-*/episodes.jsonl"))
    print(path)
    summarize(path)
