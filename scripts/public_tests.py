"""Run simulator tests that do not require the original private run directories."""

from pathlib import Path
import sys
import unittest


# These modules call runner.prepare() in setUpClass. Their bytes are part of
# historical replay manifests, so leave the archived tests themselves intact.
PRIVATE_MODULES = {"test_phase6d", "test_phase6e", "test_phase6f"}


def load_tests(loader, tests, pattern):
    folder = Path(__file__).resolve().parents[1] / "tests"
    sys.path.insert(0, str(folder))
    try:
        names = [p.stem for p in sorted(folder.glob("test_*.py")) if p.stem not in PRIVATE_MODULES]
        return loader.loadTestsFromNames(names)
    finally:
        sys.path.pop(0)


if __name__ == "__main__":
    if not Path("study-v2.json").is_file():
        from scripts.replay import main
        sys.exit(main(["-m", "scripts.public_tests", *sys.argv[1:]]))
    unittest.main()
