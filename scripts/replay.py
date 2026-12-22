"""Run the frozen experiment in its original layout.

Usage: python scripts/replay.py [--local] <Python script or -m module> [args...]
Only --local connects the temporary workspace to models, .tools and results.
"""

import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory


ROOT = Path(__file__).resolve().parents[1]


def prepare(work):
    """Keep source locations and file bytes consistent with the recorded manifests."""
    for folder in ("data", "docs", "fenced", "scripts", "tests"):
        shutil.copytree(ROOT / folder, work / folder,
                        ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".env*"))
    for directory, pattern in (("scripts/archive", "*.py"), ("docs/protocols", "PHASE*.md")):
        for source in (work / directory).glob(pattern):
            shutil.copyfile(source, work / source.name)
    for path in ("uv.lock", "data/study-v2.json", "data/D0.sha256", "scripts/analyze_study.py"):
        shutil.copyfile(ROOT / path, work / Path(path).name)
    shutil.copyfile(work / "docs/protocols/data/phase7-design.json", work / "data/phase7-design.json")


def connect_local(work):
    """Link only the original run directories. Never copy or remove their contents."""
    (ROOT / "results").mkdir(exist_ok=True)
    for name in ("results", "models", ".tools"):
        source = ROOT / name
        if not source.is_dir():
            continue
        if os.name == "nt":
            # Directory junctions on Windows work without developer mode.
            subprocess.run(
                ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command",
                 "$ErrorActionPreference = 'Stop'; New-Item -ItemType Junction "
                 "-Path $env:FENCED_LINK -Target $env:FENCED_SOURCE | Out-Null"],
                env={**os.environ, "FENCED_LINK": str(work / name), "FENCED_SOURCE": str(source)},
                check=True, creationflags=subprocess.CREATE_NO_WINDOW,
            )
        else:
            (work / name).symlink_to(source, target_is_directory=True)


def main(args):
    local = args[:1] == ["--local"]
    if local:
        args = args[1:]
    if not args or args[0] in {"-h", "--help"}:
        print(__doc__)
        return 0 if args else 2
    with TemporaryDirectory(prefix="fenced-") as folder:
        work = Path(folder)
        prepare(work)
        if local:
            connect_local(work)
        return subprocess.run([sys.executable, *args], cwd=work).returncode


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
