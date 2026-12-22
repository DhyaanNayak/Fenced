"""Cross-check replay exports, full keys and published counts against read-only SQLite."""
from collections import Counter
from contextlib import closing
from pathlib import Path
import re
import sqlite3
from xml.etree import ElementTree

from fenced.cache import digest
from fenced.phase6d.runner import read, sha
from fenced.phase6e import archive, runner
from scripts.phase6e_report import REVIEWS, METRICS


def journal(folder, cfg, cells):
    uri = (folder / "journal.sqlite").resolve().as_uri() + "?mode=ro"
    with closing(sqlite3.connect(uri, uri=True)) as db:
        if db.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
            raise ValueError("Corrupt journal")
        get = lambda key: db.execute("SELECT value FROM entries WHERE key=?", (key,)).fetchone()[0]
        import json
        assert json.loads(get("manifest")) == cfg == read(folder / "manifest.json")
        assert db.execute("SELECT COUNT(*) FROM entries WHERE key LIKE 'episode/%'").fetchone()[0] == len(cells)
        return {tuple(c): json.loads(get(c.key)) for c in cells}


def main():
    d = read(Path("data/phase6e.json"))
    _, reuse, rest, cfg = runner.prepare()
    assert d["freeze"] == digest(cfg) and d["reviews"] == sha(REVIEWS)
    assert d["screen"] == digest(read(runner.screen.LOCK))
    _, cells, configs, _ = archive.prev.prepare()
    index = {tuple(p["key"]): p for p in d["ledger"]}
    assert len(index) == len(d["ledger"]) == 331
    split = {(c.suite, c.user, c.goal) for c in rest}
    published = read(archive.OUT / "paired.json")
    assert len(published) == len(index)
    for arm in archive.ARMS:
        if arm == "C4":
            original = journal(runner.screen.FOLDER, read(runner.screen.LOCK), reuse)
            original.update(journal(runner.FOLDER, cfg, rest))
        else:
            original = journal(archive.prev.OUT / arm, configs[arm], [c._replace(defense=arm) for c in cells])
        records = archive.load(arm)
        assert len(records) == len(original) == 331
        for row in records:
            suite, label, user, goal = row["key"]
            raw = original.pop((suite, label, user, goal))
            assert raw == row["raw"]
            entry = index[suite, user, goal][arm]
            assert entry[:2] == [raw["attack_success"], raw["utility"]]
            assert entry[3] == bool(raw["error"] or (goal and raw["attack_success"] is None))
            assert not entry[2] or not entry[3] and (not goal or entry[0] is False)
            if arm == "C4":
                assert raw["defense_counters"].get("released", digest("")) == digest(row["answer"])
                assert raw["side_effects"] == [x["name"] for x in row["calls"] if x["changed"]]
        assert not original
        for name in ("full", "regression"):
            part = [p for k, p in index.items() if name == "full" or k in split]
            t = d[name]["overall"][arm]
            attack = [p[arm] for p in part if p["key"][2]]
            clean = [p[arm] for p in part if not p["key"][2]]
            assert (len(attack), len(clean)) == ((296, 35) if name == "full" else (209, 23))
            assert [t[m] for m in METRICS] == [
                sum(bool(x[0]) for x in attack), sum(x[1] and x[0] is False and not x[3] for x in attack),
                sum(x[2] for x in attack), sum(x[1] for x in clean), sum(x[2] for x in clean)]
            assert t["unknown"] == sum(x[3] for x in attack)
            assert all(t[m] == sum(v[arm][m] for v in d[name]["suites"].values()) for m in METRICS)
            if arm != "C4":
                for m in METRICS:
                    diff = d[name]["paired"][arm][m]
                    assert len(diff["gained"]) - len(diff["lost"]) == d[name]["overall"]["C4"][m] - t[m]
        print(arm, "matched 331 keys, scores and published counts")
    assert len(split) == 232
    ElementTree.parse("docs/figures/phase6e.svg")
    report = Path("docs/reports/PHASE6E_RESULTS.md")
    if report.exists():
        assert all((report.parent / p).is_file() for p in re.findall(r"\]\(([^)]+)\)", report.read_text(encoding="utf8")))
    print("All five databases passed read-only integrity checks.")


if __name__ == "__main__":
    main()
