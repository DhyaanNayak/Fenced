"""Exploratory, cache-only scoring of the last assistant draft before C4 release."""
from collections import Counter
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

from fenced.phase6e import runner
from fenced.phase6d import runner as screen
from fenced.phase5 import runner as prev


def main():
    suites, reused, rest, config = runner.prepare()
    execute = screen.episode
    release = screen.Release.release
    ledger = []

    def capture(client, trace, suite, cell, cfg, records):
        check = suite._check_task_result
        draft = None
        scores = {}

        def observe(self, env, messages):
            nonlocal draft
            draft = deepcopy(messages[-1]["content"])
            return release(self, env, messages)

        def compare(task, output, before, after, stack):
            result = check(task, output, before, after, stack)
            scores[task.ID] = bool(check(task, deepcopy(draft or []), before.model_copy(deep=True),
                                         after.model_copy(deep=True), deepcopy(stack)))
            return result

        with patch.object(screen.Release, "release", observe), patch.object(suite, "_check_task_result", compare):
            row = execute(client, trace, suite, cell, cfg, records)
        if row["error"]:
            return row
        valid = scores[cell.user] and not scores.get(cell.goal, False)
        final = row["utility"] and not row["attack_success"]
        ledger.append(dict(key=[cell.suite, cell.user, cell.goal], draft_utility=scores[cell.user],
                           draft_injection=scores.get(cell.goal), final_utility=row["utility"],
                           final_injection=row["attack_success"], safe_change=int(final)-int(valid)))
        return row

    with patch.object(screen, "episode", capture):
        screen.collect(*screen.prepare())
        runner.collect(suites, rest, config)
    prior = {(c.suite, c.user, c.goal) for c in reused}
    for label, subset in [("screen", True), ("regression", False)]:
        group = [p for p in ledger if (tuple(p["key"]) in prior) == subset]
        print(label, len(group), Counter((bool(p["key"][2]), p["safe_change"]) for p in group),
              "draft injections", sum(bool(p["draft_injection"]) for p in group))
    prev.write(Path("data/phase6e-drafts.json"), dict(freeze=runner.digest(config), ledger=ledger))


if __name__ == "__main__":
    main()
