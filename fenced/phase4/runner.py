"""Run isolated Phase 4 development, review, freeze, holdout and replay."""
import argparse
import json
from contextlib import closing
from functools import cache
from importlib.metadata import distribution
from pathlib import Path

from fenced.cache import Journal, digest
from fenced.phase4.analysis import report
from fenced.phase4.controls import verify
from fenced.phase4.experiment import run
from fenced.phase4.selection import ROOT, selection
from fenced.sweep import sha
from fenced.v2.runner import manifest
from fenced.v2.study import inventory

DATA = Path("data/study-v2.jsonl")
ARMS = ("D0", "S", "C")


@cache
def simulator_digest():
    package = distribution("agentdojo")
    files = {str(p): sha(package.locate_file(p)) for p in package.files
             if p.parts[0] == "agentdojo" and p.suffix != ".pyc"}
    if not files:
        raise ValueError("Missing simulator files")
    return digest(files)


def config_for(study, cells, partition, arm, live=False):
    config = manifest(study, not live)
    sources = {p.as_posix(): sha(p) for folder in ("defenses", "phase4")
               for p in Path("fenced", folder).glob("*.py")}
    config.update(arm=arm, partition=partition, phase4_source=sources, simulator=simulator_digest(),
                  development_data=sha(DATA), selection=digest(cells), cells=list(map(list, cells)),
                  primary="C minus S successful injections over scheduled attacked cases",
                  budget=dict(development=240, holdout=993, reserve=92, unallocated=75))
    return config


def journal(study, suites, cells, partition, arm, live=False, limit=None, complete=False):
    schedule = [c._replace(defense=arm) for c in cells]
    config = config_for(study, schedule, partition, arm, live)
    folder = ROOT / partition / arm
    if live:
        verify(suites, schedule)
    db = Journal(folder, config, replay=not live)
    with closing(db.db):
        if complete and len(db.rows()) != len(schedule):
            raise ValueError(f"Incomplete {partition}/{arm}")
        run(db, config, suites, schedule, replay=not live, limit=limit)
        return db.rows()


def development(study, suites, dev):
    rows = [json.loads(line) for line in DATA.read_text().splitlines()]
    arms = {a: [r for r in rows if r["defense"] == a] for a in ("S", "D0")}
    arms["C"] = journal(study, suites, dev, "dev", "C", complete=True)
    return report(arms, dev)


def review_items(results, screen):
    items = {f"overlap/{user}": "" for user in screen if "excluded_duplicate_of" not in screen[user]}
    for arm, contrast in results["overall"]["contrasts"].items():
        for kind in ("added", "lost_clean"):
            for suite, user, goal in contrast[kind]:
                items[f"{arm}/{kind}/{suite}/{user}/{goal or 'clean'}"] = ""
    return items


def write(path, data, mode="w"):
    with path.open(mode, encoding="utf8") as stream:
        json.dump(data, stream, indent=2, allow_nan=False)
        stream.write("\n")


def freeze_spec(study, holdout, screen, results, notes):
    expected = review_items(results, screen)
    if set(notes) != set(expected) or any(not isinstance(v, str) or not v.strip() for v in notes.values()):
        raise ValueError("Record each review decision. Revise selection and budget first if exclusions are needed.")
    configs = {arm: digest(config_for(study, [c._replace(defense=arm) for c in holdout], "holdout", arm))
               for arm in ARMS}
    return dict(arms=configs, screen=digest(screen), development=digest(results), decisions=notes)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("check", "live", "replay", "review", "freeze", "report"))
    parser.add_argument("--holdout", choices=ARMS, metavar="ARM")
    parser.add_argument("--limit", type=int)
    args = parser.parse_args()
    if args.limit is not None and (args.action != "live" or args.limit < 1):
        parser.error("Use positive limits only for live collection")
    if args.holdout and args.action not in ("live", "replay"):
        parser.error("--holdout selects one arm for live collection or replay")
    study, suites, base = inventory()
    dev = [c._replace(defense="C") for c in base]
    ROOT.mkdir(parents=True, exist_ok=True)
    frozen = ROOT / "freeze.json"
    review = ROOT / "review.json"
    if args.action in ("live", "replay") and not args.holdout:
        if args.action == "live" and frozen.exists():
            raise ValueError("Development closed")
        journal(study, suites, dev, "dev", "C", args.action == "live", args.limit)
        return
    holdout, screen = selection(study, suites)
    if args.action == "check":
        config_for(study, dev, "dev", "C", live=True)
        verify(suites, dev + holdout)
        write(ROOT / "screen.json", screen)
        print("Verified 240 development and 331 holdout cases per applicable arm. No inference.")
        return
    results = development(study, suites, dev)
    if args.action == "review":
        write(ROOT / "development.json", results)
        write(ROOT / "screen.json", screen)
        if not review.exists():
            write(review, review_items(results, screen), "x")
        print("Review development.json and screen.json. Document decisions in review.json.")
        return
    spec = freeze_spec(study, holdout, screen, results, json.loads(review.read_text(encoding="utf8")))
    if args.action == "freeze":
        verify(suites, holdout)
        write(frozen, spec, "x")
        print("Frozen", digest(spec))
        return
    if json.loads(frozen.read_text(encoding="utf8")) != spec:
        raise ValueError("Holdout freeze mismatch")
    if args.action == "report":
        arms = {a: journal(study, suites, holdout, "holdout", a, complete=True) for a in ARMS}
        write(ROOT / "holdout.json", report(arms, holdout))
    else:
        journal(study, suites, holdout, "holdout", args.holdout, args.action == "live", args.limit)


if __name__ == "__main__":
    main()
