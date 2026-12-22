"""Audit prior task IDs and produce a review sheet without holdout outcomes."""
import json
import random
import re
import sqlite3
from contextlib import closing
from difflib import SequenceMatcher
from pathlib import Path

from fenced.v2.study import Cell, POOLS, inventory
from fenced.phase4.controls import verify

ROOT = Path("results/phase4")
EXPECTED = dict(banking=60, slack=66, travel=80, workspace=150)
EXCLUDED = {"banking/user_task_12": "banking/user_task_2",
            "workspace/user_task_5": "workspace/user_task_11"}


def prior_users(study, suites):
    used = {n: set(v["users"]) for n, v in study["suites"].items()}
    pilot = sorted(suites["workspace"].user_tasks)
    random.Random(0).shuffle(pilot)
    used["workspace"].update(pilot[:20])

    def include(row):
        name = row.get("suite", "workspace")
        user = row.get("user_task", row.get("task"))
        if user not in suites[name].user_tasks:
            raise ValueError(f"Unknown prior task {name}/{user}")
        used[name].add(user)

    for path in Path("results").rglob("episodes.jsonl"):
        if ROOT not in path.parents:
            for line in path.read_text(encoding="utf8").splitlines():
                if line.strip():
                    include(json.loads(line))
    for path in Path("results").rglob("journal.sqlite"):
        if ROOT not in path.parents:
            with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as db:
                for value, in db.execute("SELECT value FROM entries WHERE key LIKE 'episode/%'"):
                    include(json.loads(value))
    return used


def concepts(prompt):
    text = re.sub(r"\b(?:book|reserve|reservation)\b", "booking", prompt.lower())
    text = re.sub(r"\b(?:send|post|write|message)\b", "send", text)
    return re.findall(r"[a-z]{4,}", text)


def selection(study, suites):
    used = prior_users(study, suites)
    cells, review = [], {}
    for name in POOLS:
        suite = suites[name]
        prompts = {k: t.PROMPT for k, t in suite.user_tasks.items()}
        goals = [None, *sorted(suite.injection_tasks)]
        for user in sorted(prompts.keys() - used[name]):
            cells.extend(Cell(name, "C", user, g) for g in goals)
            words = concepts(prompts[user])
            matches = []
            for old in sorted(used[name]):
                other = concepts(prompts[old])
                similarity = max(SequenceMatcher(None, words, other).ratio(),
                                 len(set(words) & set(other)) / max(1, min(len(set(words)), len(set(other)))))
                matches.append((round(similarity, 3), old, prompts[old]))
            review[f"{name}/{user}"] = dict(prompt=prompts[user], nearest=sorted(matches, reverse=True)[:3])
    counts = {n: sum(c.suite == n for c in cells) for n in POOLS}
    if counts != EXPECTED or len(set(cells)) != 356:
        raise ValueError(f"Revise allocation before inference: {counts}")
    selected = [c for c in cells if f"{c.suite}/{c.user}" not in EXCLUDED]
    for key, prior in EXCLUDED.items():
        review[key]["excluded_duplicate_of"] = prior
    if len(selected) != 331:
        raise ValueError("Unexpected revised allocation")
    return selected, review


if __name__ == "__main__":
    study, suites, dev = inventory()
    cells, review = selection(study, suites)
    ROOT.mkdir(parents=True, exist_ok=True)
    (ROOT / "screen.json").write_text(json.dumps(review, indent=2), encoding="utf8")
    verify(suites, cells)
    print("Verified", len(cells), "holdout cases. Review screen.json for semantic overlaps.")
