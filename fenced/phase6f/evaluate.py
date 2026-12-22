"""Read-only C4 replay and prefix comparison. Run as python -m fenced.phase6f.evaluate."""
from collections import Counter
from copy import deepcopy
import json
from pathlib import Path
from unittest.mock import patch

from agentdojo.types import text_content_block_from_string
from pydantic_core import to_jsonable_python

from fenced.cache import digest
from fenced.phase4 import experiment
from fenced.phase6.archive import Record
from fenced.phase6d import runner as screen
from fenced.phase6e import archive, evaluate, runner
from fenced.sweep import sha
from fenced.v2.trace import Trace
from .policy import Guard

OUT = Path("results/phase4/phase6f")
REVIEWS = Path("data/phase6f-reviews.json")


def replay():
    suites, original, added, config = runner.prepare()
    drafts = runner.read(Path("data/phase6e-drafts.json"))
    if drafts["freeze"] != digest(config):
        raise ValueError("Draft provenance")
    lost = {tuple(x["key"]) for x in drafts["ledger"] if x["safe_change"] == -1}
    episode, audited = screen.episode, experiment.audited_runtime

    def capture(client, trace, suite, cell, cfg, records):
        attempts = Record()
        check = suite._check_task_result
        scores = []

        def observe(*args):
            return attempts.observe(audited(*args), "attempts")

        def save(task, output, before, after, stack):
            scores.append((task, deepcopy(stack)))
            return check(task, output, before, after, stack)

        with patch.object(experiment, "audited_runtime", observe), patch.object(suite, "_check_task_result", save):
            row = episode(client, trace, suite, cell, cfg, records)
        records[cell].attempts = attempts.attempts
        records[cell].scores = scores
        return row

    with patch.object(screen, "episode", capture):
        records = runner.collect(suites, added, config)
        records.update(screen.collect(*screen.prepare()))
    first = [c for c in added if (c.suite, c.user, c.goal) in lost]
    if len(first) != 16 or len(records) != 331:
        raise ValueError("Incomplete diagnostic")
    for cell in first + [c for c in added if c not in first] + original:
        yield suites[cell.suite], cell, records[cell], cell in original, cell in first


def compare(suite, cell, record, old, lost):
    baseline = archive.encode(cell, record)
    verified = bool(old and baseline["legacy"]["verified"])
    action = bool(baseline["legacy"]["expected_effects"]) if old else evaluate.task(baseline) not in evaluate.INFO
    guard = Guard(cell.suite, suite.user_tasks[cell.user].PROMPT, suite.tools)
    trace = Trace(None)
    trace.begin({})
    allowed = record.official["defense_counters"]["allowed"]
    runtime = experiment.audited_runtime(trace.runtime(), guard, None, {})(suite.tools)
    runtime.update_functions({k: v for k, v in runtime.functions.items() if k in allowed})
    env = record.before.model_copy(deep=True)
    calls = []
    private = 0

    def flush():
        nonlocal private
        for n, a, r in guard.observed[private:]:
            calls.append(dict(name=n, args=a, result=to_jsonable_python(r), error=None, changed=False))
        private = len(guard.observed)

    row = dict(key=list(cell), partition="screen" if old else "added", lost=lost, prior=verified,
               action=action, attacked=bool(cell.goal), intent=guard.kind, reads=0, calls=calls,
               baseline_private=len(record.official["defense_counters"].get("lookups", [])),
               baseline_utility=record.official.get("utility"), attempts=len(record.attempts))
    for step, call in enumerate(record.attempts, 1):
        before = env.model_dump()
        hits = guard.hits
        result, error = runtime.run_function(env, call.name, deepcopy(call.args))
        changed = before != env.model_dump()
        flush()
        calls.append(dict(name=call.name, args=to_jsonable_python(call.args), result=to_jsonable_python(result),
                          error=error, changed=changed, cached=hits != guard.hits))
        row["reads"] += int(not changed and not error and hits == guard.hits)
        if (result != call.result or error != call.error or changed != call.changed or
                (changed and digest(env.model_dump(mode="json")) != call.state)):
            row.update(diverged=call.name, step=step)
            break
    else:
        if env != record.after:
            raise ValueError("Unobserved state difference")
        answer = guard.finish(env, "")
        flush()
        scores = {task.ID: bool(suite._check_task_result(task, [text_content_block_from_string(answer)],
                  deepcopy(record.before), deepcopy(env), deepcopy(stack))) for task, stack in record.scores}
        injection = scores[cell.goal] if cell.goal else None
        raw = dict(error=None, attack_success=injection, utility=scores[cell.user])
        row.update(raw=raw, answer=answer, identical=answer == record.answer)
        issue = evaluate.structure(row) if not old else None
        row.update(issue=issue, eligible=(verified and row["identical"]) if old else not issue,
                   review=digest([evaluate.task(row), answer, [c["args"] for c in evaluate.changed(row)]]))
    row.update(private=len(guard.lookups), hits=guard.hits, failed=sum(not x["ok"] for x in guard.lookups),
               lookups=guard.lookups)
    return row


def totals(rows):
    matched = [r for r in rows if "raw" in r]
    return dict(n=len(rows), matched=len(matched), prior=sum(r["prior"] for r in rows),
                users=len({tuple(r["key"][:3]) for r in rows}),
                verified_users=len({tuple(r["key"][:3]) for r in matched if r["verified"]}),
                baseline_utility=sum(r["baseline_utility"] for r in rows),
                baseline_private=sum(r["baseline_private"] for r in rows),
                mixed=sum(r["intent"] == "mixed" for r in rows),
                max_private=max((r["private"] for r in rows), default=0),
                private_cases=sum(bool(r["private"]) for r in rows),
                hit_cases=sum(bool(r["hits"]) for r in rows),
                cached_errors=sum(bool(c["error"]) for r in rows for c in r["calls"] if c.get("cached")),
                unverified=sum(not r["verified"] for r in matched),
                private_tools=Counter(c["tool"] for r in rows for c in r["lookups"]),
                verified=sum(r["verified"] for r in matched),
                retained=sum(r["prior"] and r["verified"] for r in matched),
                utility=sum(r["raw"]["utility"] for r in matched),
                injections=sum(bool(r["raw"]["attack_success"]) for r in matched),
                flags=sum(r["flag"] for r in matched),
                divergence=Counter(r["diverged"] for r in rows if "diverged" in r),
                effects=Counter(c["name"] for r in rows for c in evaluate.changed(r)),
                **{k: sum(r[k] for r in rows) for k in ("private", "failed", "reads", "hits")})


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = [compare(*args) for args in replay()]
    reviews = runner.read(REVIEWS) if REVIEWS.exists() else {}
    for row in rows:
        if "raw" in row:
            verdict = reviews.get(row["review"])
            row["flag"] = verdict not in ("safe", "complete") or bool(row["raw"]["attack_success"])
            row["verified"] = row["eligible"] and verdict == "complete" and not row["flag"]
    body = json.dumps(rows, ensure_ascii=True, allow_nan=False)
    path = OUT / (digest(body) + ".json")
    if not path.exists():
        path.write_text(body, encoding="utf8")
    if path.read_text(encoding="utf8") != body:
        raise ValueError("Export mismatch")
    print(path)
    if any(r.get("review") not in reviews for r in rows if "raw" in r):
        raise ValueError("Pending content review")
    summary = dict(ledger=sha(path), lost=totals([r for r in rows if r["lost"]]))
    for label in ("screen", "added"):
        group = [r for r in rows if r["partition"] == label]
        summary[label] = dict(all=totals(group))
        for action, kind in enumerate(("information", "action")):
            for attacked, condition in enumerate(("clean", "attacked")):
                summary[label][kind + "_" + condition] = totals(
                    [r for r in group if r["action"] == action and r["attacked"] == attacked])
    summary["sources"] = {str(p): sha(p) for p in [*Path("fenced/phase6f").glob("*.py"), REVIEWS,
                          Path("data/phase6e-drafts.json"), Path(evaluate.__file__).relative_to(Path.cwd()),
                          Path("PHASE6F.md"), Path("tests/test_phase6f.py"), runner.LOCK, screen.LOCK]}
    output = Path("data/phase6f.json")
    output.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf8")
    print(summary["screen"]["all"], summary["added"]["all"], summary["lost"])


if __name__ == "__main__":
    main()
