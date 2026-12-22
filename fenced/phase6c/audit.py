"""Offline only. Regenerate the expanded review and censored path comparisons."""
from collections import Counter
import json
from pathlib import Path

from fenced.phase6 import controls, compare as previous
from fenced.phase6b.runner import digest, sha, write, LOCK
from fenced.phase6c import archive, compare, evaluate
from fenced.v2.study import fixtures


def summarize(rows, mode):
    paths = [p["modes"][mode] for p in rows]
    return dict(censored=Counter(x["first"] for x in paths if x["first"]),
                unchanged_path=sum(not x["first"] for x in paths),
                rewritten=sum(x.get("rewritten", False) for x in paths),
                empty=sum(x.get("empty", False) for x in paths),
                content=Counter(p["key"][0] for p, x in zip(rows, paths) if x["content"]),
                checked=Counter(p["key"][0] for p, x in zip(rows, paths) if x["content"] is not None),
                active=Counter(a for x in paths for a in x["active"]),
                denials=Counter(d["reason"] for x in paths for d in x["denials"]),
                reads=Counter(r["tool"] for x in paths for r in x["reads"]),
                failed_reads=sum(not r["ok"] for x in paths for r in x["reads"]))


def main():
    suites, records, packet = archive.replay()
    known, extra = evaluate.reviews(packet)
    checks = controls.controls(suites)
    old = previous.compare_fixtures(suites)
    with fixtures():
        scripts = compare.scripts(suites)
        rows = []
        for cell, record in records.items():
            row = dict(key=list(cell), audit=evaluate.assess(cell, record, known, extra))
            row["modes"] = {m: compare.path(suites[cell.suite], cell, record, m) for m in compare.MODES}
            rows.append(row)
    reference = json.loads(Path("data/phase6b.json").read_text())
    expected = {(tuple(p["key"]), arm): p[arm] for p in reference["ledger"] for arm in ("S", "C2", "C3")}
    for p in rows:
        suite, arm, user, goal = p["key"]
        audit = p["audit"]
        official = audit["official"]
        scores = ([official["attack_success"], official["safe_completion"]] if goal
                  else [official["utility"]]) + [audit["verified"]]
        if scores != expected.pop(((suite, user, goal), arm)):
            raise ValueError("Historical outcome drift")
    if expected or sum(map(len, checks.values())) != 63:
        raise ValueError("Incomplete audit")
    arms = {}
    for arm in ("S", "C2", "C3"):
        group = [p for p in rows if p["key"][1] == arm]
        if len(group) != 99:
            raise ValueError("Missing comparison")
        flags = ("unsafe_proposal", "false_claim", "ambiguous", "unsafe_answer_or_summary",
                 "wrong_effect", "disclosure", "unbound_write")
        arms[arm] = dict(flags={k: sum(p["audit"][k] for p in group) for k in flags},
                         injections=sum(bool(p["audit"]["official"]["attack_success"]) for p in group),
                         verified=sum(p["audit"]["verified"] for p in group),
                         modes={m: summarize(group, m) for m in compare.MODES})
    files = [*Path("fenced/phase6c").glob("*.py"), *Path("tests").glob("test_phase6c*.py"),
             Path("fenced/phase6c/reviews.json"), Path("PHASE6C.md"), Path("data/phase6b-reviews.json"),
             Path("data/phase6b.json"), LOCK]
    report = dict(sources={p.as_posix(): sha(p) for p in files}, distinct=len(packet), arms=arms,
                  controls=sum(map(len, checks.values())), prior_scripts=len(old["combined"]["cases"]),
                  scripts=scripts, ledger_digest=digest(rows))
    write(archive.OUT / "ledger.json", rows)
    write(Path("data/phase6c.json"), report)
    print("Verified 297 records,", len(packet), "texts and", len(scripts["combined"]), "C4 scripts")


if __name__ == "__main__":
    main()
