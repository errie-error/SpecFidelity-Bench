"""Replay archived patches on either track without making any model calls."""
import argparse
import base64
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

from harness.analyze_results import read, run_tasks
from harness.isolated import execute
from harness.grading import grade
from harness.validate_tasks import IGNORE, check_task


def replay_grade(task, folder):
    """Reconstruct the archived final workspace and verify its complete grade."""
    meta, cfg, _ = check_task(task)
    archived = folder / "per_task" / task.name
    report = read(archived / "eval_report.json")
    if report.get("error") or report["task_id"] != task.name:
        raise ValueError(f"{task.name}: invalid grade")
    patch = (archived / "agent_diff.patch").read_bytes()
    with TemporaryDirectory() as tmp:
        ws = Path(tmp) / "work"
        shutil.copytree(task / "workspace", ws, ignore=IGNORE)
        events = archived / "trajectory.jsonl"
        if events.exists() and report.get("violations"):
            changes = next(e["files"] for e in map(json.loads, events.read_text().splitlines())
                           if e.get("event") == "violations")
            if sorted(changes) != report["violations"]:
                raise ValueError("inconsistent violation snapshot")
            for name, data in changes.items():
                if not name or Path(name).is_absolute() or ".." in Path(name).parts:
                    raise ValueError("invalid snapshot path")
                if data is None:
                    (ws / name).unlink()
            for name, data in changes.items():
                if data is not None:
                    path = ws / name
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_bytes(base64.b64decode(data, validate=True))
        elif report.get("violations"):
            # The diff contains only allowed sources. Rebuild the actual extra
            # files from recorded sandbox actions, without contacting the model.
            trace = read(archived / "mini.traj.json")
            for message in trace["messages"]:
                if message["role"] != "assistant":
                    continue
                for action in message["extra"]["actions"]:
                    execute(ws, shell=action["command"])
                    if action["command"].strip() == "echo COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT":
                        break
        if patch and (events.exists() or not report.get("violations")):
            subprocess.run(["git", "apply", "--whitespace=nowarn", "-"], cwd=ws, input=patch,
                           env={"PATH": "/usr/bin:/bin", "GIT_CEILING_DIRECTORIES": tmp},
                           check=True, timeout=10)
        result = grade(task, ws, Path(tmp), meta, cfg)
        if (Path(tmp) / "agent_diff.patch").read_bytes() != patch:
            raise ValueError(f"{task.name}: source diff differs on replay")
        # Require every field emitted by this task version, including strict diagnostics.
        if not result.keys() <= report.keys() or any(report[k] != v for k, v in result.items()):
            raise ValueError(f"{task.name}: archived and replayed outcomes differ")
    return result


def replay(task, folder):
    replay_grade(task, folder)
    return task.name


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    tasks = run_tasks(args.folder)
    with ThreadPoolExecutor(max_workers=4) as pool:
        checked = list(pool.map(lambda t: replay(t, args.folder), tasks))
    print(f"{len(checked)}/{len(tasks)} grades reproduced")
