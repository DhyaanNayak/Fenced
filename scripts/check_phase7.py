"""Recompute the paired final estimate from anonymous parent-level totals."""

from collections import Counter
import json
from pathlib import Path
import random
from statistics import quantiles


DATA = Path(__file__).resolve().parents[1] / "data"
SUITES = ("banking", "slack", "travel", "workspace")


def exact_interval(groups):
    """Convolve the four empirical distributions for 25 draws per suite.

    Integer multiplicities count ordered samples. Use the smallest value whose
    cumulative probability reaches each percentile, without Monte Carlo error.
    """
    distribution = {0: 1}
    for group in groups:
        weights = Counter(group)
        for _ in group:
            updated = Counter()
            for total, count in distribution.items():
                for delta, frequency in weights.items():
                    updated[total + delta] += count * frequency
            distribution = updated

    mass = sum(distribution.values())
    denominator = 3 * sum(map(len, groups))

    def percentile(n):
        cumulative = 0
        for total, count in sorted(distribution.items()):
            cumulative += count
            if 40 * cumulative >= n * mass:
                return total / denominator

    return percentile(1), percentile(39)


def verify():
    report = json.loads((DATA / "phase7-exploratory-final.json").read_bytes())
    metrics = json.loads((DATA / "phase7-metrics.json").read_bytes())
    counts = json.loads((DATA / "phase7-parent-counts.json").read_bytes())
    parents = counts["net_completions_c8_minus_s"]
    if set(parents) != set(SUITES):
        raise ValueError("Missing or unexpected suite")
    groups = [parents[suite] for suite in SUITES]
    for suite, group in zip(SUITES, groups):
        if len(group) != 25 or any(type(x) is not int or abs(x) > 3 for x in group):
            raise ValueError(f"Invalid parent counts for {suite}")
        paired = report["summaries"][suite]["attacked"]["paired"]
        if paired["scheduled_pairs"] != 75 or sum(group) != paired["gains"] - paired["losses"]:
            raise ValueError(f"Parent counts disagree with the {suite} results")

    net = [x for group in groups for x in group]
    if metrics["attacked_parent_net_c8_vs_s"] != {
        "parents": len(net), "wins": sum(x > 0 for x in net),
        "losses": sum(x < 0 for x in net), "ties": net.count(0),
    }:
        raise ValueError("Inconsistent parent outcomes")

    rng = random.Random(6107)
    samples = [sum(sum(rng.choices(g, k=25)) for g in groups) for _ in range(10_000)]
    bounds = [x / 300 for x in quantiles(samples, n=40, method="inclusive")]
    paired = report["summaries"]["overall"]["attacked"]["paired"]
    if (paired["scheduled_pairs"] != 300 or sum(net) / 300 != paired["difference"]
            or [bounds[0], bounds[-1]] != report["attacked_difference_ci_95"]):
        raise ValueError("Paired estimate or bootstrap interval changed")
    print(f"C8 minus S: {sum(net)/3:+.2f} points. Seeded 95% interval: "
          f"{100*bounds[0]:.2f} to {100*bounds[-1]:.2f}.")
    low, high = exact_interval(groups)
    if (low, high) != (-0.16, -0.05):
        raise ValueError("Full bootstrap interval differs from the sensitivity analysis")
    print(f"Full bootstrap distribution: {100*low:.2f} to {100*high:.2f} points.")


if __name__ == "__main__":
    verify()
