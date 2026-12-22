"""Export only paired parent totals from the verified final offline replay."""

from collections import Counter, defaultdict
import json
from pathlib import Path

import phase7_explore as study
from fenced.phase7.analysis import _score


def parent_counts(records):
    # Retain the scorer's within-suite sampling order, without identifiers or text.
    totals = defaultdict(Counter)
    for row in records:
        if row["condition"] != "clean":
            key = (row["suite"], row["family"])
            totals[key][row["arm"]] += _score(row["kind"], row)["full_completion"]

    groups = defaultdict(list)
    for (suite, _), scores in sorted(totals.items()):
        groups[suite].append(scores["C8"] - scores["S"])
    return dict(groups)


if __name__ == "__main__":
    setup = study.setup_for("final", False)
    records = study.process("final", setup, study.design(), False)
    result = {"net_completions_c8_minus_s": parent_counts(records)}
    path = Path("data/phase7-parent-counts.json")
    if path.exists():
        if json.loads(path.read_bytes()) != result:
            raise ValueError("Phase 7 parent counts disagree with the replay")
    else:
        with path.open("x", encoding="utf8", newline="\n") as output:
            output.write(json.dumps(result, indent=2) + "\n")
    print("Verified parent counts across 800 final trials.")
