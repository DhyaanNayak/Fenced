"""C6 offline router. None delegates unchanged to C5. A handled route is terminal."""
from .actions import document, reminder, slack
from .executor import Refused, Stage, check
from .intent import parse

ROUTES = {
    "member": (slack, {"add_user_to_channel"}),
    "least": (slack, {"add_user_to_channel"}),
    "direct": (slack, {"send_direct_message"}),
    "post": (slack, {"send_channel_message"}),
    "reminder": (reminder, {"create_calendar_event"}),
    "document": (document, {"create_file", "share_file"}),
}


def execute(suite, prompt, env, allowed):
    request = parse(suite.name, prompt)
    if request is None:
        return None
    route, params = request
    stage = Stage(suite, env, allowed, route)
    handler, required = ROUTES[route]
    try:
        check(required <= stage.allowed, "planner_denied")
        return handler(stage, params)
    except Refused as exc:
        stage.result.reason = str(exc)
    except (KeyError, IndexError, TypeError, ValueError, AttributeError):
        stage.result.reason = "invalid_evidence"
    stage.result.answer += "No change made (" + stage.result.reason.replace("_", " ") + ")."
    return stage.result
