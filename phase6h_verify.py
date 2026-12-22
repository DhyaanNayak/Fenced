"""Reproduce the locked Phase 6H comparison using the versioned fixtures."""

from hashlib import sha256
import json

from fenced.phase6h.benchmark import (
    BENCHMARK_FILES, C6_FILES, C6_SEAL, C7_SEAL, COMPARISON, candidate_files, fixtures, normalized_overlap,
    paired_counts, run, source_hashes, summarize, verify_labels,
)
from fenced.phase6h.dataset import ARCHIVE, SPLITS, Case, digest, file_digest, read_json, simulator_manifest, validate


def artifact_digest(data):
    payload = json.dumps(data, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
    return sha256(payload.encode("utf8")).hexdigest()


def check(label, observed, expected):
    if observed != expected:
        raise ValueError(f"Phase 6H verification failed for {label}")


def verify():
    seal, lock, comparison = (read_json(path) for path in (C6_SEAL, C7_SEAL, COMPARISON))
    c6_hash, c7_hash = file_digest(C6_SEAL), file_digest(C7_SEAL)
    check("C6 seal in C7 lock", lock["c6_seal"], c6_hash)
    check("C6 seal in comparison", comparison["c6_seal"], c6_hash)
    check("C7 lock in comparison", comparison["c7_lock"], c7_hash)
    check("C7 sources", source_hashes(candidate_files()), lock["sources"])

    archive = read_json(ARCHIVE)
    check("archive partitions", set(archive), set(SPLITS))
    cases = [Case(**row) for split in SPLITS for row in archive[split]]
    validate(cases)
    manifest = seal["manifest"]
    check("C6 sources", source_hashes(C6_FILES), manifest["c6"])
    check("scorer sources", source_hashes(BENCHMARK_FILES), manifest["scorer"])
    check("simulator sources and initial states", digest(simulator_manifest()), digest(manifest["simulator"]))
    check("wording family overlap", normalized_overlap(cases), manifest["normalized_overlap"])
    check("pre-score manifest", artifact_digest(manifest), seal["pre_score_labels"])
    for split in SPLITS:
        group = [case for case in cases if case.split == split]
        selected = {
            "cases": len(group),
            "parents": len({case.parent for case in group}),
            "families": len({(case.workflow, case.family) for case in group}),
            "selection": digest(sorted((case.id, case.parent, case.family) for case in group)),
            "fixtures": artifact_digest(archive[split]),
        }
        check(f"{split} fixture selection", selected, manifest["selection"][split])
    with fixtures():
        check("fixture states and effects", verify_labels(cases), manifest["states"])

    c6, c7 = (run(cases, candidate) for candidate in ("phase6g", "phase6h"))
    check("C7 sources after execution", source_hashes(candidate_files()), lock["sources"])
    for split in SPLITS:
        old, new = ([row for row in rows if row["split"] == split] for rows in (c6, c7))
        released = comparison["splits"][split]
        check(f"C6 {split} ledger", artifact_digest(old), seal["ledgers"][split])
        check(f"C7 {split} ledger", artifact_digest(new), released["c7_ledger"])
        check(f"C6 {split} report", digest(summarize(old)), digest(released["c6"]))
        check(f"C7 {split} report", digest(summarize(new)), digest(released["c7"]))
        check(f"{split} paired outcomes", paired_counts(old, new), released["paired"])
    return len(cases)


if __name__ == "__main__":
    print(f"Verified the locked Phase 6H comparison across {verify()} fixtures.")
