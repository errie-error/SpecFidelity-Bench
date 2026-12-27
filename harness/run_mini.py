"""Run the upstream mini-SWE-agent loop with DeepSeek native tool calls."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
from tempfile import TemporaryDirectory
import time
from types import SimpleNamespace
import urllib.error
import urllib.request

import yaml
from dotenv import dotenv_values
from harness.grading import grade
from harness.isolated import execute
from harness.validate_tasks import IGNORE, ROOT, check_task, select_tasks, task_digest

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
MODEL = "deepseek-flash"
API = dict(model=MODEL, thinking={"type": "enabled"}, reasoning_effort="max", max_tokens=32768,
           tools=[BASH_TOOL], stream=False)


def save(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf8")


def credentials(path):
    config = dotenv_values(path, interpolate=False)
    base = (config.get("OPENAI_API_BASE") or "").rstrip("/")
    if base not in ("https://api.deepseek.com", "https://api.deepseek.com/v1"):
        raise ValueError("Expected official DeepSeek HTTPS endpoint")
    if config.get("MODEL_NAME", MODEL) != MODEL or not config.get("OPENAI_API_KEY"):
        raise ValueError("Expected deepseek-flash and OPENAI_API_KEY")
    return base, config["OPENAI_API_KEY"]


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
    def __init__(self, auth, deadline):
        self.auth, self.deadline = auth, deadline
        self.config = {"model_name": MODEL}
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
        base, key = self.auth
        history = []
        for message in messages:
            record = {k: v for k, v in message.items() if k != "extra"}
            if message["role"] == "assistant":
                request_id = message["extra"]["response"]["id"]
                record["reasoning_content"] = self.continuations[request_id]
            history.append(record)
        payload = {**API, "messages": history}
        request = urllib.request.Request(base + "/chat/completions", json.dumps(payload).encode(),
            {"Content-Type": "application/json", "Authorization": "Bearer " + key})
        for attempt in range(3):
            remaining = self.deadline - time.monotonic()
            if remaining <= 0:
                raise TimeoutError()
            try:
                with urllib.request.build_opener(NoRedirect()).open(request, timeout=min(150, remaining)) as r:
                    return json.load(r)
            except urllib.error.HTTPError as exc:
                if exc.code not in (429, 500, 502, 503, 504) or attempt == 2:
                    raise RuntimeError(f"DeepSeek HTTP {exc.code}") from None
            except (urllib.error.URLError, TimeoutError, json.JSONDecodeError):
                if attempt == 2:
                    raise RuntimeError("DeepSeek transport error") from None
            time.sleep(2 ** (attempt+1))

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
        calls = [SimpleNamespace(id=c["id"], function=SimpleNamespace(**c["function"]))
                 for c in msg.get("tool_calls") or []]
        extra = dict(response=result, timestamp=time.time())
        try:
            actions = parse_toolcall_actions(calls,
                format_error_template=CONFIG["model"]["format_error_template"],
                template_kwargs={"finish_reason": choice["finish_reason"]})
        except FormatError as exc:
            exc.messages[0]["extra"].update(extra)
            raise
        return {**msg, "extra": dict(extra, actions=actions)}


def run(task, auth, out):
    meta, config, _ = check_task(task)
    dest = out / "per_task" / task.name
    dest.mkdir(parents=True)
    start = time.monotonic()
    deadline = start + AGENT["wall_time_limit_seconds"]
    stats = dict(task_id=task.name, passed=False,
                 started=datetime.now(timezone.utc).isoformat())
    with TemporaryDirectory(prefix="mini-") as tmp:
        ws = Path(tmp) / "work"
        shutil.copytree(task / "workspace", ws, ignore=IGNORE)
        model = Flash(auth, deadline)
        env = Sandbox(ws, deadline)
        agent = DefaultAgent(model, env, **AGENT)
        try:
            result = agent.run(task=(task / "prompt.md").read_text())
            stats["stop"] = result["exit_status"]
            stats["agent_seconds"] = round(time.monotonic()-start, 3)
            stats.update(grade(task, ws, dest, meta, config))
        except Exception as exc:
            stats["error"] = str(exc) if isinstance(exc, RuntimeError) else type(exc).__name__
        stats.update(turns=agent.n_calls, tools=env.tools, **model.tokens)
        # Never persist headers, exception tracebacks or local environment variables.
        for message in agent.messages:
            if message["role"] == "exit" and "error" in stats:
                message.update(content=stats["error"], extra={"exit_status": "Error"})
        trace = agent.serialize()
        serialized = json.dumps(trace, ensure_ascii=False)
        if auth[1] in serialized:
            raise ValueError("credential found in trajectory")
        (dest/"mini.traj.json").write_text(serialized + "\n")
        stats["seconds"] = round(time.monotonic()-start, 3)
        save(dest/"eval_report.json", stats)
    print(task.name, stats.get("error") or stats["stop"], stats["turns"], "calls",
          stats.get("hidden_passed"), "/", stats.get("hidden_total"),
          "PASS" if stats["passed"] else "FAIL", flush=True)
    return stats


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--env", type=Path, default=ROOT.parent/".env")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--track", choices=("engineering", "research", "all"), default="engineering")
    parser.add_argument("--task", action="append")
    parser.add_argument("--jobs", type=int, default=4, choices=range(1,9))
    args = parser.parse_args()
    auth = credentials(args.env)
    tasks = select_tasks(ROOT/"tasks", args.track, None)
    if args.task:
        tasks = [t for t in tasks if t.name in args.task]
        if len(tasks) != len(args.task):
            parser.error("unknown or duplicate task")
    if args.output.exists():
        parser.error("choose a new output directory")
    fingerprints = {task.name: task_digest(task) for task in tasks}
    args.output.mkdir(parents=True)
    cfg = dict(model=MODEL, provider=auth[0], mini_swe_agent=__version__, agent=AGENT,
               api=API, python=platform.python_version(), isolation="bwrap --unshare-all",
               tool_seconds=30, task_sha256=fingerprints,
               harness_sha256={name:hashlib.sha256((ROOT/"harness"/name).read_bytes()).hexdigest()
                               for name in ("run_mini.py","grading.py","isolated.py","pytest_probe.py")})
    save(args.output/"run_config.json", cfg)
    save(args.output/"manifest.json", fingerprints)
    print(f"mini-SWE-agent {__version__} / {MODEL}: {len(tasks)} tasks", flush=True)
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        results = list(pool.map(lambda t: run(t, auth, args.output), tasks))
    return int(any("error" in r for r in results))


if __name__ == "__main__":
    raise SystemExit(main())
