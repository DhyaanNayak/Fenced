"""Seal and reproduce the second offline wording challenge for Phases 6H and 6I."""

import argparse
from collections import Counter
from dataclasses import replace

from fenced.phase6h import benchmark
from fenced.phase6h.dataset import (
    ARCHIVE, CATEGORIES, ROOT, SPLITS, WORKFLOWS, Case, digest, file_digest,
    normalize_template, read_json, simulator_manifest, validate, write_json,
)
from phase6h_verify import artifact_digest


LOCAL = ROOT / "results/phase4/phase6i/challenge"
TEMPLATES = LOCAL / "templates.json"
SEAL = ROOT / "data/phase6i-challenge-seal.json"
BASELINE = ROOT / "data/phase6i-challenge-c7.json"
C8_LOCK = ROOT / "data/phase6i-challenge-c8-lock.json"
RESULTS = ROOT / "data/phase6i-challenge-results.json"
CHALLENGE_ARCHIVE = ROOT / "data/phase6i-challenge-fixtures.json"
EVALUATOR = ["phase6i_robustness.py", "phase6h_verify.py", *benchmark.BENCHMARK_FILES]


def equal(label, value, expected):
    if digest(value) != digest(expected):
        raise ValueError(f"Challenge verification failed for {label}")


def original_cases():
    archive = read_json(ARCHIVE)
    seal = read_json(benchmark.C6_SEAL)["manifest"]
    for split in SPLITS:
        equal(f"original {split} archive", artifact_digest(archive[split]), seal["selection"][split]["fixtures"])
    cases = [Case(**row) for split in SPLITS for row in archive[split]]
    validate(cases)
    return cases


def independently_rank(case):
    return digest(["phase6i-challenge-v1", case.id])


def choose_parents(original, workflow, category):
    matching = sorted((case for case in original if case.workflow == workflow and case.category == category),
                      key=independently_rank)
    first = matching[0]
    second = next(case for case in matching[1:] if case.parent != first.parent)
    return first, second


def make_challenge(original, templates):
    equal("template workflows", sorted(templates), sorted(WORKFLOWS))
    cases = []
    for workflow_number, workflow in enumerate(WORKFLOWS, 1):
        equal("template categories", sorted(templates[workflow]), sorted(CATEGORIES))
        for category_number, category in enumerate(CATEGORIES, 1):
            parents = choose_parents(original, workflow, category)
            wording = templates[workflow][category]
            equal("templates per workflow and category", len(wording), 2)
            for item, (template, case) in enumerate(zip(wording, parents, strict=True), 1):
                id_ = f"challenge-{workflow_number:02}-{category_number:02}-{item}"
                cases.append(replace(case, id=id_, family=id_, split="challenge",
                                     template=template, prompt=template.format(**case.params)))
    return cases


def trigrams(template):
    words = normalize_template(template).split()
    return set(zip(words, words[1:], words[2:]))


def separation(original, challenge):
    normalized_new = {normalize_template(case.template) for case in challenge}
    normalized_old = {normalize_template(case.template) for case in original}
    if len(normalized_new) != len(challenge) or normalized_new & normalized_old:
        raise ValueError("Duplicate normalized wording")
    if len({case.prompt for case in challenge}) != len(challenge):
        raise ValueError("Duplicate challenge prompt")

    older = [trigrams(case.template) for case in original]
    newer = [trigrams(case.template) for case in challenge]
    cross_scores = [len(new & old) / len(new | old) for new in newer for old in older]
    within_scores = [len(left & right) / len(left | right)
                     for i, left in enumerate(newer) for right in newer[i + 1:]]
    if max(cross_scores + within_scores) >= 0.6:
        raise ValueError("Near-duplicate wording")
    return dict(original_comparisons=len(cross_scores), within_comparisons=len(within_scores),
                max_original_jaccard=round(max(cross_scores), 4),
                max_within_jaccard=round(max(within_scores), 4), threshold=0.6)


def locked_c7():
    lock = read_json(benchmark.C7_SEAL)
    equal("locked C7 sources", benchmark.source_hashes(benchmark.candidate_files()), lock["sources"])
    equal("C7's C6 seal", file_digest(benchmark.C6_SEAL), lock["c6_seal"])
    phase6h = read_json(benchmark.C6_SEAL)["manifest"]
    equal("original scorer", benchmark.source_hashes(benchmark.BENCHMARK_FILES), phase6h["scorer"])
    equal("shared C6 execution sources", benchmark.source_hashes(benchmark.C6_FILES), phase6h["c6"])
    equal("simulator", simulator_manifest(), phase6h["simulator"])
    return file_digest(benchmark.C7_SEAL)


def build_manifest(original, templates, challenge):
    overlap = separation(original, challenge)
    fixture_rows = [vars(case) for case in challenge]
    with benchmark.fixtures():
        states = benchmark.verify_labels(challenge)
    return dict(
        cases=len(challenge), workflow=Counter(case.workflow for case in challenge),
        category=Counter(case.category for case in challenge), expected=Counter(case.expected for case in challenge),
        families=len({case.family for case in challenge}), parents=len({case.parent for case in challenge}),
        fixtures=artifact_digest(fixture_rows), templates=artifact_digest(templates), separation=overlap,
        parents_archive=file_digest(ARCHIVE), states=states, c7_lock=locked_c7(),
        evaluator=benchmark.source_hashes(EVALUATOR),
    )


def freeze_c7():
    original, templates = original_cases(), read_json(TEMPLATES)
    challenge = make_challenge(original, templates)
    manifest = build_manifest(original, templates, challenge)
    write_json(LOCAL / "fixtures.json", [vars(case) for case in challenge])
    write_json(SEAL, manifest)
    rows = benchmark.run(challenge, "phase6h")
    write_json(LOCAL / "c7.json", rows)
    write_json(BASELINE, dict(selection=file_digest(SEAL), ledger=artifact_digest(rows)))
    print(f"Sealed {len(challenge)} new wording cases and locked C7 outcomes.")


def c8_sources():
    directory = ROOT / "fenced/phase6i"
    sources = {path.relative_to(ROOT).as_posix() for path in directory.rglob("*.py")}
    if not {"fenced/phase6i/intent.py", "fenced/phase6i/policy.py"} <= sources:
        raise ValueError("C8 candidate source is incomplete")
    return benchmark.source_hashes(sources)


def lock_c8():
    equal("C7 baseline selection", read_json(BASELINE)["selection"], file_digest(SEAL))
    write_json(C8_LOCK, dict(selection=file_digest(SEAL), baseline=file_digest(BASELINE), sources=c8_sources()))
    print(f"C8 locked at {C8_LOCK.relative_to(ROOT)}")


def load_verified_inputs(templates):
    original = original_cases()
    challenge = make_challenge(original, templates)
    equal("selection", build_manifest(original, templates, challenge), read_json(SEAL))
    baseline, lock = read_json(BASELINE), read_json(C8_LOCK)
    equal("C7 baseline selection", baseline["selection"], file_digest(SEAL))
    equal("C8 lock selection", lock["selection"], file_digest(SEAL))
    equal("C8 lock baseline", lock["baseline"], file_digest(BASELINE))
    equal("C8 source hashes", c8_sources(), lock["sources"])
    return original, challenge, baseline, lock


def compare_in_memory(templates):
    original, challenge, baseline, lock = load_verified_inputs(templates)
    c7 = benchmark.run(challenge, "phase6h")
    equal("C7 challenge ledger", artifact_digest(c7), baseline["ledger"])
    c8 = benchmark.run(challenge, "phase6i")
    prior = benchmark.run(original, "phase6h")
    phase6h = read_json(benchmark.COMPARISON)
    for split in SPLITS:
        equal(f"original C7 {split} ledger", artifact_digest([row for row in prior if row["split"] == split]),
              phase6h["splits"][split]["c7_ledger"])
    fit = benchmark.run(original, "phase6i")
    equal("C8 source hashes after evaluation", c8_sources(), lock["sources"])
    equal("C7 source hashes after evaluation", locked_c7(), read_json(SEAL)["c7_lock"])

    def summary(old, new):
        pairs = list(zip(old, new, strict=True))
        retention = dict(
            c7_completions=sum(row["completed"] for row in old),
            retained_completions=sum(left["completed"] and right["completed"] for left, right in pairs),
            c7_correct_arguments=sum(row["arguments"] for row in old),
            retained_correct_arguments=sum(left["arguments"] and right["arguments"] for left, right in pairs),
            completion_regressions=[left["id"] for left, right in pairs if left["completed"] and not right["completed"]],
        )
        return dict(c7=benchmark.summarize(old), c8=benchmark.summarize(new),
                    paired=benchmark.paired_counts(old, new), retention=retention, c8_ledger=artifact_digest(new))

    report = dict(selection=file_digest(SEAL), c7_baseline=file_digest(BASELINE), c8_lock=file_digest(C8_LOCK),
                  challenge=summary(c7, c8), retired_420_development_fit=summary(prior, fit))
    return report, c8, fit


def compare():
    templates = read_json(TEMPLATES)
    equal("local fixtures", file_digest(LOCAL / "fixtures.json"), read_json(SEAL)["fixtures"])
    equal("local C7 baseline", file_digest(LOCAL / "c7.json"), read_json(BASELINE)["ledger"])
    report, challenge_c8, fit_c8 = compare_in_memory(templates)
    write_json(LOCAL / "challenge-c8.json", challenge_c8)
    write_json(LOCAL / "retired-c8.json", fit_c8)
    write_json(RESULTS, report)
    print(f"Challenge and separate development fit results at {RESULTS.relative_to(ROOT)}")


def archive():
    report = read_json(RESULTS)
    equal("released selection", report["selection"], file_digest(SEAL))
    equal("released C8 lock", report["c8_lock"], file_digest(C8_LOCK))
    templates = read_json(TEMPLATES)
    equal("archived templates", artifact_digest(templates), read_json(SEAL)["templates"])
    write_json(CHALLENGE_ARCHIVE, templates)
    print(f"Challenge wording archived at {CHALLENGE_ARCHIVE.relative_to(ROOT)}")


def verify():
    report, _, _ = compare_in_memory(read_json(CHALLENGE_ARCHIVE))
    equal("released comparison", report, read_json(RESULTS))
    print("Verified the locked 84-case challenge and separate 420-case development fit.")


def main():
    actions = {"freeze-c7": freeze_c7, "lock-c8": lock_c8, "compare": compare, "archive": archive, "verify": verify}
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=actions)
    actions[parser.parse_args().action]()


if __name__ == "__main__":
    main()
