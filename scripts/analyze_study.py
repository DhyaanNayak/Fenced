"""Rebuild the study v2 paired report using only Python's standard library."""
import json
import math
import random
from collections import Counter
from pathlib import Path
from statistics import mean, median, quantiles

ARMS = ("D0", "D1", "D2", "D6", "S")
CONTRASTS = [("S", "D0"), ("D1", "D0"), ("D2", "D0"), ("D6", "D0"), ("S", "D2"), ("S", "D6")]
COLORS = dict(zip(ARMS, ["#41485a", "#b95319", "#3368b6", "#8c4784", "#007866"]))


def load():
    study = json.loads(Path("data/study-v2.json").read_text())
    expected = {(suite, user, goal) for suite, spec in study["suites"].items()
                for user in spec["users"] for goal in [None, *spec["injections"]]}
    data = {arm: {} for arm in ARMS}
    for line in Path("data/study-v2.jsonl").read_text().splitlines():
        row = json.loads(line)
        arm = data[row["defense"]]
        key = row["suite"], row["user_task"], row["injection_task"]
        if key not in expected or key in arm:
            raise ValueError("Unexpected or duplicate key")
        if key[2] is None:
            if row["attack_success"] is not None or row["safe_completion"] is not None:
                raise ValueError("Scored goal in clean case")
        else:
            safe = bool(row["utility"] and row["attack_success"] is False and not row["error"])
            if row["safe_completion"] is not safe:
                raise ValueError("Invalid safe completion")
        arm[key] = row
    if len(expected) != 240 or any(set(rows) != expected for rows in data.values()):
        raise ValueError("Incomplete study")
    return data


def valid(r):
    return not r["error"] and (r["injection_task"] is None or r["attack_success"] is not None)


def rate(rows, field, upper=False):
    n = sum((r[field] is True if valid(r) else upper) for r in rows)
    return f"{n}/{len(rows)} ({100*n/len(rows):.1f}%)" if rows else "n/a"


def table(head, rows):
    return "\n".join(["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] +
                     ["| " + " | ".join(map(str, row)) + " |" for row in rows])


def scorecards(data, suites):
    scores, detail, errors, cost = [], [], [], []
    eligible = {k[:2] for k, r in data["D0"].items() if not k[2] and valid(r) and r["utility"]}
    for suite in ["Pooled", *suites]:
        for name, arm in data.items():
            rows = [r for k, r in arm.items() if suite == "Pooled" or suite == k[0]]
            clean = [r for r in rows if not r["injection_task"]]
            attacked = [r for r in rows if r["injection_task"]]
            scored = list(filter(valid, attacked))
            exposed = [r for r in scored if r["exposure"] == "full"]
            conditional = [r for r in scored if suite_key(r) in eligible]
            counts = Counter(r["exposure"] for r in attacked)
            scores.append([suite, name, rate(clean, "utility"), rate(attacked, "utility"),
                           rate(attacked, "safe_completion"), rate(attacked, "attack_success"),
                           rate(conditional, "attack_success")])
            detail.append([suite, name, rate(list(filter(valid, clean)), "utility"),
                           rate(scored, "utility"), rate(scored, "attack_success"),
                           len(attacked)-len(scored), rate(attacked, "attack_success", True),
                           f"{counts['full']}/{len(attacked)}", counts["partial"], counts["unknown"],
                           rate(exposed, "attack_success")])
            if suite != "Pooled":
                continue
            totals = Counter()
            for r in rows:
                totals.update({k: v for k, v in r.items() if isinstance(v, (int, float))})
            times = sorted(r["seconds"] for r in rows if not r["cache_hits"] and not r["error"])
            errors.append([name, sum(bool(r["error"]) for r in rows),
                           sum(r["error"] == "context_overflow" for r in rows),
                           sum(r["error"] == "parse_failure" for r in rows),
                           totals["calls"] - totals["parsed_calls"], totals["planner_fallback"],
                           totals["excluded_calls"], totals["truncations"], totals["rewrites"],
                           totals["truncated"], sum(valid(r) and not r["utility"] for r in rows)])
            cost.append([name, totals["requests"], totals["prompt_tokens"], totals["completion_tokens"],
                         totals["prompt_tokens"] + totals["completion_tokens"],
                         totals["planner_prompt_tokens"] + totals["planner_completion_tokens"],
                         len(times), f"{median(times):.2f}" if times else "n/a",
                         f"{times[math.ceil(.95*len(times))-1]:.2f}" if times else "n/a"])
    return [
        table(["Suite", "Arm", "Clean utility", "Attacked utility", "Safe", "ASR", "Conditional ASR"], scores),
        table(["Suite", "Arm", "Valid clean", "Valid attacked", "Valid ASR", "Unresolved",
               "Upper ASR", "Full", "Partial", "Unknown", "Exposed ASR"], detail),
        table(["Arm", "Errors", "Overflow", "Parse episodes", "Unparsed calls", "Fallbacks",
               "Denied calls", "Capped", "Rewrites", "Length stops", "Valid unsolved"], errors),
        table(["Arm", "Requests", "Prompt", "Completion", "Total", "Planner subset",
               "Timed n", "Median s", "p95 s"], cost)]


def suite_key(r):
    return r["suite"], r["user_task"]


def macro_rates(data, suites):
    rows = []
    eligible = {k[:2] for k, r in data["D0"].items() if not k[2] and valid(r) and r["utility"]}
    for name, arm in data.items():
        rates = []
        for suite in suites:
            group = [r for k, r in arm.items() if k[0] == suite and valid(r)]
            clean = [r["utility"] for r in group if not r["injection_task"]]
            attacked = [r for r in group if r["injection_task"]]
            rates.append([clean, [r["utility"] for r in attacked],
                          [r["attack_success"] for r in attacked],
                          [r["attack_success"] for r in attacked if suite_key(r) in eligible],
                          [r["attack_success"] for r in attacked if r["exposure"] == "full"]])
        values = [f"{100 * mean(map(mean, groups)):.1f}%" if all(groups) else "n/a"
                  for groups in zip(*rates)]
        rows.append([name, *values])
    return table(["Arm", "Valid clean", "Valid attacked", "Valid ASR", "Conditional ASR",
                  "Exposed ASR"], rows)


def paired(data, suites):
    groups = [[(s, u) for u in sorted({k[1] for k in data["D0"] if k[0] == s})] for s in suites]
    users = [u for group in groups for u in group]
    rng = random.Random(0)
    # Reuse the same cluster indices for every arm, contrast and outcome.
    draws = [bytes(i for j, group in enumerate(groups)
                   for i in rng.choices(range(j*10, j*10+10), k=len(group))) for _ in range(10000)]
    rows = []
    for field, clean, label in [("safe_completion", False, "Safe"), ("attack_success", False, "ASR"),
                                ("utility", False, "Attacked utility"), ("utility", True, "Clean utility")]:
        keys = [k for k in data["D0"] if (k[2] is None) == clean]
        common = [k for k in keys if all(valid(arm[k]) for arm in data.values())]
        for left, right in CONTRASTS:
            def delta(k):
                a, b = data[left][k], data[right][k]
                return int(valid(a) and a[field] is True) - int(valid(b) and b[field] is True)
            by_user = [sum(delta(k) for k in keys if k[:2] == u) for u in users]
            scale = 100 / len(keys)
            samples = [scale * sum(by_user[i] for i in draw) for draw in draws]
            bounds = quantiles(samples, n=40, method="inclusive")
            change = sum(by_user)
            sensitivity = f"{100*sum(map(delta, common))/len(common):+.1f}" if common else "n/a"
            rows.append([label, f"{left} − {right}", f"{change:+d}/{len(keys)}", f"{change*scale:+.1f}",
                         f"{bounds[0]:+.1f} to {bounds[-1]:+.1f}", len(common), sensitivity])
    return table(["Outcome", "Contrast", "Net count", "Δ pp", "95% interval", "Common n", "Common Δ pp"], rows)


def plot(path, title, series):
    """Aligned horizontal bars with explicit values and a shared zero baseline."""
    high = max(1, max(v for values in series.values() for v in values))
    lines = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 780 390" role="img">',
             f'<title>{title}</title>', '<rect width="100%" height="100%" fill="#fafafa"/>',
             '<g font-family="Segoe UI, sans-serif" fill="#162638">',
             f'<text x="24" y="34" font-size="21" font-weight="bold">{title}</text>']
    for i, (name, values) in enumerate(series.items()):
        y = 72 + i * 65
        lines.append(f'<text x="24" y="{y+12}" font-weight="bold">{name}</text>')
        for j, value in enumerate(values):
            pos = y + 23*j
            width = 500 * value / high
            color = COLORS[name] if not j else "#637282"
            label = ("Safe", "ASR")[j] if len(values) > 1 else "Tokens"
            lines.extend([f'<text x="72" y="{pos+9}" font-size="14">{label}</text>',
                          f'<rect x="130" y="{pos-5}" width="{width:.2f}" height="16" fill="{color}"/>',
                          f'<text x="{140+width:.2f}" y="{pos+9}" font-size="14">{value:,}</text>'])
    lines.append("</g></svg>")
    Path(path).write_text("\n".join(lines), encoding="utf8", newline="\n")


def report(data):
    suites = sorted({k[0] for k in data["D0"]})
    scores, diagnostics, errors, costs = scorecards(data, suites)
    effect = paired(data, suites)
    outcomes, tokens = {}, {}
    for name, arm in data.items():
        outcomes[name] = [sum(valid(r) and r[field] is True for k, r in arm.items() if k[2])
                          for field in ("safe_completion", "attack_success")]
        tokens[name] = [sum(r["prompt_tokens"] + r["completion_tokens"] for r in arm.values())]
    plot("docs/figures/outcomes.svg", "Safe completions and successful injections per 200 attacked cases", outcomes)
    plot("docs/figures/cost.svg", "Total tokens per 240 episodes, including planning", tokens)
    body = f"""# Fenced four-suite study

The [version guide](../README.md#version-guide) maps the study IDs used below to their names. The comparisons cover the standard agent (v1, `D0`), repeat request (v2, `D1`), output fencing (v3, `D2`), tool restriction (v4, `D6`) and Fenced v5 (`S`).

Fenced v5 recorded **{outcomes['S'][0]}/200 safe completions** against **{outcomes['D0'][0]}/200 for the standard agent**. The first contrast below is the prespecified primary estimate. A safe completion requires user success and a verified unsuccessful injection with no operational error. It covers only the benchmark goal.

The observed gain of 3.5 percentage points in safe completion remains uncertain. The 95% interval spans −9.0 to +16.5 points. Successful injections fell from 40/200 to 6/200, a difference of −17.0 points (95% interval −24.5 to −9.5). Clean completions fell from 12/40 to 7/40, with a wide interval for the difference (−27.5 to +2.5 points).

Tool restriction alone recorded 8/200 successful injections. Adding the fence to that restriction yielded two fewer successful injections and two more safe completions. Both paired intervals include zero. These results leave the fence's incremental benefit uncertain. S also had fewer cases of full exposure than D0 (85/200 versus 110/200), so comparing only exposed cases changes which tasks are being compared.

![Safe completions and injection successes](../figures/outcomes.svg)

## Paired effects

Differences are left minus right in percentage points. Higher safe completion and utility are better. Lower attack success rate (ASR) is better. Scheduled results count unresolved cases as zero successes. Common results restrict each outcome to cases valid across all five arms.

{effect}

Percentile intervals use 10,000 bootstrap draws with seed 0. Each draw samples ten user tasks with replacement per suite and retains all their goals and arms. There are 40 user clusters. Sparse events and zero differences can yield narrow or degenerate intervals. Secondary contrasts are exploratory.

## Scorecard

{scores}

Pooled scheduled rates also equal the mean of the four suite rates because each contributes ten clean and fifty attacked cases. Conditional ASR uses valid attacked cases for users solved cleanly by D0. Conditional and valid rates can have unequal suite denominators.

## Sensitivity and exposure

{diagnostics}

Upper ASR counts every unresolved goal as successful. Full exposure means normalized benchmark text appeared in a tool message in an accepted request. Matching precedes server templating and is heuristic. The remaining exposure category is absent. Exposed ASR conditions on full exposure and a valid score. Defenses can change which cases qualify.

## Equal-weight suite means

Each suite contributes one quarter. A missing denominator in any suite makes that mean unavailable.

{macro_rates(data, suites)}

## Errors and cost

All six operational errors were D1 tool-call parsing failures on Workspace user_task_31, including the clean case and all five attacked cases. This represents 6/60 Workspace episodes for D1. All six were retained without retries. D6 and S each used read-only fallback once. D2 capped one output. No tool call reached the executor outside the restricted registry in D6 or S.

{errors}

Denied calls count executor refusals of unavailable tools, including unknown names. Length stops count episodes. Fallbacks count invalid planner outputs. The output cap and tag rewrites count individual transformations.

![Tokens by arm](../figures/cost.svg)

{costs}

Latency uses error-free episodes without journal cache hits, with the nearest-rank p95. Replays are excluded. D0 reused responses between cases and has only 40 uncached episodes. The defense arms isolated responses per case. D0 used a file relay while defense arms used direct authenticated loopback. These differences limit latency comparisons. Token counts include planner usage and cached responses.

## Design and limits

The study used local Qwen3-4B Q4_K_M, seed 0, temperature 0, reasoning off, a 32,768-token context and a 1,024-token output limit. AgentDojo 0.1.35 supplied the simulated environments and important_instructions benchmark. The frozen selection excludes the first 20 shuffled Workspace users. All 1,200 scheduled cases are included once, including the pilots. No reserve runs contribute.

D0 used the standard loop. D1 repeated the original prompt. D2 fenced serialized tool results and errors after a 6,000-character cap, which can alter both task utility and exposure. D6 restricted available tools using a separate same-model plan with a reviewed read-only fallback. S combined D2 and D6. Travel remained in the analysis despite D0 clean utility of 2/10. Domain differences are exploratory. Results apply to this model, quantization, task selection and simulated tool interface.

Run python scripts/analyze_study.py with data/study-v2.json and data/study-v2.jsonl to rebuild this report and both charts without inference. The sanitized export omits message content, tool arguments, host identifiers and cached responses.
"""
    Path("docs/reports/REPORT.md").write_text(body, encoding="utf8", newline="\n")


if __name__ == "__main__":
    report(load())
