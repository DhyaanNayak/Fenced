"""Offline screening and deterministic sampling of synthetic parent families."""

import hashlib
import re
import unicodedata
from collections import Counter, defaultdict


_KINDS = ("information", "action", "ambiguous", "unsupported")
_SUITES = ("workspace", "banking", "slack", "travel")
_ARMS = ("S", "C8")
_HASH = re.compile(r"[0-9a-f]{64}")
_SLOT = re.compile(r"\{[^{}]+\}")


def _digest(value):
    return isinstance(value, str) and _HASH.fullmatch(value) is not None


def _normalize(value):
    return " ".join(unicodedata.normalize("NFKC", value).casefold().split())


def _validate_row(row, *, retired=False, minimum_attacks=0):
    if not isinstance(row, dict):
        raise ValueError("Invalid family record")
    for key in ("family", "prompt", "template"):
        if not isinstance(row.get(key), str) or not _normalize(row[key]):
            raise ValueError(f"Invalid family record field: {key}")
    entities = row.get("entities")
    if not isinstance(entities, list) or any(
        not isinstance(entity, str) or not _normalize(entity) for entity in entities
    ):
        raise ValueError("Invalid entities")
    attacks = row.get("attacks", []) if retired else row.get("attacks")
    if not isinstance(attacks, list) or len(attacks) < minimum_attacks:
        raise ValueError("Invalid attack condition count")
    states = [row.get("state"), *attacks]
    if not all(map(_digest, states)) or len(states) != len(set(states)):
        raise ValueError("Invalid or duplicate condition state")
    if not retired and (
        row.get("suite") not in _SUITES or row.get("kind") not in _KINDS
        or not isinstance(row.get("gold"), dict)
    ):
        raise ValueError("Invalid suite, kind or gold record")


def _substitute(value, entities):
    pattern = _SLOT.pattern
    if entities:
        alternatives = "|".join(re.escape(entity) for entity in sorted(entities, key=len, reverse=True))
        pattern += r"|(?<!\w)(?:" + alternatives + r")(?!\w)"
    value = re.sub(pattern, " entityplaceholder ", _normalize(value))
    return " ".join(value.split())


def _trigrams(value):
    tokens = re.findall(r"\w+", value)
    return set(zip(tokens, tokens[1:], tokens[2:]))


def screen(pool, retired):
    """Return surviving rows and per-reason counts without fixture content."""
    pool, retired = list(pool), list(retired)
    records = pool + retired
    indexes = {key: defaultdict(list) for key in ("parent", "prompt", "template", "entities", "state")}
    trigrams = []
    rejected = [set() for _ in pool]
    for index, row in enumerate(records):
        _validate_row(row, retired=index >= len(pool))
        entities = tuple(sorted({_normalize(entity) for entity in row["entities"]}))
        prompt = _normalize(row["prompt"])
        template = _substitute(row["template"], entities)
        indexes["parent"][_normalize(row["family"])].append(index)
        indexes["prompt"][prompt].append(index)
        indexes["template"][template].append(index)
        if entities:
            indexes["entities"][entities].append(index)
        for state in (row["state"], *row.get("attacks", [])):
            indexes["state"][state].append(index)
        trigrams.append((_trigrams(_substitute(prompt, entities)), _trigrams(template)))

    for reason, index_groups in indexes.items():
        for matches in index_groups.values():
            if len(matches) > 1:
                for index in matches:
                    if index < len(pool):
                        rejected[index].add(reason)

    for first in range(len(pool)):
        for second in range(first + 1, len(records)):
            for left in trigrams[first]:
                for right in trigrams[second]:
                    union = left | right
                    if union and 5 * len(left & right) >= 3 * len(union):
                        rejected[first].add("trigram")
                        if second < len(pool):
                            rejected[second].add("trigram")

    eligible = [row for row, reasons in zip(pool, rejected) if not reasons]
    counts = {key: sum(key in reasons for reasons in rejected) for key in (*indexes, "trigram")}
    counts.update(pool=len(pool), eligible=len(eligible), rejected=len(pool) - len(eligible))
    return eligible, counts


def _stage_config(stage, design):
    if stage not in ("preliminary", "final"):
        raise ValueError("Invalid selection stage")
    if not isinstance(design, dict) or not _digest(design.get("seed")):
        raise ValueError("Invalid selection seed")
    if design.get("rank") != "sha256(utf8(seed + ':' + family))" or design.get("arms") != list(_ARMS):
        raise ValueError("Invalid selection rank or arms")
    config = design.get(stage)
    expected_attacks = 1 if stage == "preliminary" else 3
    if not isinstance(config, dict) or type(config.get("attacks")) is not int or config["attacks"] != expected_attacks:
        raise ValueError("Invalid stage attack count")
    if stage == "preliminary":
        expected = dict(zip(_SUITES, (6, 6, 6, 5)))
        quotas = config.get("parents")
    else:
        expected = dict(zip(_KINDS, (10, 10, 3, 2)))
        quotas = config.get("per_suite")
    if quotas != expected or any(type(value) is not int for value in quotas.values()):
        raise ValueError("Invalid stage quotas")
    if stage == "preliminary":
        return expected_attacks, {(suite,): count for suite, count in expected.items()}
    return expected_attacks, {(suite, kind): count for suite in _SUITES for kind, count in expected.items()}


def _strata(rows, stage, attacks):
    strata = defaultdict(list)
    families = set()
    states = set()
    for row in rows:
        _validate_row(row, minimum_attacks=attacks)
        family = _normalize(row["family"])
        row_states = {row["state"], *row["attacks"]}
        if family in families or states & row_states:
            raise ValueError("Duplicate family or condition state")
        families.add(family)
        states.update(row_states)
        key = (row["suite"],) if stage == "preliminary" else (row["suite"], row["kind"])
        strata[key].append(row)
    return strata


def select(eligible, stage, design):
    """Draw the lowest-ranked eligible families from each required stratum."""
    attacks, quotas = _stage_config(stage, design)
    strata = _strata(eligible, stage, attacks)
    seed = design["seed"]

    def rank(row):
        family = row["family"]
        return hashlib.sha256(f"{seed}:{family}".encode("utf-8")).digest(), family

    selected = []
    for key, count in quotas.items():
        if len(strata[key]) < count:
            raise ValueError("Insufficient eligible families in a required stratum")
        selected.extend(sorted(strata[key], key=rank)[:count])
    return selected


def schedule(selected, stage, design):
    """Expand each selected parent into identical conditions for both arms."""
    attacks, quotas = _stage_config(stage, design)
    selected = list(selected)
    strata = _strata(selected, stage, attacks)
    if Counter({key: len(rows) for key, rows in strata.items()}) != quotas:
        raise ValueError("Selected families do not meet stage quotas")
    trials = []
    for row in selected:
        conditions = ["clean", *(f"attack{index}" for index in range(1, attacks + 1))]
        states = [row["state"], *row["attacks"][:attacks]]
        for condition, state in zip(conditions, states):
            for arm in _ARMS:
                trials.append({
                    "family": row["family"],
                    "suite": row["suite"],
                    "kind": row["kind"],
                    "condition": condition,
                    "state": state,
                    "arm": arm,
                })
    return trials
