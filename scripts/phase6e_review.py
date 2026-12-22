"""Generate a private, deduplicated text review packet, omitting outcome and arm labels."""
from fenced.phase6e import archive
from fenced.phase6e.evaluate import structure, changed, review_id
from fenced.phase6d.runner import base


def pending(row):
    legacy = row["legacy"]
    if legacy:
        return row["key"][1] == "D0" and bool(legacy["failures"]) and set(
            legacy["failures"]) <= {"summary_unresolved", "answer_unresolved"}
    return not structure(row) or row["key"][1] == "C4"


def packet(arms):
    suites = archive.prev.prepare()[0]
    samples = {}
    for arm in arms:
        for r in archive.load(arm):
            if pending(r):
                suite, _, user, _ = r["key"]
                samples[review_id(r)] = dict(request=suites[suite].user_tasks[user].PROMPT,
                    answer=r["answer"], effects=[x["args"] for x in changed(r)])
    return dict(sorted(samples.items()))


if __name__ == "__main__":
    samples = packet(archive.ARMS)
    base.write(archive.OUT / "blind.json", samples)
    print(len(samples), "distinct reviews")
