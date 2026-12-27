"""Replay recorded sandbox actions and grade requested turns plus the final workspace."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import json
from pathlib import Path
import shutil
from statistics import mean
import subprocess
from tempfile import TemporaryDirectory

from harness.analyze_results import read, run_tasks
from harness.grading import CHECKPOINTS, checkpoint_scores, grade
from harness.isolated import execute
from harness.replay_mini import replay_grade
from harness.validate_tasks import IGNORE, check_task, require


def trajectory(location):
    events = location / "trajectory.jsonl"
    if events.exists():
        messages = list(map(json.loads, events.read_text().splitlines()))
        result = messages.pop()
        require(result["event"] == "result", "missing trajectory result")
        final, stop = result["turns"], result["stop"]
    else:
        trace = read(location / "mini.traj.json")
        messages, info = trace["messages"], trace["info"]
        final, stop = info["model_stats"]["api_calls"], info["exit_status"]
    turns = []
    for message in messages:
        extra = message.get("extra", {})
        if message.get("role") == "assistant":
            turns.append([action["command"] for action in extra.get("actions", [])])
        elif "response" in extra:
            turns.append([])  # A billed interruption still consumes a turn.
    if not turns and final == 1 and any(
            m.get("event") in ("starter", "golden", "stdout", "stderr") for m in messages):
        # Offline and CLI adapters record only a final patch and violation snapshot.
        return [None], stop
    require(len(turns) == final, f"{location.name}: missing recorded turns or unsupported adapter")
    return turns, stop


def metrics(result, submitted):
    passed = result["passed"]
    row = dict(workspace_pass_rate=int(passed),
               submitted_pass_rate=int(submitted and passed and not result["violations"]),
               hidden_passed=result["hidden_passed"], hidden_total=result["hidden_total"])
    row["hidden_assertion_rate"] = row["hidden_passed"] / row["hidden_total"] if row["hidden_total"] else 0
    scores, level = checkpoint_scores([v for v in result["items"].values() if v["hidden"]])
    for i, name in enumerate(CHECKPOINTS, 1):
        row[f"cp{i}_pass_rate"] = scores[name]["rate"]
        row[f"through_cp{i}_rate"] = int(level >= i) if scores[name]["total"] else None
    return row


def evaluate_task(task, folder, requested):
    meta, config, _ = check_task(task)
    location = folder / "per_task" / task.name
    actions, stop = trajectory(location)
    final = len(actions)
    snapshots = {}
    with TemporaryDirectory() as tmp:
        ws = shutil.copytree(task / "workspace", Path(tmp) / "work", ignore=IGNORE)
        previous = 0
        for turn in sorted({min(k, final) for k in requested} | {final}):
            if actions == [None]:
                snapshots[turn] = metrics(replay_grade(task, folder), stop == "Submitted")
                continue
            for commands in actions[previous:turn]:
                for command in commands:
                    try:
                        _, output, _ = execute(ws, shell=command)
                    except subprocess.TimeoutExpired:
                        continue  # Like the runner, retain edits made before timeout.
                    if output.startswith("bwrap:"):
                        raise RuntimeError(output)
                    if output.splitlines()[:1] == ["COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT"]:
                        break
            result = grade(task, ws, Path(tmp), meta, config)
            if turn == final:
                report = read(location / "eval_report.json")
                require(all(report.get(k) == v for k, v in result.items())
                        and (Path(tmp) / "agent_diff.patch").read_bytes()
                        == (location / "agent_diff.patch").read_bytes(),
                        f"{task.name}: trajectory replay differs from archived submission")
            snapshots[turn] = metrics(result, turn == final and stop == "Submitted")
            previous = turn
    # Keep early finishers in the denominator at every subsequent budget.
    curve = {str(k): snapshots[min(k, final)] for k in requested}
    curve["final"] = snapshots[final]
    return dict(task_id=task.name, final_turn=final, stopped_reason=stop,
                first_pass_turn=next((k for k, v in snapshots.items() if v["workspace_pass_rate"]), None),
                checkpoints=curve)


def aggregate(rows):
    totals = {key: sum(row[key] for row in rows) for key in ("hidden_passed", "hidden_total")}
    for key in rows[0]:
        if key.endswith("_rate"):
            values = [row[key] for row in rows if row[key] is not None]
            totals[key] = mean(values) if values else None
    if totals["hidden_total"]:
        totals["hidden_assertion_rate"] = totals["hidden_passed"] / totals["hidden_total"]
    return totals


def plot(curve, out):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    out.mkdir(exist_ok=True)
    fig, ax = plt.subplots(figsize=(7, 3.6), layout="constrained")
    for key, label in (("workspace_pass_rate", "Workspace"), ("submitted_pass_rate", "Submitted"),
                       ("hidden_assertion_rate", "Hidden assertions")):
        ax.plot(list(curve), [100 * row[key] for row in curve.values()], marker="o", label=label)
    ax.set(xlabel="Turn budget", ylabel="Pass rate (%)", ylim=(-3, 103))
    ax.legend(frameon=False, ncol=3, loc="lower center", bbox_to_anchor=(.5, 1))
    for ext in ("png", "pdf"):
        fig.savefig(out / f"checkpoint_progression.{ext}", dpi=300)
    plt.close(fig)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run_dir", type=Path)
    parser.add_argument("--turns", nargs="+", type=int, default=[6, 10, 15, 20])
    parser.add_argument("--plots", action="store_true")
    parser.add_argument("--jobs", type=int, default=4)
    args = parser.parse_args(argv)
    if min(args.turns) < 1 or args.jobs < 1:
        parser.error("turns and jobs must be positive")
    folder = args.run_dir
    turns = sorted(set(args.turns))
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        tasks = list(pool.map(lambda task: evaluate_task(task, folder, turns), run_tasks(folder)))
    curve = {k: aggregate([task["checkpoints"][k] for task in tasks])
             for k in tasks[0]["checkpoints"]}
    data = dict(turns=turns, tasks=tasks, aggregate=curve)
    (folder / "checkpoint_curve.json").write_text(json.dumps(data, indent=2) + "\n")
    with (folder / "checkpoint_curve.csv").open("w", newline="") as stream:
        fields = ["task_id", "turn", "first_pass_turn", "final_turn", "stopped_reason", *curve["final"]]
        writer = csv.DictWriter(stream, fields, lineterminator="\n")
        writer.writeheader()
        for task in [*tasks, dict(task_id="aggregate", checkpoints=curve)]:
            info = {k: v for k, v in task.items() if k != "checkpoints"}
            for turn, row in task["checkpoints"].items():
                writer.writerow(dict(info, turn=turn, **row))
    if args.plots:
        plot(curve, folder / "figures")


if __name__ == "__main__":
    main()
