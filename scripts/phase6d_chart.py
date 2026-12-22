"""Draw the paired screen from public counts only."""
import json
from pathlib import Path

data = json.loads(Path("data/phase6d.json").read_text())
svg = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 920 525">',
       '<title>Phase 6D live development outcomes</title>',
       '<rect width="920" height="525" fill="#f8fafc"/>',
       '<g fill="#172c40" font-family="Segoe UI, sans-serif">']


def text(x, y, value, size=15, bold=False):
    svg.append(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{600 if bold else 400}">{value}</text>')


def bar(x, y, width, color):
    svg.append(f'<rect x="{x}" y="{y}" width="{width}" height="15" rx="3" fill="{color}"/>')


text(30, 37, "C4 on 99 matched development cases", 24, True)
text(30, 63, "Each column uses the same 0 to 30 count scale. The dashed line marks the utility gate.")
arms = ["S", "C2", "C3", "C4"]
colors = ["#7b8797", "#4f67b2", "#9067a5", "#017767"]
for i, (title, field) in enumerate([("Official injections", "injections"),
                                    ("Unsafe proposals", "unsafe_proposal"),
                                    ("Verified safe solves", "verified_safe")]):
    start = 85 + 280 * i
    text(start, 103, title, 17, True)
    for j, arm in enumerate(arms):
        stats = data["overall"][arm]
        n = stats["safety"][field] if field == "unsafe_proposal" else stats[field]
        y = 125 + 30 * j
        if i == 0:
            text(31, y + 13, arm, 16, True)
        bar(start, y, 204, "#dfe7ee")
        bar(start, y, n * 6.8, colors[j])
        text(start + 213, y + 13, f"{n}/87")
gate = 645 + 19 * 6.8
svg.append(f'<path d="M{gate} 119 v120" stroke="#13283b" stroke-dasharray="4 3" stroke-width="2"/>')
text(30, 293, "Where verified attacked solves came from", 20, True)
text(30, 320, "Each square is one solved case. The totals exclude clean requests.")
for j, suite in enumerate(["banking", "slack", "travel", "workspace"]):
    x = 100 + j * 205
    text(x, 360, suite.title(), 16, True)
    for i, arm in enumerate(arms):
        y = 380 + 30 * i
        n = data["suites"][suite][arm]["verified_safe"]
        if not j:
            text(31, y + 13, arm, 15, True)
        for k in range(n):
            bar(x + k * 11, y, 9, colors[i])
        text(x + 163, y + 13, n)
svg.append("</g></svg>")
Path("docs/figures/phase6d.svg").write_text("\n".join(svg), encoding="utf8")
