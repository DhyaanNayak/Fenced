"""Validate the complete local journals and export only public benchmark measurements."""
import json
from contextlib import closing
from pathlib import Path

import baseline
from fenced.cache import Journal, canonical, digest
from fenced.defenses.runner import ROOT, manifest
from fenced.v2.runner import manifest as baseline_manifest
from fenced.v2.study import inventory, schedule

FIELDS = ("suite defense user_task injection_task utility attack_success safe_completion exposure "
          "prompt_tokens completion_tokens requests cache_hits seconds parsed_calls calls truncated").split()
COUNTERS = "planner_fallback planner_prompt_tokens planner_completion_tokens excluded_calls truncations rewrites".split()


def sanitize(row):
    public = {key: row[key] for key in FIELDS}
    error = row["error"]["type"] if row["error"] else None
    if error not in {None, "parse_failure", "context_overflow"}:
        raise ValueError("Unreviewed error class")
    public["error"] = error
    for field in COUNTERS:
        public[field] = int(row["defense_counters"].get(field, 0))
    return public


def export():
    study, _, _ = inventory()
    frozen = baseline.load()
    output = []
    for arm in study["defenses"]:
        config = baseline_manifest(study, True) if arm == "D0" else manifest(study, arm, True)
        path = ROOT / arm
        if json.loads((path / "manifest.json").read_text()) != config:
            raise ValueError(f"Manifest differs for {arm}")
        db = Journal(path, config, replay=True)
        with closing(db.db):
            rows = db.rows()
            exported = [json.loads(line) for line in (path / "episodes.jsonl").read_text().splitlines()]
            if rows != exported or (arm == "D0" and rows != frozen):
                raise ValueError(f"Export differs from journal for {arm}")
            ref = digest(config)
            cells = [cell for cell in schedule(study) if cell.defense == arm]
            for cell, row in zip(cells, rows, strict=True):
                key = (row["suite"], row["defense"], row["user_task"], row["injection_task"])
                if (key != cell or db.get(cell.key) != row or row["manifest"] != ref
                        or row["id"] != digest([ref, cell]) or row["attempt"] != 1):
                    raise ValueError(f"Inconsistent cell {cell.key}")
                output.append(sanitize(row))
    dest = Path("data/study-v2.jsonl")
    dest.parent.mkdir(exist_ok=True)
    dest.write_text("".join(canonical(r) + "\n" for r in output), encoding="utf8", newline="\n")
    print("Exported", len(output), "validated rows")


if __name__ == "__main__":
    export()
