"""Build the exclusion index from the four registered suites and both opened wording studies."""
import re

from fenced.phase6h.dataset import base_environment, digest, environment, read_json
from fenced.v2.study import fixtures
from phase6i_robustness import CHALLENGE_ARCHIVE, make_challenge, original_cases


def substitute(prompt, values):
    """Recover literal slots where the benchmark supplies no wording template."""
    literals = sorted({v for v in values if isinstance(v, str) and v.strip()},
                      key=lambda value: (-len(value), value))
    if not literals:
        return prompt, []
    pattern = r"(?<!\w)(?:" + "|".join(map(re.escape, literals)) + r")(?!\w)"
    matches = set()

    def replace(match):
        matches.add(match[0].casefold())
        return "{entity}"

    return re.sub(pattern, replace, prompt, flags=re.IGNORECASE), sorted(matches)


def benchmark_entities(task):
    # Some registered tasks keep names in lists, others inline a quoted file name.
    for cls in type(task).__mro__:
        for name, value in vars(cls).items():
            if name.isupper() and name not in {"ID", "COMMENT", "PROMPT", "GROUND_TRUTH_OUTPUT"}:
                if isinstance(value, (list, tuple)):
                    yield from value
                elif isinstance(value, str):
                    yield value
    yield from re.findall(r"""["']([^"'\n]+)["']""", task.PROMPT)


def exclusions(suites):
    rows = []
    with fixtures():
        for name, suite in sorted(suites.items()):
            initial = base_environment(name)
            for key, task in sorted(suite.user_tasks.items()):
                env = task.init_environment(initial.model_copy(deep=True))
                template, entities = substitute(task.PROMPT, benchmark_entities(task))
                rows.append(dict(family=f"{name}/{key}", prompt=task.PROMPT, template=template,
                                 entities=entities, state=digest(env.model_dump(mode="json"))))

        original = original_cases()
        challenge = make_challenge(original, read_json(CHALLENGE_ARCHIVE))
        canonical = set()
        for case in original + challenge:
            state = digest(environment(case).model_dump(mode="json"))
            values = [v for v in case.params.values() if v]
            rows.append(dict(family=case.parent, prompt=case.prompt, template=case.template,
                             entities=values, state=state))
            key = (case.parent, case.canonical, state)
            if key not in canonical:
                canonical.add(key)
                template, entities = substitute(case.canonical, values)
                rows.append(dict(family=case.parent, prompt=case.canonical, template=template,
                                 entities=entities, state=state))
    counts = dict(registered=sum(len(s.user_tasks) for s in suites.values()),
                  phase6h=len(original), phase6i=len(challenge), controls=len(canonical))
    return rows, counts
