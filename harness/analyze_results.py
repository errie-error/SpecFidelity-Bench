"""Verify the selected tasks, trajectories and grades, then summarize one run."""
import argparse
from collections import Counter, defaultdict
import csv
import json
from pathlib import Path
from statistics import mean

from harness.validate_tasks import ROOT, require, select_tasks, task_digest


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def group(values):
    return {"passed": sum(values), "total": len(values), "rate": round(mean(values), 4)}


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
    present = {p.name for p in (folder / "per_task").iterdir() if p.is_dir()}
    require(manifest and set(manifest) == present, "incomplete or unexpected set of attempts")
    tasks = [t for t in select_tasks(ROOT / "tasks", "engineering", None) if t.name in manifest]
    require({t.name: task_digest(t) for t in tasks} == manifest, "task fingerprint mismatch")
    return tasks


def analyze(folder):
    config = read(folder / "run_config.json")
    mini = config["mini_swe_agent"]
    reference = read(ROOT / "reports/engineering_validation.json")
    expected = {r["task_id"]: r["golden_1"] for r in reference["tasks"] if r["ok"]}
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
        trajectory = read(location/"mini.traj.json")
        info = trajectory["info"]
        if (info["mini_version"] != mini or info["model_stats"]["api_calls"] != r["turns"]
                or info["exit_status"] != r["stop"]):
            raise ValueError(f"{task.name}: inconsistent trajectory")
        responses = [m["extra"]["response"] for m in trajectory["messages"] if "response" in m.get("extra", {})]
        usage = [resp["usage"] for resp in responses]
        if len(usage) != r["turns"] or any(
                sum(call[key] for call in usage) != r[key] for key in ("prompt_tokens", "completion_tokens")):
            raise ValueError(f"{task.name}: inconsistent token accounting")
        cases = {k: v for k,v in r["items"].items() if v["hidden"]}
        ref = expected[task.name]
        if (len(cases) != ref["hidden"] or len(r["items"])-len(cases) != ref["public"]
                or Counter(v["label"] for v in cases.values()) != ref["labels"]):
            raise ValueError(f"{task.name}: collection differs from validation; inspect pytest.log")
        for node, v in cases.items():
            labels[v["label"]].append(int(v["outcome"] == "passed"))
            tiers[challenge_tier(node)].append(int(v["outcome"] == "passed"))
        row = dict(task_id=task.name, layer=meta["fidelity_layer"][:2], domain=meta["domain"],
                   difficulty=meta["difficulty"], **{k: r[k] for k in
                   ("passed", "hidden_passed", "hidden_total", "stop", "turns", "tools",
                    "prompt_tokens", "completion_tokens", "agent_seconds")})
        row["failed_cases"] = ";".join(k for k,v in r["items"].items() if v["outcome"] != "passed")
        row["violations"] = ";".join(r["violations"])
        if any(resp["model"] != config["model"] for resp in responses):
            raise ValueError(f"{task.name}: response model mismatch")
        reasoning = sum((u.get("completion_tokens_details") or {}).get("reasoning_tokens", 0)
                        for u in usage)
        if reasoning != r["reasoning_tokens"] or reasoning > r["completion_tokens"]:
            raise ValueError(f"{task.name}: inconsistent reasoning token accounting")
        row["reasoning_tokens"] = reasoning
        row["length_stops"] = sum(resp["choices"][0]["finish_reason"] == "length"
                                  for resp in responses)
        for key, subgroups in dimensions.items():
            subgroups[row[key]].append(int(r["passed"]))
        rows.append(row)
    summary = dict(model=config["model"],
                   tasks=group([int(r["passed"]) for r in rows]),
                   hidden_cases=group([v for cases in labels.values() for v in cases]),
                   diagnostics={k:group(v) for k,v in labels.items()},
                   stop=dict(Counter(row["stop"] for row in rows)),
                   totals={k:sum(row[k] for row in rows) for k in
                           ("prompt_tokens","completion_tokens","turns","tools")},
                   mean_seconds=round(mean(r["agent_seconds"] for r in rows), 3))
    for key, subgroups in dimensions.items():
        summary[key] = {k: group(v) for k, v in subgroups.items()}
    summary["case_groups"] = {k: group(v) for k, v in tiers.items()}
    summary["mini_swe_agent"] = mini
    summary["reasoning_effort"] = config["api"]["reasoning_effort"]
    summary["totals"]["reasoning_tokens"] = sum(r["reasoning_tokens"] for r in rows)
    summary["totals"]["length_stops"] = sum(r["length_stops"] for r in rows)
    (folder/"summary.json").write_text(json.dumps(summary, indent=2)+"\n")
    with (folder/"summary.csv").open("w", newline="", encoding="utf8") as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(json.dumps(summary,indent=2))
    for row in rows:
        if not row["passed"]:
            print(row["task_id"],row["stop"],row["failed_cases"],row["violations"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    analyze(parser.parse_args().folder)
