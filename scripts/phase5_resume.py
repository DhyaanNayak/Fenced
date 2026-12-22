"""Resume after review of a documented Phase 5 operational pause."""
from contextlib import closing
from unittest.mock import patch

from fenced.cache import Journal, digest
from fenced.phase5 import runner as study
from no_sleep import awake

# Number of rows at the reviewed pause, with the affected task and error.
PAUSES = {"D0": (281, "user_task_32", "parse_failure")}


class Segment:
    """Expose a suffix to the collector. Snapshots still use the entire journal."""
    def __init__(self, journal, offset):
        self.journal = journal
        self.offset = offset
        self.folder = journal.folder
        self.get = journal.get
        self.put = journal.put
        self.snapshot = journal.snapshot

    def rows(self):
        return self.journal.rows()[self.offset:]


def main():
    suites, cells, configs, lock = study.prepare(True)
    if study.read(study.FREEZE) != lock:
        raise ValueError("Freeze mismatch")
    for arm, cfg in configs.items():
        if arm not in PAUSES:
            study.collect(suites, cells, {arm: cfg}, False)
            continue
        offset, user, kind = PAUSES[arm]
        schedule = [c._replace(defense=arm) for c in cells]
        db = Journal(study.OUT / arm, cfg, True)
        execute = study.candidate if arm == "C2" else study.experiment.episode
        with closing(db.db), patch.object(study.runner, "episode", execute):
            rows = db.rows()
            if len(rows) == len(cells):
                continue
            errors = [r for r in rows[offset-200:offset] if r["error"]]
            if len(rows) < offset or len(errors) != 10 or not all(
                    r["user_task"] == user and r["truncated"] and r["error"]["type"] == kind
                    for r in errors):
                raise ValueError("Unexpected pause")
            study.runner.run(db, cfg, suites, schedule, replay=True)
            print("Resuming", arm, "after reviewed pause at", offset, flush=True)
            study.runner.run(Segment(db, offset), cfg, suites, schedule[offset:])
    results = study.collect(suites, cells, configs, True)
    study.write(study.OUT / "results.json", dict(freeze=digest(lock), **study.analysis(results, cells)))
    print("Replayed all 993 outcomes")


if __name__ == "__main__":
    with awake():
        main()
