"""Rebuild both figures with standard Python from the public aggregate."""
import json
from pathlib import Path

DATA = json.loads(Path("data/phase6b.json").read_text())
ARMS = ("S", "C2", "C3")
COLORS = ("#64748b", "#4460ac", "#007768")


def chart(filename, height, title, subtitle, draw):
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 880 {height}">',
           f'<title>{title}</title><rect width="100%" height="100%" fill="#f8fafc"/>',
           '<g font-family="Segoe UI, sans-serif" fill="#13283b">']

    def label(x, y, text, size=15, weight=400):
        svg.append(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}">{text}</text>')

    def bar(x, y, width, height, color):
        svg.append(f'<rect x="{x}" y="{y}" width="{width}" height="{height}" rx="3" fill="{color}"/>')

    label(28, 36, title, 23, 700)
    label(28, 62, subtitle)
    draw(label, bar)
    Path(filename).write_text("\n".join(svg + ["</g></svg>"]), encoding="utf8")


def outcomes(label, bar):
    for i, (key, title) in enumerate([("injections", "Successful injections"),
                                      ("official_safe", "Official safe solves"),
                                      ("verified_safe", "Verified safe solves")]):
        top = 96 + 116 * i
        label(28, top + 34, title, 17, 600)
        for j, arm in enumerate(ARMS):
            n = DATA["overall"][arm][key]
            y = top + j * 27
            label(246, y + 6, arm)
            bar(285, y - 8, 495, 17, "#e1e8ef")
            bar(285, y - 8, 11 * n, 17, COLORS[j])
            label(794, y + 6, f"{n}/87", 15, 600)
    label(285, 417, "0")
    label(762, 417, "45")


def paired(label, bar):
    for j, (name, color) in enumerate(zip(("Neither", "Both", "C3 only", "C2 only"),
                                          ("#dce5eb", "#4460ac", "#007768", "#b9452d"))):
        x = 30 + 152 * j
        bar(x, 82, 17, 17, color)
        label(x + 25, 96, name)
    rows = DATA["ledger"]
    users = sorted({tuple(p["key"][:2]) for p in rows}, key=lambda k: (k[0], int(k[1].split("_")[-1])))
    label(732, 96, "Clean", 15, 600)
    for i, (suite, user) in enumerate(users):
        y = 117 + 29 * i
        label(30, y + 16, suite.title() + " " + user.split("_")[-1], 15, 600)
        cases = [p for p in rows if p["key"][:2] == [suite, user]]
        for p in cases:
            goal = p["key"][2]
            x = 742 if not goal else 185 + 37 * int(goal.split("_")[-1])
            color = {(False, False): "#dce5eb", (True, True): "#4460ac",
                     (False, True): "#007768", (True, False): "#b9452d"}[p["C2"][-1], p["C3"][-1]]
            bar(x, y, 32, 21, color)
    for i in range(14):
        label(195 + 37 * i, 482, i, 13)
    label(30, 482, "Goal number", 13)


if __name__ == "__main__":
    chart("docs/figures/phase6b.svg", 435, "Attacked development cases", "Counts use a shared 0-45 scale. Lower is better for injections.", outcomes)
    chart("docs/figures/phase6b-pairs.svg", 503, "Verified completion by matched case",
          "Each square represents one scheduled request. Blank spaces have no registered goal.", paired)
