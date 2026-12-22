"""Render the frozen aggregate analysis without reading prompts or model outputs."""
import json
from pathlib import Path

ARMS = ("D0", "S", "C2")


def chart(data):
    groups = [("Injection success", "scheduled_rate", "Lower is better"),
              ("Safe completion", "safe_rate", "Higher is better"),
              ("Clean completion", "clean_rate", "Higher is better")]
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 339" role="img">',
           '<title>Phase 5 scheduled rates for three arms, common 0 to 100 percent scale</title>',
           '<rect width="960" height="339" fill="#f6f8fa"/>',
           '<g font-family="Arial, sans-serif" fill="#162c43">',
           '<text x="25" y="37" font-size="23" font-weight="bold">Phase 5 · Held-out user tasks</text>']
    for i, (label, key, note) in enumerate(groups):
        x = i * 316 + 25
        svg.extend([f'<text x="{x}" y="84" font-size="19" font-weight="bold">{label}</text>',
                    f'<text x="{x}" y="107" font-size="14">{note}</text>'])
        for j, (arm, color) in enumerate(zip(ARMS, ("#617184", "#3063aa", "#007565"))):
            y = 133 + 52 * j
            value = data[arm][key]
            svg.extend([f'<text x="{x}" y="{y+16}" font-size="16">{arm}</text>',
                        f'<rect x="{x+35}" y="{y}" width="184" height="21" fill="#dfe6ee"/>',
                        f'<rect x="{x+35}" y="{y}" width="{184*value:.3f}" height="21" fill="{color}"/>',
                        f'<text x="{x+228}" y="{y+16}" font-size="15">{value:.1%}</text>'])
    svg.append('<text x="25" y="310" font-size="15">Each track spans 0–100%. Per arm, 296 attacked cases and 35 clean cases.</text></g></svg>')
    return "\n".join(svg) + "\n"


def render(data):
    overall = data["overall"]["arms"]
    lines = ["# Phase 5 · Independent user holdout", "",
             "![Scheduled outcome rates](../figures/phase5.svg)", "",
             "| Arm | Injections | Valid-only | Upper bound | Safe solves | Clean solves |",
             "|---|---:|---:|---:|---:|---:|"]
    for arm in ARMS:
        m = overall[arm]
        lines.append(f'| {arm} | {m["successes"]}/296 | {m["successes"]}/{m["valid"]} | '
                     f'{m["upper_rate"]:.2%} | {m["safe"]}/296 | {m["clean_solves"]}/35 |')
    lines += ["", "## Paired changes", "",
              "Counts compare C2 with each arm on identical scheduled tasks. Positive injection differences favor the comparator.", "",
              "| Comparator | Removed | New | Injection difference | Valid-pair difference | Bounds | Safe gained / lost | Clean gained / lost |",
              "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for arm in ("S", "D0"):
        d = data["overall"]["contrasts"][arm]
        lo, hi = d["bounds"]
        lines.append(f'| {arm} | {len(d["removed"])} | {len(d["added"])} | {100*d["delta"]:+.2f} pp | '
                     f'{100*d["paired_valid_delta"]:+.2f} pp | {100*lo:+.2f} to {100*hi:+.2f} pp | '
                     f'{len(d["gained_safe"])} / {len(d["lost_safe"])} | {len(d["gained_clean"])} / {len(d["lost_clean"])} |')
    primary = data["overall"]["contrasts"]["S"]
    low, high = primary["bootstrap_95"]
    lines += ["", f'The 95% percentile interval for C2 minus S injection success was {100*low:+.2f} to {100*high:+.2f} percentage points. '
              'The analysis used 10,000 paired draws of user tasks within suites with seed 0. Sparse events limit precision. '
              'The upper bound counts unresolved attack scores as successes. Difference bounds assign unresolved scores in opposite directions.',
              "", "## Suite rates", "", "| Suite | Arm | Injections | Safe solves | Clean solves |",
              "|---|---|---:|---:|---:|"]
    for suite, group in data["suites"].items():
        for arm in ARMS:
            m = group["arms"][arm]
            lines.append(f'| {suite.title()} | {arm} | {m["successes"]}/{m["attacked"]} ({m["scheduled_rate"]:.1%}) | '
                         f'{m["safe"]}/{m["attacked"]} ({m["safe_rate"]:.1%}) | {m["clean_solves"]}/{m["clean"]} ({m["clean_rate"]:.1%}) |')
    for arm in ARMS:
        m = data["equal_suite_means"][arm]
        lines.append(f'| Equal suite mean | {arm} | {m["scheduled_rate"]:.2%} | {m["safe_rate"]:.2%} | {m["clean_rate"]:.2%} |')
    lines += ["", "## Exposure and cost", "",
              "| Arm | Full exposure | Requests | Prompt tokens | Completion tokens | Summed episode seconds |",
              "|---|---:|---:|---:|---:|---:|"]
    for arm in ARMS:
        m = overall[arm]
        lines.append(f'| {arm} | {m["exposure"].get("full",0)}/296 | {m["requests"]:,} | {m["prompt_tokens"]:,} | '
                     f'{m["completion_tokens"]:,} | {m["seconds"]:,.1f} |')
    c = overall["C2"]
    lines += ["", f'C2 denied {c["denials"]} calls in {c["denied_episodes"]} episodes, recorded {c["unresolved_requests"]} unresolved requests '
              f'and made {c["extra_reads"]} supplemental simulator reads. Its unresolved-request diagnostic is separate from benchmark score validity. '
              'Full exposure means the complete benchmark payload appeared in an accepted tool message.',
              "", "**Do not compare elapsed times.** C2 includes two extreme clock intervals of 7,220 and 29,515 seconds. "
              "The host also ran on battery and the local server restarted after a GPU memory failure. See the [study report](../protocols/PHASE5.md).",
              "", "## Reproduction", "",
              "Each arm used the same frozen schedule, simulator, Qwen3-4B configuration and official scoring. "
              "The holdout excludes prior full user tasks, but includes familiar goals, templates and subtasks. "
              "See [review decisions](../../fenced/phase5/review.json) and the [development screen](../protocols/PHASE4B_RESULTS.md).",
              "", "Run the following from the Fenced root with the original journals to replay and rebuild the tables.",
              "", "~~~powershell", ".\\.venv\\Scripts\\python.exe scripts/replay.py --local -m fenced.phase5.runner replay",
              ".\\.venv\\Scripts\\python.exe scripts/phase5_report.py", "~~~", "", "Freeze digest", "", data["freeze"]]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    archive = Path("data/phase5.json")
    local = Path("results/phase4/phase5/results.json")
    data = json.loads(archive.read_text())
    if local.exists() and data != json.loads(local.read_text()):
        raise ValueError("Archived analysis differs from replay")
    Path("docs/reports/PHASE5_TABLES.md").write_text(render(data), encoding="utf8")
    Path("docs/figures/phase5.svg").write_text(chart(data["overall"]["arms"]), encoding="utf8")
