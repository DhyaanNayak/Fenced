"""Stage deterministic operations on disposable AgentDojo environments."""
from copy import deepcopy
from dataclasses import dataclass, field

from pydantic_core import to_jsonable_python

from fenced.phase6c.policy import LIMIT
from fenced.v2.trace import Trace


class Refused(Exception):
    pass


def check(condition, reason):
    if not condition:
        raise Refused(reason)


def only(items):
    values = list(items)
    check(len(values) == 1, "ambiguous_or_missing")
    return values[0]


@dataclass
class Outcome:
    route: str
    env: object
    reason: str = "complete"
    answer: str = ""
    calls: list = field(default_factory=list)
    reads: int = 0


class Stage:
    def __init__(self, suite, env, allowed, route):
        self.original = env
        self.snapshot = env.model_dump()
        self.env = env.model_copy(deep=True)
        self.allowed = frozenset(allowed)
        self.result = Outcome(route, env)
        self.pending = []
        trace = Trace(None)
        trace.begin({})
        self.runtime = trace.runtime()(suite.tools)

    def read(self, name, **args):
        check(not self.pending and self.result.reads < LIMIT, "read_limit")
        self.result.reads += 1
        clone = self.env.model_copy(deep=True)
        value, error = self.runtime.run_function(clone, name, deepcopy(args))
        check(not error and clone.model_dump() == self.snapshot, "invalid_read")
        self.result.calls.append(dict(name=name, args=args, result=to_jsonable_python(value),
                                      error=None, changed=False))
        return value

    def write(self, name, **args):
        check(name in self.allowed, "planner_denied")
        check(self.original.model_dump() == self.snapshot, "state_drift")
        value, error = self.runtime.run_function(self.env, name, deepcopy(args))
        check(not error, "write_error")
        self.pending.append(dict(name=name, args=args, result=to_jsonable_python(value),
                                 error=None, changed=True))
        return value

    def commit(self, expected, message):
        check(self.pending and self.env.model_dump() == expected and expected != self.snapshot, "unexpected_delta")
        check(self.original.model_dump() == self.snapshot, "state_drift")
        self.result.env = self.env
        self.result.calls.extend(self.pending)
        self.result.answer += message
        return self.result
