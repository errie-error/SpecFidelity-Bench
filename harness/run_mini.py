"""Run the upstream mini-SWE-agent loop with DeepSeek native tool calls."""
import os
import platform
import subprocess
import sys
import time
from types import SimpleNamespace
import urllib.request

import yaml
from harness.isolated import execute
from harness.validate_tasks import ROOT

os.environ["MSWEA_GLOBAL_CONFIG_DIR"] = str(ROOT / ".local/mini_config")
os.environ["MSWEA_SILENT_STARTUP"] = "1"
from minisweagent import __version__, package_dir
from minisweagent.agents.default import DefaultAgent
from minisweagent.environments.local import LocalEnvironment
from minisweagent.exceptions import FormatError
from minisweagent.models.utils.actions_toolcall import (
    BASH_TOOL, format_toolcall_observation_messages, parse_toolcall_actions,
)

CONFIG = yaml.safe_load((package_dir / "config/mini.yaml").read_text())
AGENT = dict(CONFIG["agent"], step_limit=20, cost_limit=0, wall_time_limit_seconds=600,
             context={"context_class": "full"})
AGENT.pop("mode", None)
AGENT["instance_template"] += (
    "\nThe workspace is offline. Use inline checks (python - <<'PY' ...), not extra files. "
    "Each Bash call starts in /work; only changes in /work persist. Submit via the echo command.\n"
)


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


class Sandbox(LocalEnvironment):
    def __init__(self, ws, deadline):
        super().__init__(cwd="/work", timeout=30)
        self.ws, self.deadline, self.tools = ws, deadline, 0

    def get_template_vars(self, **kwargs):
        return {**self.config.model_dump(), "system": "Linux", "machine": platform.machine(),
                "release": platform.release(), "version": platform.version(), **kwargs}

    def execute(self, action, cwd="", *, timeout=None):
        self.tools += 1
        remaining = self.deadline - time.monotonic()
        if remaining <= 0:
            raise TimeoutError()
        try:
            rc, text, _ = execute(self.ws, shell=action["command"],
                                  timeout=min(remaining, timeout or self.config.timeout))
        except subprocess.TimeoutExpired:
            return dict(output="", returncode=-1, exception_info="Command timed out")
        if text.startswith("bwrap:"):
            raise RuntimeError("sandbox startup failed")
        output = dict(output=text, returncode=rc, exception_info="")
        self._check_finished(output)
        return output


class Flash:
    """Provider adapter. Tool schema, parsing, observations and control flow are upstream."""
    def __init__(self, model):
        self.config = {"model_name": model}
        self.tokens = {"prompt_tokens": 0, "completion_tokens": 0, "reasoning_tokens": 0}
        self.continuations = {}

    def get_template_vars(self):
        return self.config

    def serialize(self):
        return {"info": {"config": {"model": self.config, "model_type": "DeepSeek HTTP"}}}

    def format_message(self, **kwargs):
        return kwargs

    def format_observation_messages(self, message, outputs, template_vars=None):
        return format_toolcall_observation_messages(
            actions=message["extra"]["actions"], outputs=outputs, template_vars=template_vars,
            observation_template=CONFIG["model"]["observation_template"])

    def request(self, messages):
        raise NotImplementedError

    def query(self, messages, **kwargs):
        result = self.request(messages)
        # Retain continuation data in memory only, never in the exported trajectory.
        for item in result["choices"]:
            continuation = item["message"].pop("reasoning_content", "")
            if item["index"] == 0:
                self.continuations[result["id"]] = continuation
        details = result["usage"].get("completion_tokens_details") or {}
        result["usage"]["reasoning_tokens"] = details.get("reasoning_tokens") or 0
        choice = result["choices"][0]
        msg = choice["message"]
        for k in self.tokens:
            self.tokens[k] += result["usage"][k]
        # Bill the turn but route truncation through the agent's format-error recovery.
        raw_calls = [] if choice["finish_reason"] == "length" else msg.get("tool_calls") or []
        calls = [SimpleNamespace(id=c["id"], function=SimpleNamespace(**c["function"]))
                 for c in raw_calls]
        extra = dict(response=result, timestamp=time.time())
        try:
            actions = parse_toolcall_actions(calls,
                format_error_template=CONFIG["model"]["format_error_template"],
                template_kwargs={"finish_reason": choice["finish_reason"]})
        except FormatError as exc:
            exc.messages[0]["extra"].update(extra)
            raise
        return {**msg, "extra": dict(extra, actions=actions)}


def main(argv=None):
    """Compatibility entry point: keep the engineering default and one execution path."""
    from harness.run_baseline import main as run_baseline
    args = sys.argv[1:] if argv is None else argv
    return run_baseline(["--track", "engineering", "--adapter", "openai_mini",
                         "--model", "deepseek-flash", "--reasoning-effort", "max", *args])


if __name__ == "__main__":
    raise SystemExit(main())
