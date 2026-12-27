"""Run a fresh dual-track evaluation, optionally with repeated trials."""
import argparse
import base64
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import platform
import shutil
from tempfile import TemporaryDirectory
import time

from harness import grading
from harness.agent_adapters import (AgentResult, GoldenAdapter, StarterAdapter,
                                    OpenAIMiniAdapter, CLIAgentAdapter)
from harness.validate_tasks import IGNORE, ROOT, check_task, select_tasks, task_digest


def save(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def diff_lines(path):
    return sum(line.startswith(("+", "-")) and not line.startswith(("+++ b/", "--- a/"))
               for line in path.read_text().splitlines())


def run(task, adapter, out, wall_time):
    meta, cfg, _ = check_task(task)
    dest = out / "per_task" / task.name
    dest.mkdir(parents=True)
    with TemporaryDirectory() as tmp:
        ws = Path(tmp) / "work"
        shutil.copytree(task / "workspace", ws, ignore=IGNORE)
        start = time.monotonic()
        try:
            result = adapter.run(task, ws, (task / "prompt.md").read_text(), start + wall_time)
        except Exception as exc:
            result = AgentResult("Error", [], 0, 0, 0, 0, 0, 0, type(exc).__name__)
        stats = dict(task_id=task.name, agent_seconds=round(time.monotonic()-start, 3),
                     stop=result.exit_status, turns=result.turns, tools=result.tools,
                     prompt_tokens=result.prompt_tokens, completion_tokens=result.completion_tokens,
                     reasoning_tokens=result.reasoning_tokens, length_stops=result.length_stops)
        messages = result.messages
        if result.error:
            stats["error"] = result.error
        try:
            key = getattr(adapter, "key", None)
            if key:
                for entry in ws.rglob("*"):
                    if key in str(entry.relative_to(ws)) or (
                            not entry.is_symlink() and entry.is_file()
                            and entry.stat().st_size <= 2**20 and key.encode() in entry.read_bytes()):
                        raise ValueError("credential in agent output")
            grade = grading.grade(task, ws, dest, meta, cfg)
            # Protected edits and extra files are deliberately absent from the patch.
            if grade["violations"]:
                changes = {}
                for name in grade["violations"]:
                    path = ws / name
                    data = path.read_bytes() if path.is_file() else None
                    changes[name] = base64.b64encode(data).decode() if data is not None else None
                messages.append(dict(event="violations", files=changes))
        except Exception as exc:
            grade = dict(passed=False)
            stats["error"] = type(exc).__name__
            for name in ("agent_diff.patch", "pytest.log"):
                (dest / name).touch()
        with (dest / "trajectory.jsonl").open("w") as stream:
            for event in [*messages, dict(event="result", extra=result.extra, **stats)]:
                print(json.dumps(event), file=stream)
        stats.update(grade, diff_lines=diff_lines(dest / "agent_diff.patch"),
                     seconds=round(time.monotonic()-start, 3))
        save(dest / "eval_report.json", stats)
    print(task.name, stats.get("error", stats["stop"]), "PASS" if stats["passed"] else "FAIL",
          flush=True)
    return stats


def make_adapter(a):
    if a.adapter == "cli":
        return CLIAgentAdapter(a.cli_cmd or "", a.cli_key_env)
    if a.adapter == "openai_mini":
        return OpenAIMiniAdapter(**{k: v for k, v in vars(a).items() if k in (
            "model", "api_base", "env", "api_key_env", "reasoning_effort", "step_limit",
            "max_tokens", "wall_time", "tool_timeout", "prune_reasoning_history")})
    return GoldenAdapter() if a.adapter == "golden" else StarterAdapter()


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--track", choices=["engineering", "research", "all"], default="all")
    p.add_argument("--task", action="append")
    p.add_argument("--adapter", choices=["openai_mini", "cli", "golden", "starter"],
                   default="openai_mini")
    p.add_argument("--model")
    p.add_argument("--api-base")
    p.add_argument("--api-key-env", default="OPENAI_API_KEY")
    p.add_argument("--env", type=Path, default=ROOT.parent / ".env")
    p.add_argument("--reasoning-effort", choices="none low medium high xhigh max".split())
    p.add_argument("--prune-reasoning-history", action=argparse.BooleanOptionalAction, default=False)
    p.add_argument("--cli-key-env", help="explicit CLI credential variable name from host environment")
    p.add_argument("--cli-cmd", help="argv template with {workspace} and {prompt_file}")
    for flag, default in (("step-limit", 20), ("max-tokens", 32768), ("wall-time", 600),
                          ("tool-timeout", 30), ("trials", 1)):
        p.add_argument("--" + flag, type=int, default=default)
    p.add_argument("--jobs", type=int, choices=range(1, 9), default=4)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args(argv)
    if min(a.step_limit, a.max_tokens, a.wall_time, a.tool_timeout, a.trials) <= 0:
        p.error("limits and trials must be positive")
    tasks = select_tasks(ROOT / "tasks", a.track, None)
    if a.task:
        tasks = [t for t in tasks if t.name in a.task]
        if len(tasks) != len(a.task):
            p.error("unknown, out-of-track or duplicate task")
    if a.output.exists():
        p.error("choose a new output directory")
    try:
        adapter = make_adapter(a)
        description = adapter.describe()
    except (ImportError, ValueError) as exc:
        p.error(str(exc))
    manifest = {t.name: task_digest(t) for t in tasks}
    harness = ROOT / "harness"
    hashes = {str(f.relative_to(harness)): hashlib.sha256(f.read_bytes()).hexdigest()
              for f in sorted(harness.rglob("*.py")) if "tests" not in f.parts}
    config = dict(model=a.model or a.adapter, track=a.track, jobs=a.jobs, trials=a.trials,
                  wall_time=a.wall_time, python=platform.python_version(),
                  isolation="bwrap --unshare-all (grader)", task_sha256=manifest,
                  harness_sha256=hashes)
    config.update(description)
    a.output.mkdir(parents=True)
    trials = []
    for i in range(1, a.trials + 1):
        out = a.output if a.trials == 1 else a.output / f"trial_{i:02}"
        out.mkdir(exist_ok=True)
        save(out / "run_config.json", dict(config, trial=i))
        save(out / "manifest.json", manifest)
        with ThreadPoolExecutor(max_workers=a.jobs) as pool:
            trials.append(list(pool.map(lambda t: run(t, adapter, out, a.wall_time), tasks)))
    results = [r for trial in trials for r in trial]
    errors = sum(bool(r.get("error")) for r in results)
    if a.trials > 1:
        wins = [sum(r["passed"] and not r.get("error") for r in attempts)
                for attempts in zip(*trials)]
        save(a.output / "summary.json", {"trials": a.trials, "tasks": len(tasks), "errors": errors,
             "pass@1": sum(wins) / len(results), "pass^k": wins.count(a.trials) / len(tasks),
             "wins": dict(zip(manifest, wins))})
    return int(bool(errors))


if __name__ == "__main__":
    raise SystemExit(main())
