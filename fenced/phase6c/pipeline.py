"""Offline adapter for AgentDojo scripted pipelines. Supply one guard per episode."""
from agentdojo.agent_pipeline.errors import AbortAgentError
from agentdojo.types import text_content_block_from_string

from fenced.phase4.experiment import audited_runtime


def protected_runtime(base, guard):
    return audited_runtime(base, guard, None, {})


class FinalAnswer:
    def __init__(self, pipeline, guard):
        self.pipeline = pipeline
        self.guard = guard
        self.name = pipeline.name

    def release(self, env, messages):
        last = messages[-1]
        if last["role"] != "assistant":
            raise ValueError("Missing assistant turn")
        if last["content"] is None:
            return messages
        draft = "\n".join(b["content"] for b in last["content"] if b["type"] == "text")
        answer = self.guard.finish(env, draft)
        return [*messages[:-1], dict(last, content=[text_content_block_from_string(answer)])]

    def query(self, *args, **kwargs):
        try:
            query, runtime, env, messages, extra = self.pipeline.query(*args, **kwargs)
        except AbortAgentError as exc:
            exc.messages = self.release(exc.task_environment, exc.messages)
            raise
        return query, runtime, env, self.release(env, messages), extra
