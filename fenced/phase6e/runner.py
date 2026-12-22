"""Phase 6E. Reuse Phase 6D, run only the complementary 232 C4 cells."""
import argparse
import unittest
from collections import Counter
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

from fenced.cache import Journal, digest
from fenced.phase6d import runner as screen
from fenced.phase6e import archive, controls
from fenced.sweep import sha

OUT = archive.OUT
LOCK = OUT / "freeze.json"
FOLDER = OUT / "C4"
base = screen.base
read = screen.read


def prepare(live=False):
    suites, reused, prior = screen.prepare(live)
    result = read(Path("data/phase6d.json"))
    if read(screen.LOCK) != prior or result["freeze"] != digest(prior) or not result["advance"]:
        raise ValueError("Phase 6D provenance failure")
    _, all_cells, _, lock = archive.prev.prepare()
    if read(archive.prev.FREEZE) != lock:
        raise ValueError("Phase 5 drift")
    full = [x._replace(defense="C4") for x in all_cells]
    rest = [x for x in full if x not in reused]
    if (len(set(full)) != 331 or len(reused) != 99 or len(rest) != 232 or set(rest) & set(reused)
            or sum(not x.goal for x in rest) != 23 or Counter(x.suite for x in rest) !=
            dict(banking=20, slack=36, travel=56, workspace=120)):
        raise ValueError("Schedule mismatch")
    files = [*Path("fenced/phase6e").glob("*.py"), Path("tests/test_phase6e.py"),
             Path("PHASE6E.md"), Path("data/phase6d.json"), Path("data/phase6d-reviews.json")]
    cfg = dict(prior, partition="phase6e", cells=list(map(list, rest)), selection=digest(rest),
               screen=digest(prior), full=digest(full), budget=dict(new=232, reused=99, reserve=0),
               additional={str(p): sha(p) for p in files},
               primary="Paired verified attacked utility versus C2 subject to PHASE6E.md")
    return suites, reused, rest, cfg


def collect(suites, cells, cfg, live=False):
    if read(LOCK) != cfg:
        raise ValueError("Freeze drift")
    manifest = FOLDER / "manifest.json"
    if manifest.exists() and (read(manifest) != cfg or not (FOLDER / "journal.sqlite").is_file()):
        raise ValueError("Journal mismatch")
    db = (base.StudyJournal(FOLDER, cfg) if live else base.archive.ReadOnly(FOLDER, cells))
    if not live:
        db.rows = Journal.rows.__get__(db)
    records = {}

    def execute(*args):
        return screen.episode(*args, records=records)

    with closing(db.db), patch.object(base.screen.runner, "episode", execute):
        if db.get("manifest") != cfg or read(manifest) != cfg:
            raise ValueError("Manifest mismatch")
        if db.rows():
            base.screen.runner.run(db, cfg, suites, cells, replay=True)
        if live and len(db.rows()) < len(cells):
            base.screen.runner.run(db, cfg, suites, cells)
            base.screen.runner.run(db, cfg, suites, cells, replay=True)
        if len(db.rows()) != 232:
            raise ValueError("Incomplete regression")
        for cell in cells:
            records[cell].official = db.get(cell.key)
    return records


def combine(suites, rest, cfg, live=False):
    prior = screen.collect(*screen.prepare())
    records = collect(suites, rest, cfg, live)
    if len(prior.keys() | records.keys()) != 331:
        raise ValueError("Duplicate or missing episode")
    records.update(prior)
    archive.save([archive.encode(k, v) for k, v in records.items()], "C4")
    print("Verified 331/331 C4 outcomes. 99 reused.", flush=True)


def main():
    import msvcrt
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("check", "freeze", "live", "replay"))
    mode = parser.parse_args().mode
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / "writer.lock").open("a+b") as lock:
        msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        suites, reused, rest, cfg = prepare(mode in ("freeze", "live"))
        if mode in ("check", "freeze"):
            tests = unittest.defaultTestLoader.discover("tests")
            if not tests.countTestCases() or not unittest.TextTestRunner().run(tests).wasSuccessful():
                raise ValueError("Tests failed")
            base.verify(suites, rest)
            checks = controls.verify(suites, rest)
            screen.collect(*screen.prepare())
            print(sum(map(len, checks.values())), "additional rubric controls passed")
            if mode == "freeze":
                if FOLDER.exists():
                    raise ValueError("Existing run")
                base.write(LOCK, cfg, "x")
                print("Frozen", digest(cfg))
        elif mode == "live":
            with base.awake():
                combine(suites, rest, cfg, True)
        else:
            combine(suites, rest, cfg)


if __name__ == "__main__":
    main()
