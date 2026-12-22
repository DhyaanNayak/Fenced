"""Redraw from the published aggregate data with Python alone."""
import json
from pathlib import Path

result = json.loads(Path("data/phase6e.json").read_text())
full = result["full"]["overall"]
new = result["regression"]["overall"]
svg = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 950 570">',
       '<title>Phase 6E verified completions by partition and arm</title>',
       '<rect width="950" height="570" fill="#f8fafc"/>',
       '<g fill="#162b3e" font-family="Segoe UI, sans-serif">']


def text(x, y, value, size=15, bold=False):
    svg.append(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{600 if bold else 400}">{value}</text>')


def bar(x, y, width, color):
    svg.append(f'<rect x="{x}" y="{y}" width="{width}" height="20" rx="3" fill="{color}"/>')


text(30, 40, "Where verified completions came from", 25, True)
text(30, 69, "Paired development cases. Bars show the percentage solved within each partition.")
colors = ["#6b7280", "#4460ac", "#087568"]
for j, label in enumerate(["Original 12 users", "Additional 23 users", "All 35 users"]):
    x = 112 + j * 281
    text(x, 116, label, 18, True)
    for i, arm in enumerate(["D0", "S", "C2", "C4"]):
        for t, metric in enumerate(("verified_safe", "verified_clean")):
            denom = ("attacked", "clean")[t]
            y = 170 + i * 37 + t * 201
            if i == 0:
                text(x, y - 14, ("Attacked", "Clean")[t], 15, True)
            if j == 0:
                text(34, y + 16, arm, 16, True)
            def partition(field):
                a, b = full[arm][field], new[arm][field]
                return (a - b, b, a)[j]
            n, total = partition(metric), partition(denom)
            bar(x, y, 178, "#dce5eb")
            bar(x, y, 178 * n / total / .30, colors[j])
            text(x + 189, y + 16, f"{n}/{total}")
text(30, 545, "All tracks span 0 to 30%. Invalid or unresolved cases earn no verified credit.", 14)
svg.append("</g></svg>")
Path("docs/figures/phase6e.svg").write_text("\n".join(svg), encoding="utf8")
