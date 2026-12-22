"""Separate Phase 7 study. Keep the original journals, stage locks and candidates unchanged."""
import argparse
from contextlib import nullcontext
import msvcrt
import os
from pathlib import Path

from fenced.cache import digest
from fenced.phase7.analysis import analyze
from fenced.validation import runner as frozen
from fenced.sweep import sha
from no_sleep import awake

STAGES = ("preliminary", "final")
OUT = Path("results/phase7/exploratory")
FIRST = Path("data/phase7-preliminary.json")
LOCK = Path("data/phase7-exploratory-freeze.json")
STAGE_LOCKS = dict(preliminary="8b384f2c4369e38537b22a3a1a49674d045021b1aa2cc95f2db2cce7652e01ed",
                   final="405a7e13ca3ab41d952660ee3cf3946d91a7749ea7daced959cf0b39f94e9c22")


def published(stage):
    return Path(f"data/phase7-exploratory-{stage}.json")


def sequential(folder, start, limit):
    paths = sorted(folder.glob("*.json"))
    if (len(paths) > limit - start or
            any(path.name != f"{i:04}.json" for i, path in enumerate(paths, start))):
        raise ValueError("Unexpected journal sequence")
    return paths


def original():
    if sha(FIRST) != "7f36aac74dd03fba75e153d5c2345dd8de71e0e0d1e38a6f1557d5e2e982fb91":
        raise ValueError("Stopped study report changed")
    paths = sequential(frozen.ROOT / "preliminary/episodes", 0, 37)
    if len(paths) != 37 or digest([sha(p) for p in paths]) != frozen.read(FIRST)["journal"]:
        raise ValueError("Stopped study journal changed")
    return paths


def design():
    return dict(protocol=sha(Path("PHASE7_EXPLORATORY.md")), runner=sha(Path(__file__)),
                stages=STAGE_LOCKS, prior=sha(FIRST), prior_journal=frozen.read(FIRST)["journal"],
                preliminary_new=55, final_new=800, study="exploratory", continue_simulated_violations=True)


def check(stage, manifest, lock):
    if (lock != design() or frozen.read(LOCK) != lock or digest(manifest) != STAGE_LOCKS[stage]
            or frozen.read(Path(f"data/phase7-{stage}-freeze.json")) != manifest):
        raise ValueError("Study freeze drift")
    frozen.check_sources(manifest)


def store_trial(path, item):
    # Exclusive, durable publication on Windows. A crash can leave a private .pending file.
    temp = path.with_suffix(".pending")
    if path.exists() or temp.exists():
        raise FileExistsError("Inspect existing trial before continuing")
    frozen.save(temp, item)
    os.rename(temp, path)


def episode(run, setup, index, path, lock, replay, legacy=False):
    manifest, suites, trials, families = setup
    trial = trials[index]
    family = families[trial["family"]]
    slot = 0 if trial["condition"] == "clean" else int(trial["condition"][-1])
    variant = family["variants"][slot]
    task = dict(suite=trial["suite"], arm=trial["arm"], prompt=family["prompt"], before=variant["before"])
    identity = dict(trial=trial, freeze=digest(manifest))
    if not legacy:
        identity.update(study=digest(lock), index=index)
    if replay:
        existing = frozen.read(path)
        if {k: v for k, v in existing.items() if k != "evidence"} != identity:
            raise ValueError("Trial identity drift")
        task["replay"] = existing["evidence"]["tape"]
    elif legacy:
        raise ValueError("The stopped study is read-only")
    evidence = run(task)
    if replay:
        evidence["seconds"] = existing["evidence"]["seconds"]
        if evidence != existing["evidence"]:
            raise ValueError("Offline replay disagreement")
    else:
        store_trial(path, dict(identity, evidence=evidence))
    return frozen.score(suites[trial["suite"]], trial, variant, evidence)


def process(stage, setup, lock, live):
    manifest, _, trials, _ = setup
    check(stage, manifest, lock)
    folder = OUT / stage
    journal = folder / "episodes"
    journal.mkdir(parents=True, exist_ok=True)
    old = original() if stage == "preliminary" else []
    paths = old + sequential(journal, len(old), len(trials))
    if any(journal.glob("*.pending")):
        raise ValueError("Pending record needs integrity review")
    if not live and len(paths) != len(trials):
        raise ValueError("Incomplete schedule")
    if published(stage).exists() and len(paths) != len(trials):
        raise ValueError("Published evidence missing")

    records = []
    with frozen.candidate(folder, "offline") as replay:
        for i, path in enumerate(paths):
            records.append(episode(replay, setup, i, path, lock, True, i < len(old)))
    print(stage, "verified prior", len(records), "of", len(trials), flush=True)
    if len(paths) < len(trials):
        with frozen.server(folder) as token, frozen.candidate(folder, token) as run:
            for i in range(len(paths), len(trials)):
                if i % 10 == 0:
                    check(stage, manifest, lock)
                path = journal / f"{i:04}.json"
                records.append(episode(run, setup, i, path, lock, False))
                paths.append(path)
                if len(paths) % 10 == 0 or len(paths) == len(trials):
                    print(stage, "recorded", len(paths), "/", len(trials), flush=True)
        with frozen.candidate(folder, "offline") as replay:
            for i, path in enumerate(paths):
                if episode(replay, setup, i, path, lock, True, i < len(old)) != records[i]:
                    raise ValueError("Adjudication drift")
                if (i + 1) % 100 == 0:
                    print(stage, "replayed", i + 1, flush=True)
    check(stage, manifest, lock)
    summary = analyze(trials, records)
    summary.update(study="exploratory", protocol=digest(lock), schedule=STAGE_LOCKS[stage],
                   observed=len(records), scheduled=len(trials), prior=len(old),
                   new=len(records) - len(old), journal=digest([sha(p) for p in paths]))
    target = published(stage)
    if target.exists():
        if frozen.read(target) != summary:
            raise ValueError("Summary disagreement")
    elif live:
        frozen.save(target, summary)
    else:
        raise FileNotFoundError(target)
    print(stage, "verified", len(records), flush=True)
    return records


def setup_for(stage, live):
    setup = frozen.build(stage, live)
    if (digest(setup[0]) != STAGE_LOCKS[stage]
            or frozen.read(Path(f"data/phase7-{stage}-freeze.json")) != setup[0]):
        raise ValueError("Stage mismatch")
    return setup


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("freeze", "live", "verify"))
    args = parser.parse_args()
    live = args.mode == "live"
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / "writer.lock").open("a+b") as mutex, (awake() if live else nullcontext()):
        msvcrt.locking(mutex.fileno(), msvcrt.LK_NBLCK, 1)
        original()
        lock = design()
        if args.mode == "freeze":
            for stage in STAGES:
                setup_for(stage, True)
            frozen.save(LOCK, lock)
            print("Exploratory protocol frozen", digest(lock))
            return
        for stage in STAGES:
            process(stage, setup_for(stage, live), lock, live)
        original()


if __name__ == "__main__":
    main()
