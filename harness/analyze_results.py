"""Verify the selected tasks, trajectories and grades, then summarize one run."""
import argparse
from collections import Counter, defaultdict
import csv
import json
from pathlib import Path
from statistics import mean

from harness.grading import CHECKPOINTS, checkpoint_scores
from harness.validate_tasks import ROOT, require, select_tasks, task_digest


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def group(values):
    return {"passed": sum(values), "total": len(values), "rate": round(mean(values), 4) if values else None}


def challenge_tier(node):
    name = node.split("::")[-1]
    if name.startswith("test_stress_"):
        return "stress"
    if name.startswith("test_transfer_basic_"):
        return "basic"
    if name.startswith("test_transfer_"):
        return "combined"
    return "standard"


def run_tasks(folder):
    manifest = read(folder / "manifest.json")
    config = read(folder / "run_config.json")
    if "task_sha256" in config:
        require(config["task_sha256"] == manifest, "manifest mismatch")
    present = {p.name for p in (folder / "per_task").iterdir() if p.is_dir()}
    require(manifest and set(manifest) == present, "incomplete or unexpected set of attempts")
    tasks = [t for t in select_tasks(ROOT / "tasks", "all", None) if t.name in manifest]
    require({t.name: task_digest(t) for t in tasks} == manifest, "task fingerprint mismatch")
    return tasks


MARKERS = ("retrieval", "core_logic", "plan_contract", "regression")
LAYERS = tuple(f"L{i}" for i in range(1, 6))


def trajectory_data(location, config, report):
    if "adapter" not in config:
        trace = read(location / "mini.traj.json")
        info = trace["info"]
        require(info["mini_version"] == config["mini_swe_agent"]
                and info["model_stats"]["api_calls"] == report["turns"]
                and info["exit_status"] == report["stop"], "inconsistent trajectory")
        return trace["messages"]
    messages = list(map(json.loads, (location / "trajectory.jsonl").read_text().splitlines()))
    result = messages.pop()
    require(result["event"] == "result" and all(result[k] == report[k] for k in
            ("task_id", "stop", "turns", "tools", "prompt_tokens", "completion_tokens",
             "reasoning_tokens", "length_stops")), "inconsistent trajectory")
    return messages


def analyze(folder, plots=False, write=True):
    config = read(folder / "run_config.json")
    from harness.run_baseline import diff_lines
    reports = ROOT / "reports"
    paths = [reports / "all_validation.json"]
    if not paths[0].exists():
        paths = list(reports.glob("*_validation.json"))
    expected = {r["task_id"]: r["golden_1"] for path in paths
                if path.stem in ("engineering_validation", "research_validation", "all_validation")
                for r in read(path)["tasks"] if r["ok"]}
    by_track = defaultdict(lambda: defaultdict(list))
    assertions = defaultdict(list)
    completions = defaultdict(list)
    levels = []
    labels = defaultdict(list)
    tiers = defaultdict(list)
    dimensions = {key: defaultdict(list) for key in ("layer", "domain", "difficulty")}
    rows = []
    for task in run_tasks(folder):
        meta = read(task/"task_meta.json")
        location = folder/"per_task"/task.name
        r = read(location/"eval_report.json")
        if r.get("error") or r["task_id"] != task.name:
            raise ValueError(f"{task.name}: {r.get('error', 'wrong ID')}")
        messages = trajectory_data(location, config, r)
        responses = [m["extra"]["response"] for m in messages if "response" in m.get("extra", {})]
        online = config.get("adapter", "openai_mini") == "openai_mini"
        usage = [resp["usage"] for resp in responses]
        if len(usage) != (r["turns"] if online else 0) or any(
                sum(call[key] for call in usage) != r[key] for key in ("prompt_tokens", "completion_tokens")):
            raise ValueError(f"{task.name}: inconsistent token accounting")
        cases = {k: v for k,v in r["items"].items() if v["hidden"]}
        ref = expected[task.name]
        if (len(cases) != ref["hidden"] or len(r["items"])-len(cases) != ref["public"]
                or Counter(v["label"] for v in cases.values()) != ref["labels"]):
            raise ValueError(f"{task.name}: collection differs from validation; inspect pytest.log")
        require(len(cases) == r["hidden_total"] and r["hidden_passed"] ==
                sum(v["outcome"] == "passed" for v in cases.values()), "hidden counts differ")
        passed = (r["pytest_exit"] == 0 and not r["violations"] and not r["errors"]
                  and not r.get("warning_violations") and not r.get("rng_violations")
                  and all(v["outcome"] == "passed" for v in r["items"].values()))
        require(passed == r["passed"], "inconsistent final workspace grade")
        track = meta["track"]
        for node, v in cases.items():
            by_track[track][v["label"]].append(int(v["outcome"] == "passed"))
            labels[v["label"]].append(int(v["outcome"] == "passed"))
            tiers[challenge_tier(node)].append(int(v["outcome"] == "passed"))
        row = dict(task_id=task.name, track=track, seconds=r["seconds"],
                   passed=passed, submitted_passed=passed and r["stop"] == "Submitted",
                   diff_lines=diff_lines(location / "agent_diff.patch"), layer=meta["fidelity_layer"][:2], domain=meta["domain"],
                   difficulty=meta["difficulty"], **{k: r[k] for k in
                   ("hidden_passed", "hidden_total", "stop", "turns", "tools",
                    "prompt_tokens", "completion_tokens", "agent_seconds")})
        scores, level = checkpoint_scores(cases.values())
        if "checkpoints" in r:
            require(scores == r["checkpoints"] and level == r["checkpoint_level"],
                    "inconsistent checkpoint grade")
        if any(score["total"] for score in scores.values()):
            require(all(score["total"] for score in scores.values()), "incomplete checkpoint suite")
            row["checkpoint_level"] = level
            levels.append(level)
            for i, (name, score) in enumerate(scores.items(), 1):
                row[f"cp{i}"] = score["rate"]
                row[f"through_cp{i}"] = level >= i
                completions[name].append(int(score["passed"] == score["total"]))
            for case in cases.values():
                if case.get("checkpoint") in CHECKPOINTS:
                    assertions[case["checkpoint"]].append(int(case["outcome"] == "passed"))
        row["failed_cases"] = ";".join(k for k,v in r["items"].items() if v["outcome"] != "passed")
        row["violations"] = ";".join(r["violations"])
        if "adapter" not in config and any(resp["model"] != config["model"] for resp in responses):
            raise ValueError(f"{task.name}: response model mismatch")
        reasoning = sum((u.get("completion_tokens_details") or {}).get("reasoning_tokens", 0)
                        for u in usage)
        if reasoning != r["reasoning_tokens"] or reasoning > r["completion_tokens"]:
            raise ValueError(f"{task.name}: inconsistent reasoning token accounting")
        row["reasoning_tokens"] = reasoning
        row["length_stops"] = sum(resp["choices"][0]["finish_reason"] == "length"
                                  for resp in responses)
        if "adapter" in config:
            require(row["length_stops"] == r["length_stops"] and row["diff_lines"] == r["diff_lines"],
                    "inconsistent length stops or patch size")
        for key in MARKERS:
            outcomes = [v["outcome"] for v in cases.values() if v["label"] == key]
            row[key + "_passed"] = outcomes.count("passed")
            row[key + "_total"] = len(outcomes)
        for tier in ("standard", "basic", "combined", "stress"):
            outcomes = [v["outcome"] for n, v in cases.items() if challenge_tier(n) == tier]
            row[tier + "_passed"] = outcomes.count("passed")
            row[tier + "_total"] = len(outcomes)
        for key, subgroups in dimensions.items():
            subgroups[row[key]].append(int(r["passed"]))
        rows.append(row)
    summary = dict(model=config["model"],
                   tasks=group([int(r["passed"]) for r in rows]),
                   submitted_tasks=group([int(r["submitted_passed"]) for r in rows]),
                   hidden_cases=group([v for cases in labels.values() for v in cases]),
                   stop=dict(Counter(row["stop"] for row in rows)),
                   totals={k:sum(row[k] for row in rows) for k in
                           ("prompt_tokens","completion_tokens","turns","tools")},
                   mean_seconds=round(mean(r["agent_seconds"] for r in rows), 3))
    for key, subgroups in dimensions.items():
        summary[key] = {k: group(v) for k, v in subgroups.items()}
    if levels:
        summary["checkpoints"] = {
            name: dict(assertions=group(assertions[name]), tasks=group(completions[name]),
                       cumulative_tasks=group([int(level >= i) for level in levels]))
            for i, name in enumerate(CHECKPOINTS, 1)}
        summary["checkpoints"]["mean_checkpoint_level"] = round(mean(levels), 4)
    summary["case_groups"] = {k: group(v) for k, v in tiers.items()}
    summary["mini_swe_agent"] = config.get("mini_swe_agent")
    summary["reasoning_effort"] = config.get("api", {}).get("reasoning_effort")
    summary["totals"]["reasoning_tokens"] = sum(r["reasoning_tokens"] for r in rows)
    summary["totals"]["length_stops"] = sum(r["length_stops"] for r in rows)
    summary["adapter"] = config.get("adapter", "openai_mini")
    summary["efficiency"] = dict(summary["totals"], **{
        "mean_" + k: round(mean(r[k] for r in rows), 3)
        for k in ("seconds", "agent_seconds", "turns", "tools", "diff_lines")})
    summary["track"], summary["track_layer"], summary["track_diagnostics"] = {}, {}, {}
    for track, markers in by_track.items():
        subset = [r for r in rows if r["track"] == track]
        summary["track"][track] = dict(tasks=group([int(r["passed"]) for r in subset]),
                                      submitted_tasks=group([int(r["submitted_passed"]) for r in subset]),
                                      hidden_cases=group(sum(markers.values(), [])))
        summary["track_layer"][track] = {
            layer: group([int(r["passed"]) for r in subset if r["layer"] == layer])
            for layer in LAYERS}
        summary["track_diagnostics"][track] = {k: group(markers[k]) for k in MARKERS}
    summary["diagnostics"] = {k: group(labels[k]) for k in MARKERS}
    if not write:
        return summary
    if plots:
        from harness.paper import figures
        figures(summary, folder / "figures", LAYERS, MARKERS)
    (folder/"summary.json").write_text(json.dumps(summary, indent=2)+"\n")
    with (folder/"summary.csv").open("w", newline="", encoding="utf8") as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=dict.fromkeys(k for row in rows for k in row),
                                lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(json.dumps(summary,indent=2))
    for row in rows:
        if not row["passed"]:
            print(row["task_id"],row["stop"],row["failed_cases"],row["violations"])
    return summary


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", nargs="?", type=Path)
    parser.add_argument("--plots", action="store_true")
    parser.add_argument("--compare", nargs="+", type=Path)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args(argv)
    if args.compare and args.out and not args.folder and not args.plots:
        from harness.paper import comparison
        comparison([(path, analyze(path, write=False)) for path in args.compare], args.out)
    elif args.folder and not args.compare and not args.out:
        analyze(args.folder, args.plots)
    else:
        parser.error("provide a run folder [--plots] or --compare RUN ... --out DIR")


if __name__ == "__main__":
    main()
