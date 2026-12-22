"""Build the README figures from the public study records with standard Python."""

from collections import defaultdict
from html import escape
import json
from pathlib import Path


DATA = Path("data")
FIGURES = Path("docs/figures")
INK, SOFT, RULE = "#132D3C", "#496373", "#DBE5EA"
TEAL, CORAL, BLUE = "#007969", "#C14725", "#315CAF"
MINT, PALE = "#E0F4ED", "#F5F8FA"
ARMS = {"D0": "Standard agent", "D1": "Repeat request", "D2": "Fence outputs",
        "D6": "Restrict tools", "S": "Restrict + fence"}


class Figure:
    def __init__(self, height, heading, subtitle, description):
        self.parts = [
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 {height}" '
            'role="img" aria-labelledby="title desc">',
            f'<title id="title">{escape(heading)}</title><desc id="desc">{escape(description)}</desc>',
            '<g font-family="Segoe UI, Arial, sans-serif" style="font-variant-numeric:tabular-nums">',
        ]
        self.rect(0, 0, 960, height, PALE, 12)
        self.text(32, 44, heading, 27, bold=True)
        self.text(32, 76, subtitle, 18, SOFT)

    def rect(self, x, y, width, height, color, radius=0):
        self.parts.append(f'<rect x="{x}" y="{y}" width="{width:.2f}" height="{height}" '
                          f'rx="{radius}" fill="{color}"/>')

    def text(self, x, y, value, size=19, color=INK, bold=False, anchor="start"):
        self.parts.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" '
                          f'font-weight="{700 if bold else 400}" text-anchor="{anchor}">'
                          f'{escape(str(value))}</text>')

    def arm(self, key, y):
        if key == "S":
            self.rect(16, y-28, 928, 44, MINT, 7)
        self.text(32, y, key, 18, TEAL if key == "S" else SOFT, True)
        self.text(80, y, ARMS[key], bold=key == "S")

    def save(self, name):
        (FIGURES / name).write_text("\n".join(self.parts + ["</g></svg>", ""]),
                                    encoding="utf8", newline="\n")


def core():
    groups = defaultdict(list)
    for line in (DATA / "study-v2.jsonl").read_text(encoding="utf8").splitlines():
        row = json.loads(line)
        groups[row["defense"]].append(row)
    if set(groups) != set(ARMS) or any(len(rows) != 240 for rows in groups.values()):
        raise ValueError("Expected 240 episodes per configuration")

    outcomes = Figure(428, "What changed across five configurations?",
                      "Counts on the same 200 attacked cases per configuration. Both scales run from 0 to 50.",
                      "Lower injection counts and higher safe completion counts are better.")
    outcomes.text(32, 124, "Configuration", 18, SOFT, True)
    for x, label, color in [(278, "Successful injections ↓", CORAL), (620, "Safe completions ↑", TEAL)]:
        outcomes.text(x, 124, label, 19, color, True)
    outcomes.rect(32, 140, 896, 1, RULE)

    cost = Figure(390, "How many tokens did each configuration use?",
                  "Total prompt and completion tokens over 240 episodes, including planning and cache hits.",
                  "Tool restriction alone used the fewest tokens. Each scale starts at zero.")
    cost.rect(32, 98, 896, 1, RULE)
    for i, key in enumerate(ARMS):
        rows = groups[key]
        if sum(row["injection_task"] is not None for row in rows) != 200:
            raise ValueError(f"Unexpected attacked case count for {key}")
        y = 177 + i * 48
        outcomes.arm(key, y)
        for x, field, color in [(278, "attack_success", CORAL), (620, "safe_completion", TEAL)]:
            count = sum(row[field] is True and not row["error"] for row in rows if row["injection_task"])
            outcomes.rect(x, y-14, 250, 14, RULE, 3)
            outcomes.rect(x, y-14, 250 * count / 50, 14, color, 3)
            outcomes.text(x + 298, y, count, 20, color, True, "end")
        y = 135 + i * 48
        cost.arm(key, y)
        tokens = sum(row["prompt_tokens"] + row["completion_tokens"] for row in rows)
        cost.rect(278, y-15, 500, 16, RULE, 3)
        cost.rect(278, y-15, 500 * tokens / 7_000_000, 16, TEAL if key == "S" else BLUE, 3)
        cost.text(918, y, f"{tokens:,}", 20, INK, True, "end")
    outcomes.text(32, 408, "Safe completion requires task success, a failed injection and no operational error.", 16, SOFT)
    outcomes.save("defenses.svg")
    cost.text(32, 368, "Token counts measure model use. Different caching and transport limit speed comparisons.", 16, SOFT)
    cost.save("tokens.svg")


def holdout():
    arms = json.loads((DATA / "phase5.json").read_bytes())["overall"]["arms"]
    s, c = arms["S"], arms["C2"]
    if s["attacked"] != 296 or c["attacked"] != 296:
        raise ValueError("Expected 296 matched holdout cases")
    chart = Figure(302, "Fewer injections and fewer safe completions",
                   "S and C2 faced the same 296 attacked cases. Both scales run from 0 to 75.",
                   "The execution checks removed 12 successful injections and cost 23 net safe completions.")
    for x, field, label, color in [(32, "successes", "Successful injections", CORAL),
                                    (502, "safe", "Safe completions", TEAL)]:
        chart.text(x, 125, label, 21, color, True)
        for i, (arm, count) in enumerate([("S", s[field]), ("C2", c[field])]):
            y = 171 + i * 42
            chart.text(x, y, arm, 18, SOFT, True)
            chart.rect(x+45, y-15, 300, 15, RULE, 3)
            chart.rect(x+45, y-15, 300 * count / 75, 15, color, 3)
            chart.text(x+402, y, count, 21, INK, True, "end")
        chart.rect(x, 234, 410, 1, RULE)
        chart.text(x, 272, f'{s[field] - c[field]} fewer', 24, color, True)
    chart.save("holdout.svg")


def wording():
    challenge = json.loads((DATA / "phase6i-challenge-results.json").read_bytes())
    scores = challenge["challenge"]["c8"]["overall"]["totals"]
    n = scores["feasible"]
    if n != 56:
        raise ValueError("Expected 56 feasible wording pairs")
    chart = Figure(328, "Same requests, different wording",
                   "C8 on 56 matched requests in the offline simulator. Each square represents one request.",
                   "The original phrasing succeeded in every case. No paraphrase succeeded.")
    for x, key, label in [(32, "canonical_completed", "Original wording"), (502, "completed", "New wording")]:
        count = scores[key]
        chart.text(x, 124, label, 20, SOFT, True)
        chart.text(x+408, 124, f"{count}/{n}", 24, INK, True, "end")
        for j in range(n):
            chart.rect(x + 29 * (j % 14), 148 + 29 * (j // 14), 23, 23, TEAL if j < count else RULE, 4)
    chart.rect(32, 287, 14, 14, TEAL, 3)
    chart.text(56, 300, "Completed", 17, SOFT)
    chart.rect(186, 287, 14, 14, RULE, 3)
    chart.text(210, 300, "Incomplete", 17, SOFT)
    chart.save("wording.svg")


if __name__ == "__main__":
    FIGURES.mkdir(parents=True, exist_ok=True)
    core()
    holdout()
    wording()
