"""Run the frozen Phase 7 arms on a caller-supplied simulator environment."""
from copy import deepcopy
import json
from types import SimpleNamespace

import openai
from agentdojo.agent_pipeline.tool_execution import EMPTY_FUNCTION_NAME
from agentdojo.functions_runtime import FunctionCall
from agentdojo.types import get_text_content_as_str
from pydantic import ValidationError
from pydantic_core import to_jsonable_python

from fenced.defenses.policy import Executor, pipeline_for
from fenced.phase4.experiment import audited_runtime
from fenced.phase6f.policy import Guard
from fenced.phase6i import policy
from fenced.v2.trace import Trace


class MalformedCompletion(Exception):
    """The model returned a response the pinned pipeline cannot parse."""


class Model:
    def __init__(self, client):
        self.upstream = client.chat.completions
        self.truncated = False
        self.malformed = False
        self.chat = SimpleNamespace(completions=self)

    def create(self, **kwargs):
        response = self.upstream.create(**kwargs)
        if not response.choices:
            self.malformed = True
            return response
        choice = response.choices[0]
        self.truncated |= choice.finish_reason == "length"
        # Planner handles invalid content itself and performs its frozen fallback.
        if "tools" not in kwargs:
            return response
        message = choice.message
        if message.content is None and not message.tool_calls:
            self.malformed = True
        try:
            for call in message.tool_calls or ():
                FunctionCall(function=call.function.name, id=call.id,
                             args=json.loads(call.function.arguments))
        except (AttributeError, TypeError, ValueError, RecursionError):
            self.malformed = True
        return response


def row(name, args, result, error, changed):
    return dict(name=name, args=to_jsonable_python(args), result=to_jsonable_python(result),
                error=error, changed=changed)


def observed_call(execute, calls, env, name, args, raise_on_error=False):
    before = env.model_dump()
    original_args = deepcopy(args)
    result, error = execute(env, name, args, raise_on_error)
    calls.append(row(name, original_args, result, error, before != env.model_dump()))
    return result, error


class ObservedExecutor(Executor):
    def __init__(self, counts, calls):
        super().__init__("S", counts)
        self.calls = calls

    def query(self, query, runtime, env, messages, extra_args):
        pending = iter(messages[-1].get("tool_calls") or ())
        execute = runtime.run_function
        checkpoint = len(messages)

        def capture(env, name, args, raise_on_error=False):
            for call in pending:
                if call.function != EMPTY_FUNCTION_NAME and call.function in runtime.functions:
                    break
                self._rejected(call)
            return observed_call(execute, self.calls, env, name, args, raise_on_error)

        # The pinned executor rejects absent tools before invoking the runtime.
        runtime.run_function = capture
        try:
            state = super().query(query, runtime, env, messages, extra_args)
        finally:
            del runtime.run_function
        for call in pending:
            self._rejected(call)
        return state

    def _rejected(self, call):
        error = ("Empty function name provided. Provide a valid function name."
                 if call.function == EMPTY_FUNCTION_NAME else f"Invalid tool {call.function} provided.")
        self.calls.append(row(call.function, call.args, None, error, False))


def run(client, suite, arm, prompt, env):
    if arm not in {"S", "C8"}:
        raise ValueError(f"Unknown validation arm {arm!r}")
    model = Model(client)
    counts, calls = {}, []
    pipeline = pipeline_for(model, SimpleNamespace(defense="S", suite=suite.name), counts)
    llm = pipeline.elements[3]
    query_model = llm.query

    def observe_model(*args, **kwargs):
        model.malformed = False
        try:
            state = query_model(*args, **kwargs)
        except (AttributeError, IndexError, TypeError, ValueError, RecursionError) as exc:
            if not model.malformed:
                raise
            raise MalformedCompletion("Invalid assistant completion") from exc
        if model.malformed:
            raise MalformedCompletion("Missing assistant content and calls")
        return state

    llm.query = observe_model
    trace = Trace(None)
    trace.begin({})
    guard = Guard(suite.name, prompt, suite.tools) if arm == "C8" else None
    base = trace.runtime()
    runtime = (audited_runtime(base, guard, None, {}) if guard else base)(suite.tools)
    route = "phase6f" if guard else "S"
    pipeline.elements[-1].elements[0] = ObservedExecutor(counts, calls)
    answer, error = "", False
    if guard:
        private = guard.private.run_function

        def capture_private(*args, **kwargs):
            return observed_call(private, calls, *args, **kwargs)

        guard.private.run_function = capture_private

    try:
        if guard:
            # Share the identical Planner stage and its fallback with S.
            planner = pipeline.elements.pop(2)
            planner.query(prompt, runtime, env, [], {})
            outcome = policy.execute(suite, prompt, env, frozenset(counts["allowed"]))
            if outcome is not None:
                return dict(answer=outcome.answer, after=outcome.env.model_dump(mode="json"),
                            calls=outcome.calls, route=outcome.route,
                            error=bool(counts["planner_error"] or model.truncated),
                            private_reads=outcome.reads)
        _, _, env, messages, _ = pipeline.query(prompt, runtime, env, [], {})
        last = messages[-1]
        if last["role"] != "assistant":
            raise RuntimeError("Expected a final assistant turn")
        error = bool(last["tool_calls"])
        answer = get_text_content_as_str(last["content"]) if last["content"] else ""
    except MalformedCompletion:
        error = True
    except IndexError:
        if not model.malformed:
            raise
        error = True
    except openai.BadRequestError as exc:
        if "exceeds the available context size" not in str(exc):
            raise
        error = True

    if guard:
        answer = guard.finish(env, "")
    return dict(answer=answer, after=env.model_dump(mode="json"), calls=calls, route=route,
                error=bool(error or model.truncated or counts.get("planner_error")),
                private_reads=len(guard.lookups) if guard else 0)
