"""Render the engineering task index and an auditable source-to-test table."""
import csv

from harness.analyze_results import read
from harness.validate_tasks import ROOT, require, select_tasks, task_digest


def render(root=ROOT):
    reports = root / "reports"
    checks = read(reports / "engineering_validation.json")
    require(checks["passed"] == 25 and checks["scope"] == "engineering", "incomplete validation")
    validated = {r["task_id"]: r for r in checks["tasks"]}
    rows, links, inventory = [], [], []
    for task in select_tasks(root / "tasks", "engineering", None):
        meta = read(task / "task_meta.json")
        result = validated[task.name]
        require(result["ok"] and result["version"] == meta["version"], "stale fixture validation")
        starter = result["starter"]
        mutants = read(task / "solution/mutations.json")
        require([v["id"] for v in mutants] == [v["id"] for v in result["mutations"]], "stale mutants")
        prefix = f"../tasks/{task.name}"
        rows.append(f"| {meta['sub_dimension'][:2]} | `{meta['domain']}` | [{meta['title']}]({prefix}/prompt.md) "
                    f"| {meta['difficulty']} | {starter['public']} | {starter['hidden']} "
                    f"| {len(starter['failed'])} | [条款]({prefix}/solution/traceability.md) · "
                    f"[变体]({prefix}/solution/mutations.json) |")
        for item in read(task / "solution/dependencies.json"):
            links.append({"task_id": task.name, **item})
        inventory.append(dict(task_id=task.name, version=meta["version"], sha256=task_digest(task),
                              docs=len(meta["source_refs"])-1, public=starter["public"],
                              hidden=starter["hidden"], mutants=len(mutants), review=meta["review_status"]))
    title = """# 工程题索引

点击题名查看任务。初始失败数指起始代码未通过的隐藏用例数。
[规范与测试映射](../reports/engineering_dependencies.csv) · [题目清单](../reports/engineering_manifest.csv)

| 层级 | 基座 | 题面 | 难度 | 公开 | 隐藏 | 初始失败 | 验收依据 |
|---|---|---|---|---:|---:|---:|---|
"""
    (root/"docs/engineering_tasks.md").write_text(title + "\n".join(rows) + "\n", encoding="utf-8")
    for name, data in (("dependencies", links), ("manifest", inventory)):
        with (reports/f"engineering_{name}.csv").open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(data[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(data)
    print(len(rows), "tasks;", len(links), "document-to-test mappings")


if __name__ == "__main__":
    render()
