"""Collect actual attempted dispatches, privately, from exact offline replays."""
from pathlib import Path
from unittest.mock import patch

from fenced.phase6 import archive
from fenced.phase6b import runner as live

OUT = Path("results/phase6c")


def replay():
    suites, cells, config = live.prepare()
    runtime = live.screen.experiment.audited_runtime
    episode = live.episode

    def capture(*args, **kwargs):
        probe = archive.Record()

        def instrument(*params):
            return probe.observe(runtime(*params), "attempts")

        with patch.object(live.screen.experiment, "audited_runtime", instrument):
            row = episode(*args, **kwargs)
        kwargs["records"][args[3]].attempts = probe.attempts
        return row

    with patch.object(live, "episode", capture):
        records = live.collect(suites, cells, config)
    records.update(archive.replay()[2])
    if len(records) != 297 or any(not r.attempts and r.calls for r in records.values()):
        raise ValueError("Incomplete replay or missing attempts")
    OUT.mkdir(parents=True, exist_ok=True)
    packet = live.packet(suites, records)
    live.write(OUT / "blind.json", packet)
    return suites, records, packet


if __name__ == "__main__":
    print(len(replay()[2]), "distinct texts")
