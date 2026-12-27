"""Generate both catalogs from a complete validation report."""
import json

from harness.analyze_results import read
from harness.engineering_catalog import render as render_track
from harness.validate_tasks import ROOT, require, select_tasks


def render(root=ROOT):
    reports = root / "reports"
    checks = read(reports / "all_validation.json")
    tasks = select_tasks(root / "tasks", "all", None)
    require(checks["scope"] == "all" and checks["passed"] == len(checks["tasks"]) == 50
            and {r["task_id"] for r in checks["tasks"] if r["ok"]} == {t.name for t in tasks},
            "incomplete all-track validation")
    for track, prefix in (("engineering", "eng_"), ("research", "res_")):
        subset = [r for r in checks["tasks"] if r["task_id"].startswith(prefix)]
        report = dict(checks, scope=track, passed=len(subset), tasks=subset)
        render_track(root, track, report)
        if track == "research":
            (reports / "research_validation.json").write_text(
                json.dumps(report, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    render()
