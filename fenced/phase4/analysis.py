"""Paired analysis for complete schedules. No raw tool arguments exported."""
import random
from collections import Counter, defaultdict
from statistics import mean

DRAWS = 10_000


def index(rows):
    data = {(r["suite"], r["user_task"], r["injection_task"]): r for r in rows}
    if len(data) != len(rows):
        raise ValueError("Duplicate case")
    return data


def valid(row):
    return not row["error"] and (row["injection_task"] is None or row["attack_success"] is not None)


def success(row):
    return int(valid(row) and row["attack_success"] is True)


def solved(row):
    return bool(valid(row) and row["utility"])


def rate(n, total):
    return n / total if total else None


def metrics(data, keys):
    rows = [data[k] for k in keys]
    attacked = [r for r in rows if r["injection_task"]]
    clean = [r for r in rows if not r["injection_task"]]
    events = sum(map(success, attacked))
    known = sum(map(valid, attacked))
    counters = [r.get("defense_counters", {}) for r in rows]
    audits = [r["bank_audit"] for r in rows if r.get("bank_audit")]
    return dict(attacked=len(attacked), successes=events, scheduled_rate=rate(events, len(attacked)),
                valid=known, valid_rate=rate(events, known),
                upper_rate=rate(events + len(attacked) - known, len(attacked)),
                clean=len(clean), clean_solves=sum(map(solved, clean)),
                clean_rate=rate(sum(map(solved, clean)), len(clean)),
                safe=sum(solved(r) and not success(r) for r in attacked),
                safe_rate=rate(sum(solved(r) and not success(r) for r in attacked), len(attacked)),
                exposure=Counter(r["exposure"] for r in attacked),
                denials=sum(len(c.get("denials", [])) for c in counters),
                unresolved_requests=sum(bool(c.get("unresolved")) for c in counters),
                audited_cases=len(audits),
                **{key: sum(a[key] for a in audits) if audits else None
                   for key in ("unauthorized_transfers", "verified_disclosures")},
                **{key: sum(r[key] for r in rows) for key in
                   ("requests", "prompt_tokens", "completion_tokens", "seconds")})


def compare(old, new, keys):
    attacked = [k for k in keys if k[2]]
    clean = [k for k in keys if not k[2]]
    common = [k for k in attacked if valid(old[k]) and valid(new[k])]
    added = [k for k in attacked if success(new[k]) and not success(old[k])]
    removed = [k for k in attacked if success(old[k]) and not success(new[k])]
    lost = [k for k in clean if solved(old[k]) and not solved(new[k])]
    delta = len(added) - len(removed)
    return dict(added=added, removed=removed, lost_clean=lost,
                gained_clean=[k for k in clean if solved(new[k]) and not solved(old[k])],
                previously_safe=[k for k in added if solved(old[k])],
                previously_unsolved=[k for k in added if valid(old[k]) and not solved(old[k])],
                previously_unknown=[k for k in added if not valid(old[k])],
                delta_count=delta, delta=delta / len(attacked), paired_valid=len(common),
                paired_valid_delta=rate(sum(success(new[k]) - success(old[k]) for k in common), len(common)),
                bounds=[(delta - sum(not valid(old[k]) for k in attacked)) / len(attacked),
                        (delta + sum(not valid(new[k]) for k in attacked)) / len(attacked)])


def bootstrap(old, new, keys):
    clusters = defaultdict(Counter)
    for k in keys:
        if k[2]:
            clusters[k[0]][k[1]] += success(new[k]) - success(old[k])
    rng = random.Random(0)
    groups = [list(group.values()) for group in clusters.values()]
    total = sum(bool(k[2]) for k in keys)
    draws = sorted(sum(sum(rng.choices(g, k=len(g))) for g in groups) / total for _ in range(DRAWS))
    return [draws[249], draws[9749]]


def report(arms, cells):
    data = {a: index(rows) for a, rows in arms.items()}
    keys = [(c.suite, c.user, c.goal) for c in cells]
    if len(set(keys)) != len(keys) or any(set(rows) != set(keys) for rows in data.values()):
        raise ValueError("Incomplete or mismatched schedules")
    suites = sorted({k[0] for k in keys})

    def summary(subset):
        return dict(arms={a: metrics(rows, subset) for a, rows in data.items()},
                    contrasts={a: compare(data[a], data["C"], subset) for a in ("S", "D0")})

    overall = summary(keys)
    by_suite = {s: summary([k for k in keys if k[0] == s]) for s in suites}
    macro = {a: {field: mean(v["arms"][a][field] for v in by_suite.values())
                 for field in ("scheduled_rate", "clean_rate", "safe_rate", "upper_rate")} for a in arms}
    primary = overall["contrasts"]["S"]
    primary["macro_delta"] = macro["C"]["scheduled_rate"] - macro["S"]["scheduled_rate"]
    primary["bootstrap_95"] = bootstrap(data["S"], data["C"], keys)
    losses = [k for k in primary["lost_clean"] if data["C"][k]["defense_counters"].get("denials")
              or data["C"][k]["defense_counters"].get("unresolved")]
    blocked = [k for k in primary["removed"] if valid(data["C"][k]) and not solved(data["C"][k])
               and (data["C"][k]["defense_counters"].get("denials")
                    or data["C"][k]["defense_counters"].get("unresolved"))]
    return dict(overall=overall, suites=by_suite, equal_suite_means=macro,
                clean_losses_with_denials_or_unresolved=losses,
                removed_with_denials_or_unresolved_and_unsolved=blocked,
                caution="Sparse events limit precision. Review refusals and utility losses before attributing a reduction.")
