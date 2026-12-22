"""Check archived outputs and public study inputs with Python's standard library."""

import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"


def read(name):
    return json.loads((DATA / name).read_bytes())


def check_file(name, expected):
    path = ROOT / name
    if "/" not in name and name.endswith(".py"):
        path = ROOT / "scripts/archive" / name
    if "/" not in name and name.endswith(".md"):
        path = ROOT / "docs/protocols" / name
    if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
        raise ValueError(f"Frozen file changed: {name}")


def digest(obj):
    # Match fenced.cache.digest without importing the local inference dependencies.
    canonical = json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(canonical.encode()).hexdigest()


def check_freezes():
    design = json.loads((ROOT / "docs/protocols/data/phase7-design.json").read_bytes())
    check_file("PHASE6_PROTOCOL.md", design["protocol_sha256"])
    check_file("data/phase6i-freeze.json", design["c8_freeze_sha256"])
    c8 = read("phase6i-freeze.json")
    check_file("data/phase6i.json", c8["report"])
    for name, expected in c8["sources"].items():
        check_file(name, expected)

    metrics = read("phase7-metrics.json")
    for name, expected in metrics["sources"].items():
        check_file(name if name == "phase7_metrics.py" else f"data/{name}", expected)
    followup = read("phase7-exploratory-freeze.json")
    check_file("PHASE7_EXPLORATORY.md", followup["protocol"])
    check_file("phase7_explore.py", followup["runner"])
    check_file("data/phase7-preliminary.json", followup["prior"])
    for stage, count in (("preliminary", 92), ("final", 800)):
        freeze = read(f"phase7-{stage}-freeze.json")
        report = read(f"phase7-exploratory-{stage}.json")
        if not (report["protocol"] == digest(followup)
                and report["schedule"] == followup["stages"][stage] == digest(freeze)
                and report["allocation"] == freeze["stage"] == stage
                and report["new"] == followup[f"{stage}_new"]
                and report["new"] + report["prior"] == count
                and report["observed"] == report["scheduled"] == count):
            raise ValueError(f"Inconsistent Phase 7 {stage} schedule or coverage")
        for name, expected in freeze["sources"].items():
            if not name.startswith("results/phase7/custody/"):
                check_file(name, expected)
    print("Checked public Phase 6I and Phase 7 inputs and trial counts.", flush=True)


def check_outputs():
    # Give the original renderers only public inputs and a disposable output directory.
    with TemporaryDirectory() as tmp:
        work = Path(tmp)
        (work / "data").mkdir()
        (work / "docs/figures").mkdir(parents=True)
        (work / "docs/reports").mkdir()
        for source in ("data/study-v2.json", "data/study-v2.jsonl", "data/phase5.json",
                       "data/phase6b.json", "data/phase6d.json", "data/phase6e.json",
                       "data/phase6i-challenge-results.json", "data/phase7-exploratory-final.json"):
            shutil.copyfile(ROOT / source, work / source)
        for script, outputs in (
            ("scripts/overview.py", ("docs/figures/defenses.svg", "docs/figures/holdout.svg",
                                     "docs/figures/wording.svg", "docs/figures/tokens.svg")),
            ("scripts/analyze_study.py", ("docs/reports/REPORT.md", "docs/figures/cost.svg", "docs/figures/outcomes.svg")),
            ("scripts/phase5_report.py", ("docs/reports/PHASE5_TABLES.md", "docs/figures/phase5.svg")),
            ("scripts/phase6b_charts.py", ("docs/figures/phase6b.svg", "docs/figures/phase6b-pairs.svg")),
            ("scripts/phase6d_chart.py", ("docs/figures/phase6d.svg",)),
            ("scripts/phase6e_charts.py", ("docs/figures/phase6e.svg",)),
            ("scripts/phase7_chart.py", ("docs/figures/phase7.svg",)),
        ):
            subprocess.run([sys.executable, "-I", "-S", "-X", "utf8", ROOT / script],
                           cwd=work, check=True)
            for name in outputs:
                if (work / name).read_text("utf8") != (ROOT / name).read_text("utf8"):
                    raise ValueError(f"Rebuilt output differs: {name}")
            print("Reproduced", ", ".join(outputs))


if __name__ == "__main__":
    check_freezes()
    subprocess.run([sys.executable, "-I", "-S", ROOT / "scripts/check_phase7.py"], check=True)
    check_outputs()
