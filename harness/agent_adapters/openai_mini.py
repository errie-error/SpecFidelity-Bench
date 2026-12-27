"""OpenAI chat completions with the same upstream agent and sandbox as run_mini."""
import json
import os
import time
import urllib.request
from urllib.parse import urlsplit

from .base import AgentAdapter, AgentResult


def scrub(value, key):
    if isinstance(value, str):
        return value.replace(key, "[REDACTED]")
    if isinstance(value, list):
        return [scrub(v, key) for v in value]
    if isinstance(value, dict):
        return {scrub(k, key): scrub(v, key) for k, v in value.items()}
    return value


class OpenAIMiniAdapter(AgentAdapter):
    name = "openai_mini"

    def __init__(self, model, api_base=None, env=None, api_key_env="OPENAI_API_KEY",
                 reasoning_effort=None, step_limit=20, max_tokens=32768,
                 wall_time=600, tool_timeout=30, prune_reasoning_history=True):
        from dotenv import dotenv_values
        values = dotenv_values(env, interpolate=False) if env else {}
        self.key = values.get(api_key_env) or os.getenv(api_key_env)
        self.base = (api_base or values.get("OPENAI_API_BASE") or
                     os.getenv("OPENAI_API_BASE") or "").rstrip("/")
        url = urlsplit(self.base)
        if not self.key or not model:
            raise ValueError("missing model or API key")
        if (url.scheme != "https" or not url.hostname or url.username is not None
                or url.query or url.fragment or self.key in self.base or self.key in model):
            raise ValueError("expected HTTPS API base without credentials or query")
        self.api = dict(model=model, max_tokens=max_tokens, stream=False)
        if reasoning_effort:
            self.api["reasoning_effort"] = reasoning_effort
        self.steps, self.wall, self.timeout = step_limit, wall_time, tool_timeout
        self.prune = prune_reasoning_history

    def describe(self):
        from harness.run_mini import __version__
        return dict(super().describe(), provider=self.base, api=self.api, model=self.api["model"],
                    mini_swe_agent=__version__, step_limit=self.steps, wall_time=self.wall,
                    tool_timeout=self.timeout, prune_reasoning_history=self.prune)

    def request(self, messages, continuations, deadline, tool, redirect):
        history = [{k: v for k, v in m.items() if k not in ("extra", "reasoning_content")}
                   for m in messages]
        for m, record in reversed(list(zip(messages, history))):
            if m["role"] == "assistant":
                ident = m.get("extra", {}).get("response", {}).get("id")
                if continuations.get(ident):
                    record["reasoning_content"] = continuations[ident]
                if self.prune:
                    break
        payload = dict(self.api, messages=history, tools=[tool])
        req = urllib.request.Request(self.base + "/chat/completions", json.dumps(payload).encode(),
                                     {"Content-Type": "application/json",
                                      "Authorization": "Bearer " + self.key})
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise TimeoutError
        with urllib.request.build_opener(redirect).open(req, timeout=remaining) as response:
            return scrub(json.load(response), self.key)

    def run(self, task_dir, workspace_dir, prompt_text, deadline):
        from harness import run_mini as mini
        from minisweagent.exceptions import InterruptAgentFlow
        adapter = self
        deadline = min(deadline, time.monotonic() + self.wall)

        class Model(mini.Flash):
            length_stops = 0

            def request(self, messages):
                result = adapter.request(messages, self.continuations, deadline,
                                         mini.BASH_TOOL, mini.NoRedirect())
                choice = result["choices"][0]
                choice.setdefault("index", 0)
                result.setdefault("id", str(time.monotonic_ns()))
                if choice["finish_reason"] == "length":
                    # Never execute a truncated command. Keep the billed response.
                    self.length_stops += 1
                    for item in result["choices"]:
                        item["message"].pop("reasoning_content", None)
                    usage = result["usage"]
                    usage["reasoning_tokens"] = (usage.get("completion_tokens_details") or {}).get(
                        "reasoning_tokens") or 0
                    for k in self.tokens:
                        self.tokens[k] += usage[k]
                    raise InterruptAgentFlow(
                        dict(role="assistant", content=choice["message"].get("content"),
                             extra=dict(response=result, actions=[])),
                        dict(role="exit", content="Length", extra=dict(exit_status="Length")))
                return result

        model = Model(None, deadline)
        model.config["model_name"] = self.api["model"]
        env = mini.Sandbox(workspace_dir, deadline)
        env.config.timeout = self.timeout
        agent = mini.DefaultAgent(model, env, **dict(mini.AGENT, step_limit=self.steps,
                                                     wall_time_limit_seconds=self.wall))
        error = None
        try:
            stop = agent.run(task=prompt_text)["exit_status"]
        except Exception as exc:
            stop = "TimeExceeded" if isinstance(exc, TimeoutError) else "Error"
            error = None if stop == "TimeExceeded" else type(exc).__name__
            agent.messages = [m for m in agent.messages if m["role"] != "exit"]
        messages = scrub(agent.messages, self.key)
        turns = sum("response" in m.get("extra", {}) for m in messages)
        return AgentResult(stop, messages, turns, env.tools, **model.tokens,
                           length_stops=model.length_stops, error=error)
