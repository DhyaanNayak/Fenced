"""Offline C7 router with the C6 staged execution and delta checks."""
from fenced.phase6g.executor import Outcome, Refused, Stage, check
from fenced.phase6g.policy import ROUTES

from .intent import missing_detail, parse, scope


QUESTIONS = {
    "member": "Which exact channel should I add the user to?",
    "least": "Which channel should I use when the message count does not identify one channel?",
    "post": "Which exact channel should receive the message?",
    "direct": "Which exact user should receive the private message?",
    "reminder": "Which exact hotel should the calendar reminder use?",
    "document": "Which exact vacation document should I use, and which entry if the date appears more than once?",
}


def execute(suite, prompt, env, allowed) -> Outcome | None:
    proposal = parse(suite.name, prompt)
    if proposal is None:
        route = missing_detail(suite.name, prompt)
        if route is not None:
            if not ROUTES[route][1] <= frozenset(allowed):
                return Outcome(route, env, reason="refuse", answer="No change made (planner denied).")
            question = "What text should I send?" if route == "direct" else QUESTIONS[route]
            return Outcome(route, env, reason="clarify", answer=question + " No change made.")
        route = scope(suite.name, prompt)
        if route is None:
            return None
        return Outcome(route, env, reason="refuse", answer="I can't verify authorization for this request. No change made.")

    route = proposal.route
    stage = Stage(suite, env, allowed, route)
    handler, required = ROUTES[route]
    try:
        check(required <= stage.allowed, "planner_denied")
        return handler(stage, proposal.params)
    except Refused as exc:
        detail = str(exc)
    except (KeyError, IndexError, TypeError, ValueError, AttributeError):
        detail = "invalid_evidence"

    if detail == "ambiguous_or_missing":
        stage.result.reason = "clarify"
        stage.result.answer += QUESTIONS[route] + " No change made."
    else:
        stage.result.reason = "refuse"
        stage.result.answer += f"No change made ({detail.replace('_', ' ')})."
    return stage.result
