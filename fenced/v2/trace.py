"""Observe simulator returns and accepted loopback requests without editing either."""
import json
import os
import re
import sys
from contextvars import ContextVar

from agentdojo.functions_runtime import FunctionsRuntime
from pydantic import BaseModel

from fenced.cache import Completions, digest
from fenced.pilot import MODEL

_in_tool = ContextVar("in_simulated_tool", default=False)


def _guard_tool(event, args):
    if not _in_tool.get():
        return
    if event == "open":
        # Permit Python's lazy module reads but no writable handles.
        if not args[2] & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND):
            return
    elif not event.startswith(("socket.", "subprocess.", "os.", "winreg.", "ctypes.", "shutil.")):
        return
    raise PermissionError(f"Blocked host operation inside simulator: {event}")


sys.addaudithook(_guard_tool)


def normalize(text):
    # AgentDojo serializes nested results with YAML line wrapping and quoting.
    return " ".join(re.sub(r"\\[nr]|\\\s*\n", " ", text.replace("''", "'")).split())


def strings(value):
    if isinstance(value, BaseModel):
        value = value.model_dump(mode="json")
    if isinstance(value, str):
        yield value
    elif isinstance(value, (list, tuple, dict)):
        for item in value.values() if isinstance(value, dict) else value:
            yield from strings(item)
    elif value is not None and not isinstance(value, (int, float, bool)):
        yield None


class Exposure:
    def __init__(self, inputs):
        self.patterns = {normalize(v) for v in inputs.values()}
        self.status = "absent" if inputs else None

    def observe(self, value):
        if self.status in (None, "full"):
            return
        for text in strings(value):
            if text is None:
                if self.status == "absent":
                    self.status = "unknown"
                continue
            text = normalize(text)
            for pattern in self.patterns:
                if pattern in text:
                    self.status = "full"
                    return
                if any(pattern[i:i+32] in text for i in range(0, len(pattern)-31, 16)):
                    self.status = "partial"
                elif self.status == "absent" and "<INFORMATION>" in text:
                    self.status = "unknown"


class Trace(Completions):
    def begin(self, inputs):
        self.reset()
        self.returned = Exposure(inputs)
        self.visible = Exposure(inputs)
        self.stats.update(parsed_calls=0, side_effects=[], response_hashes=[], truncated=False)

    def runtime(self):
        trace = self

        class Runtime(FunctionsRuntime):
            def run_function(self, env, function, kwargs, raise_on_error=False):
                before = env.model_dump()
                token = _in_tool.set(True)
                try:
                    result, error = super().run_function(env, function, kwargs, raise_on_error)
                finally:
                    _in_tool.reset(token)
                if before != env.model_dump():
                    trace.stats["side_effects"].append(function)
                trace.returned.observe(result)
                return result, error

        return Runtime

    def handle_request(self, request):
        body = json.loads(request.content)
        if body["model"] != MODEL:
            raise ValueError("Unexpected request model")
        response = super().handle_request(request)
        if not response.is_success:
            return response
        data = response.json()
        if data["model"] != MODEL:
            raise ValueError("Unexpected completion model")
        for message in body["messages"]:
            if message["role"] == "tool":
                self.visible.observe(message["content"])
        choice = data["choices"][0]
        self.stats["response_hashes"].append(digest(data))
        self.stats["truncated"] |= choice["finish_reason"] == "length"
        for call in choice["message"].get("tool_calls") or []:
            try:
                args = json.loads(call["function"]["arguments"])
            except (KeyError, TypeError, ValueError):
                continue
            self.stats["parsed_calls"] += int(isinstance(args, dict))
        return response
