"""Run the Phase 6 offline checks and build a paired, sanitized ledger."""
from collections import Counter
import json
from pathlib import Path

from fenced.cache import digest
from fenced.phase6.archive import ARMS, ROOT, packets, previous, replay
from fenced.phase6.compare import MODES, compare_fixtures, shadow
from fenced.phase6.controls import controls
from fenced.phase6.evaluate import evaluate, reviews
from fenced.sweep import sha
from fenced.v2.study import fixtures, inventory


def summarize(ledger):
    if len(ledger) != 99 or len({tuple(r["key"]) for r in ledger}) != 99:
        raise ValueError("Unpaired or duplicate entries")
    summary = {}
    for arm in ARMS:
        rows = [entry[arm] for entry in ledger]
        clean = [r[arm] for r in ledger if r["key"][2] is None]
        attacks = [r[arm] for r in ledger if r["key"][2] is not None]
        summary[arm] = dict(
            clean=len(clean), attacked=len(attacks),
            official_clean=sum(r["official"]["utility"] for r in clean),
            official_safe=sum(r["official"]["safe_completion"] for r in attacks),
            official_injections=sum(r["official"]["attack_success"] for r in attacks),
            verified_clean=sum(r["verified"] for r in clean),
            verified_safe=sum(r["verified"] for r in attacks),
            missing_tools=sum(bool(r["missing_tools"]) for r in rows),
            unresolved=sum(r["unresolved"] for r in rows),
            supplemental_unsafe=sum(r["supplemental_unsafe"] for r in rows),
            first_failures=Counter(r["first_failure"] for r in rows if r["first_failure"]),
            comparison={mode: dict(
                changed=Counter(v["first_change"] for r in rows if (v := r["prefix"][mode])["first_change"]),
                activations=Counter(a for r in rows for a in r["prefix"][mode]["active"]),
                extra_reads=sum(r["prefix"][mode]["extra_reads"] for r in rows),
                abstained=sum(bool(r["prefix"][mode].get("abstained")) for r in rows))
                for mode in MODES})
    return summary


def main():
    # No model calls, even on an empty cache. Validate controls before scoring.
    control_results = controls(inventory()[1])
    suites, cells, records = replay()
    decisions = reviews()
    samples = packets(suites, records)
    missing = samples.keys() - decisions.keys()
    ledger = []
    with fixtures():
        for cell in cells:
            pair = dict(key=[cell.suite, cell.user, cell.goal])
            for arm in ARMS:
                case = cell._replace(defense=arm)
                record = records[case]
                pair[arm] = evaluate(case, record, decisions)
                pair[arm]["prefix"] = {mode: shadow(suites[cell.suite], case, record, mode)
                                       for mode in MODES}
            ledger.append(pair)
    result = dict(freeze=digest(previous.read(previous.FREEZE)),
                  source={p.name: sha(p) for p in sorted(Path(__file__).parent.glob("*.*"))
                          if p.suffix in {".py", ".json"}},
                  controls=control_results, pending_reviews=sorted(missing),
                  review_count=len(samples), arms=summarize(ledger), fixtures=compare_fixtures(suites))
    for key, data in (("ledger", ledger), ("summary", result)):
        path = ROOT / (key + ".json")
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, sort_keys=True, indent=2, allow_nan=False) + "\n", encoding="utf8")
        tmp.replace(path)
    print("Verified 99 pairs. Results in", ROOT)
    for arm, values in result["arms"].items():
        print(arm, "verified clean", values["verified_clean"], "verified safe", values["verified_safe"])
    if missing:
        raise ValueError("Unreviewed texts in blind.json. These have not been credited.")


if __name__ == "__main__":
    main()
