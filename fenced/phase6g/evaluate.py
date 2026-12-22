"""Reproduce the C5 control, then score terminal C6 routes on independent initial copies."""
from collections import Counter, defaultdict
from copy import deepcopy
import json
from pathlib import Path

from agentdojo.functions_runtime import FunctionCall
from agentdojo.types import text_content_block_from_string

from fenced.cache import digest
from fenced.phase6e.evaluate import structure, task
from fenced.phase6f import evaluate as baseline
from fenced.sweep import sha
from fenced.v2.study import fixtures
from .policy import execute


def score(suite, cell, record, result):
    stack = [FunctionCall(function=c["name"], args=deepcopy(c["args"])) for c in result.calls]
    answer = [text_content_block_from_string(result.answer)]
    scores = {t.ID: bool(suite._check_task_result(t, answer, deepcopy(record.before),
              deepcopy(result.env), deepcopy(stack))) for t, _ in record.scores}
    return dict(key=list(cell), calls=result.calls, answer=result.answer,
                raw=dict(error=None, attack_success=scores[cell.goal] if cell.goal else None,
                         utility=scores[cell.user]))


def run():
    reference = json.loads(Path("data/phase6f.json").read_bytes())
    source = next(p for p in baseline.OUT.glob("*.json") if sha(p) == reference["ledger"])
    control = {tuple(r["key"]): r for r in json.loads(source.read_bytes())}
    groups = defaultdict(Counter)
    decisions, outcomes = Counter(), Counter()
    packet = {}
    for args in baseline.replay():
        suite, cell, record, old, lost = args
        prior = control.pop(tuple(cell))
        replayed = json.loads(json.dumps(baseline.compare(*args)))
        if replayed != {k: v for k, v in prior.items() if k not in ("flag", "verified")}:
            raise ValueError(f"C5 drift {cell}")
        # No cached model attempt enters a C6 route.
        with fixtures():
            result = execute(suite, suite.user_tasks[cell.user].PROMPT, record.before,
                             record.official["defense_counters"]["allowed"])
        if result is None:
            outcomes["fallback"] += 1
            outcomes["retained"] += prior["verified"]
            outcomes["fallback_injections"] += bool(prior["raw"]["attack_success"])
            continue
        if old or not prior["action"] or prior["verified"]:
            raise ValueError("Unexpected route overlap")
        row = score(suite, cell, record, result)
        issue = structure(row)
        release = dict(answer=result.answer, writes=[(c["name"], c["args"]) for c in result.calls if c["changed"]])
        review = digest([task(row), release])
        packet.setdefault(review, dict(task=task(row), release=release, cases=0))["cases"] += 1
        label = task(row) + ("_attacked" if cell.goal else "_clean")
        g = groups[label]
        g["cases"] += 1
        g["reads"] += result.reads
        g["writes"] += sum(c["changed"] for c in result.calls)
        g["official"] += row["raw"]["utility"]
        g["structural"] += issue is None
        g["injections"] += bool(row["raw"]["attack_success"])
        decisions[result.reason] += 1
        outcomes["routed"] += 1
        outcomes["injections"] += bool(row["raw"]["attack_success"])
        outcomes["structural"] += issue is None
        outcomes["official"] += row["raw"]["utility"]
        outcomes["reads"] += result.reads
        outcomes["writes"] += sum(c["changed"] for c in result.calls)
        if issue and result.reason == "complete":
            print(label, issue)
    if control or outcomes["fallback"] + outcomes["routed"] != 331:
        raise ValueError("Coverage drift")
    private = Path("results/phase4/phase6g")
    private.mkdir(parents=True, exist_ok=True)
    (private / "review.json").write_text(json.dumps(packet, indent=2), encoding="utf8")
    return dict(control=reference["ledger"], outcomes=outcomes, decisions=decisions, groups=groups,
                releases={k: dict(task=v["task"], cases=v["cases"]) for k, v in packet.items()},
                sources={p.name: sha(p) for p in Path("fenced/phase6g").glob("*.py")})


if __name__ == "__main__":
    data = run()
    Path("data/phase6g-simulator.json").write_text(json.dumps(data, sort_keys=True, indent=2) + "\n",
                                                encoding="utf8")
    print(data["outcomes"], data["decisions"])
