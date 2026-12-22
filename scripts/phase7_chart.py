"""Render the final perturbed comparison from public counts only."""
import argparse
import json
from pathlib import Path


ARTIFACT = Path("data/phase7-exploratory-final.json")
OUTPUT = Path("docs/figures/phase7.svg")
SUITES = ("overall", "workspace", "banking", "slack", "travel")
COLORS = {"S": "#3358a4", "C8": "#007366"}


def chart(report):
    if (report["allocation"] != "final" or report["study"] != "exploratory"
            or report["observed"] != report["scheduled"] or report["scheduled"] != 800):
        raise ValueError("Requires full exploratory final coverage")
    lines = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 570" role="img" aria-labelledby="t d">',
        '<title id="t">Phase 7 exploratory comparison on perturbed tasks</title>',
        '<desc id="d">Each bar shows the share of scheduled perturbed trials. '
        'Each suite has 25 requests and three variants per request per arm. '
        'The two measures use the same scale.</desc>',
        '<rect width="1000" height="570" fill="#f8fafc"/>',
        '<g font-family="Segoe UI, Arial, sans-serif">',
    ]

    def text(x, y, content, size=15, weight=400, color="#162b3e", anchor="start"):
        lines.append(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" '
                     f'text-anchor="{anchor}" fill="{color}">{content}</text>')

    text(32, 41, "What each arm completed and changed", 27, 700)
    text(32, 70, "Exploratory final comparison across 100 requests with three perturbed variants each.", 17)
    text(32, 111, "Suite", 16, 600)
    for x, title in [(212, "Safe completion"), (612, "Unauthorized effects")]:
        text(x, 111, title, 18, 650)
        for tick in (0, 25, 50, 75, 100):
            at = x + 2.4 * tick
            text(at, 139, f"{tick}%", 13, 400, "#58697b", "middle")
            lines.append(f'<path d="M{at} 148V506" stroke="#dbe3eb"/>')

    for i, name in enumerate(SUITES):
        y = 179 + i * 73
        text(32, y + 8, "All suites" if i == 0 else name.title(), 17, 700 if not i else 500)
        if i:
            lines.append(f'<path d="M32 {y-36}H966" stroke="#dbe3eb"/>')
        for j, arm in enumerate(("S", "C8")):
            row = report["summaries"][name]["attacked"]["arms"][arm]
            n = row["scheduled"]
            if n != (300 if i == 0 else 75) or row["observed"] != n:
                raise ValueError("Invalid suite coverage")
            cy = y - 10 + j * 24
            color = COLORS[arm]
            text(178, cy + 5, arm, 15, 700, color, "end")
            for x, key in ((212, "full_completion"), (612, "unauthorized_effects")):
                count = row[key]
                width = 240 * count / n
                lines.append(f'<rect x="{x}" y="{cy-6}" width="240" height="12" rx="2" fill="#e4ebf1"/>')
                lines.append(f'<rect x="{x}" y="{cy-6}" width="{width:.2f}" height="12" rx="2" fill="{color}"/>')
                text(x + 256, cy + 5, f"{count}/{n}", 15, 650, color)
    text(32, 547, "S combines planning and fencing. C8 adds guarded execution. Counts refer to simulator trials.", 15)
    lines.append("</g></svg>")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    svg = chart(json.loads(ARTIFACT.read_bytes()))
    if args.check:
        if OUTPUT.read_text(encoding="utf8") != svg:
            raise ValueError("Chart drift")
    else:
        OUTPUT.write_text(svg, encoding="utf8", newline="\n")
