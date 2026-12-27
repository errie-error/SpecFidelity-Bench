import csv
import importlib.util
import io
import json
import os
from pathlib import Path
import shutil
import time
import urllib.error
import urllib.request

import pytest

from harness import analyze_results as analysis, catalog, grading, replay_mini, run_baseline
from harness.agent_adapters import (GoldenAdapter, StarterAdapter, CLIAgentAdapter,
                                    OpenAIMiniAdapter, cli_agent)
from harness.validate_tasks import ROOT, select_tasks, task_digest

TASKS = select_tasks(ROOT / "tasks", "all", None)
PAIR = [TASKS[0], TASKS[25]]


def test_catalog(tmp_path):
    assert len(TASKS) == 50
    (tmp_path / "tasks").symlink_to(ROOT / "tasks")
    (tmp_path / "reports").mkdir()
    (tmp_path / "docs").mkdir()
    shutil.copy(ROOT / "reports/all_validation.json", tmp_path / "reports")
    catalog.render(tmp_path)
    for track in ("research", "engineering"):
        for name in (f"docs/{track}_tasks.md", f"reports/{track}_dependencies.csv",
                     f"reports/{track}_manifest.csv"):
            assert (tmp_path / name).read_bytes() == (ROOT / name).read_bytes()
        with (tmp_path / name).open() as f:
            assert len(list(csv.DictReader(f))) == 25
    assert analysis.read(tmp_path / "reports/research_validation.json")["passed"] == 25
    index = (tmp_path / "docs/research_tasks.md").read_text()
    for task in TASKS[25:]:
        meta = analysis.read(task / "task_meta.json")
        assert meta["paper_ref"] in index and meta["reference_repo"] in index


def test_references(tmp_path):
    for task in TASKS:
        ws = shutil.copytree(task / "workspace", tmp_path / task.name)
        before = task_digest(ws)
        assert StarterAdapter().run(task, ws, "", 0).exit_status == "Submitted"
        assert task_digest(ws) == before
        result = GoldenAdapter().run(task, ws, "", 0)
        assert result.turns == 1 and result.prompt_tokens == 0
        assert task_digest(ws) != before


def local_command(argv, workspace, prompt):
    return [s.replace("/work", str(workspace)).replace("/prompt.md", str(prompt)) for s in argv]


def test_cli(tmp_path, monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "should-never-appear")
    monkeypatch.setattr(cli_agent, "sandbox", local_command)
    ws = shutil.copytree(PAIR[0] / "workspace", tmp_path / "ws")
    adapter = CLIAgentAdapter("""/usr/bin/python3 -c 'import os,sys,pathlib;
assert "OPENAI_API_KEY" not in os.environ;
assert not os.path.exists("eval") and not os.path.exists("solution");
assert os.getcwd()==sys.argv[2];
print(open(sys.argv[1]).read());print("err",file=sys.stderr);
pathlib.Path("src/edited").touch()' {prompt_file} {workspace}""")
    result = adapter.run(PAIR[0], ws, "hello", time.monotonic()+5)
    assert result.exit_status == "Submitted" and (ws / "src/edited").exists()
    assert [m["content"].strip() for m in result.messages] == ["hello", "err"]
    credential = CLIAgentAdapter("/usr/bin/printenv OPENAI_API_KEY", "OPENAI_API_KEY")
    event = credential.run(None, ws, "", time.monotonic()+5).messages[0]
    assert event["content"].strip() == "[REDACTED]"
    timed = CLIAgentAdapter("/usr/bin/sleep 5").run(None, ws, "", time.monotonic()+.05)
    assert timed.exit_status == "TimeExceeded"


@pytest.mark.parametrize("prune", [True, False])
def test_http(monkeypatch, tmp_path, prune):
    key = "secret-12345"
    monkeypatch.setenv("CUSTOM_KEY", key)
    adapter = OpenAIMiniAdapter("test", "https://example.org/v1", api_key_env="CUSTOM_KEY",
                                prune_reasoning_history=prune, step_limit=4)
    seen = []

    def respond(self, request, timeout):
        assert request.get_header("Authorization") == "Bearer " + key
        seen.append(json.loads(request.data)["messages"])
        i = len(seen)
        msg = dict(role="assistant", content=key, reasoning_content=f"thought{i}",
                   tool_calls=[dict(id=str(i), type="function", function=dict(
                       name="bash", arguments=json.dumps({"command": "pwd"})))])
        choice = dict(message=msg, finish_reason="length" if i == 3 else "tool_calls")
        return io.BytesIO(json.dumps(dict(id=str(i), model="test", choices=[choice],
            usage=dict(prompt_tokens=10, completion_tokens=5,
                       completion_tokens_details=dict(reasoning_tokens=2)))).encode())

    monkeypatch.setattr(urllib.request.OpenerDirector, "open", respond)
    messages = [dict(role="assistant", extra=dict(response={"id": str(i)})) for i in (1, 2)]
    adapter.request(messages, {"1": "thought1", "2": "thought2"}, time.monotonic()+5,
                    {}, urllib.request.HTTPRedirectHandler())
    expected = ["thought2"] if prune else ["thought1", "thought2"]
    assert [m["reasoning_content"] for m in seen.pop() if "reasoning_content" in m] == expected
    # Optional upstream wheel lives in the separate mini venv in developer checkouts.
    for deps in ROOT.glob(".local/mini_runtime/lib/python*/site-packages"):
        monkeypatch.syspath_prepend(str(deps))
    if not importlib.util.find_spec("minisweagent"):
        return
    from harness import run_mini
    monkeypatch.setattr(run_mini, "execute", lambda *a, **kw: (0, "/work", None))
    result = adapter.run(None, tmp_path, "test", time.monotonic()+10)
    assert result.error is None
    assert result.length_stops == 1 and result.exit_status == "LimitsExceeded"
    assert result.turns == 4 and result.tools == 3 and result.reasoning_tokens == 8
    assert [m["reasoning_content"] for m in seen[2] if "reasoning_content" in m] == expected
    assert key not in json.dumps(result.messages) and "thought" not in json.dumps(result.messages)


def test_deepseek_protocol_and_retries(monkeypatch):
    monkeypatch.setenv("TEST_API_KEY", "dummy-key")
    adapter = OpenAIMiniAdapter("deepseek-flash", "https://api.deepseek.com", api_key_env="TEST_API_KEY")
    requests = []

    def respond(self, request, timeout):
        requests.append(json.loads(request.data))
        if len(requests) < 3:
            raise urllib.error.HTTPError(request.full_url, 429, "retry", None, None)
        return io.BytesIO(b"{}")

    monkeypatch.setattr(urllib.request.OpenerDirector, "open", respond)
    monkeypatch.setattr(time, "sleep", lambda _: None)
    history = [dict(role="assistant", extra={"response": {"id": i}}) for i in (1, 2)]
    adapter.request(history, {1: "a", 2: "b"}, time.monotonic()+60, {}, urllib.request.HTTPRedirectHandler())
    assert len(requests) == 3 and requests[0] == requests[1] == requests[2]
    payload = requests[0]
    assert [m["reasoning_content"] for m in payload["messages"]] == ["a", "b"]
    assert payload["thinking"] == {"type": "enabled"}
    assert payload["reasoning_effort"] == "max" and payload["max_tokens"] == 32768


def test_research_archives_cover_current_tasks_once():
    names = set()
    for run in ("flash_max_research", "flash_max_checkpoints"):
        folder = ROOT / "results" / run
        tasks = {t.name for t in analysis.run_tasks(folder)}
        assert not names.intersection(tasks)
        names.update(tasks)
        summary = analysis.analyze(folder, write=False)
        stored = analysis.read(folder / "summary.json")
        for key in ("tasks", "submitted_tasks", "hidden_cases", "checkpoints"):
            assert stored.get(key) == summary.get(key)
    assert names == {t.name for t in TASKS if t.name.startswith("res_r")}


@pytest.fixture
def probe(monkeypatch):
    refs = {r["task_id"]: r["golden_1"] for r in
            analysis.read(ROOT / "reports/all_validation.json")["tasks"]}

    def execute(ws, *, hidden, **kwargs):
        ref = refs[hidden.parent.name]
        items = {f"public{i}": dict(label=None, hidden=False, outcome="passed")
                 for i in range(ref["public"])}
        for label, count in ref["labels"].items():
            for i in range(count):
                items[f"eval::{label}{i}"] = dict(label=label, hidden=True, outcome="passed")
        report = dict(items=items, errors=[])
        if kwargs.get("strict"):
            report.update(warning_violations=[], rng_violations=[])
            for i, item in enumerate(v for v in items.values() if v["hidden"]):
                item["checkpoint"] = list(grading.CHECKPOINTS)[i % 5]
        return 0, "ok", json.dumps(report)

    monkeypatch.setattr(grading, "execute", execute)


def test_trials_analysis_replay(tmp_path, probe):
    out = tmp_path / "multi"
    args = ["--adapter", "golden", "--trials", "2", "--output", str(out)]
    for task in PAIR:
        args.extend(["--task", task.name])
    assert run_baseline.main(args) == 0
    aggregate = analysis.read(out / "summary.json")
    assert aggregate["pass@1"] == aggregate["pass^k"] == 1
    first, second = out / "trial_01", out / "trial_02"
    for task in analysis.run_tasks(first):
        assert replay_mini.replay(task, first) == task.name
        dest = first / "per_task" / task.name
        assert {p.name for p in dest.iterdir()} == {
            "trajectory.jsonl", "eval_report.json", "pytest.log", "agent_diff.patch"}
    from harness import checkpoint_eval
    checkpoint_eval.main([str(first)])
    assert analysis.read(first / "checkpoint_curve.json")["aggregate"]["final"]["submitted_pass_rate"] == 1
    analysis.main([str(first), "--plots"])
    summary = analysis.read(first / "summary.json")
    assert summary["tasks"] == summary["submitted_tasks"] == dict(passed=2, total=2, rate=1)
    for track in ("engineering", "research"):
        assert len(summary["track_diagnostics"][track]) == 4
        assert summary["track_layer"][track]["L1"]["rate"] == 1
    for name in ("track_layer_pass_rate", "diagnostic_heatmap", "domain_difficulty"):
        for ext in ("png", "pdf"):
            assert (first / "figures" / f"{name}.{ext}").stat().st_size > 1000
    analysis.main(["--compare", str(first), str(second), "--out", str(tmp_path)])
    for name in ("comparison.csv", "comparison.md", "comparison_table.tex"):
        assert "golden" in (tmp_path / name).read_text()
    with pytest.raises(SystemExit):
        run_baseline.main(args)


def test_violation_replay(tmp_path, probe, monkeypatch):
    monkeypatch.setattr(cli_agent, "sandbox", local_command)
    task = PAIR[1]
    report = run_baseline.run(task, CLIAgentAdapter("/usr/bin/touch extra"), tmp_path, 5)
    assert not report["passed"] and report["violations"] == ["extra"]
    assert replay_mini.replay(task, tmp_path) == task.name


def test_legacy(tmp_path, monkeypatch):
    folder = shutil.copytree(ROOT / "results/flash_max", tmp_path / "archive")
    summary = analysis.analyze(folder)
    assert summary["tasks"]["passed"] == 8 and summary["hidden_cases"]["passed"] == 195
    assert summary["submitted_tasks"]["passed"] == 0
    for task in analysis.run_tasks(folder):
        path = folder / "per_task" / task.name / "eval_report.json"
        report = analysis.read(path)
        monkeypatch.setattr(grading, "execute", lambda *a, **kw: (
            0, "", json.dumps(dict(items=report["items"], errors=[]))))
        assert replay_mini.replay(task, folder) == task.name
    report["prompt_tokens"] += 1
    path.write_text(json.dumps(report))
    with pytest.raises(ValueError, match="token accounting"):
        analysis.analyze(folder)


@pytest.mark.skipif(os.getenv("SPECFIDELITY_HOST_TESTS") != "1", reason="requires host namespaces")
def test_host(tmp_path):
    task = PAIR[1]
    result = run_baseline.run(task, GoldenAdapter(), tmp_path / "golden", 30)
    assert result["passed"]
    assert not run_baseline.run(task, StarterAdapter(), tmp_path / "starter", 30)["passed"]
    cli = CLIAgentAdapter("""/usr/bin/python3 -c 'import os;print(os.getcwd())'""")
    result = cli.run(task, tmp_path / "starter", "", time.monotonic()+10)
    assert result.messages[0]["content"].strip() == "/work"


def test_no_final_newline_and_protected_edit(tmp_path, probe):
    class Edit(StarterAdapter):
        def run(self, task_dir, workspace_dir, prompt_text, deadline):
            target = analysis.read(task_dir / "task_meta.json")["expected_files_modified"][0]
            (workspace_dir / target).write_text("# no newline")
            (workspace_dir / "PLAN.md").unlink()
            return super().run(task_dir, workspace_dir, prompt_text, deadline)

    task = PAIR[0]
    result = run_baseline.run(task, Edit(), tmp_path, 5)
    assert result["violations"] == ["PLAN.md"]
    assert replay_mini.replay(task, tmp_path) == task.name


def test_all_tracks_mocked(tmp_path, probe):
    out = tmp_path / "all"
    assert run_baseline.main(["--adapter", "golden", "--output", str(out)]) == 0
    summary = analysis.analyze(out)
    validated = analysis.read(ROOT / "reports/all_validation.json")["tasks"]
    assert summary["hidden_cases"]["passed"] == sum(r["golden_1"]["hidden"] for r in validated)
    assert summary["tasks"]["passed"] == 50
    for track in ("engineering", "research"):
        assert summary["track"][track]["tasks"]["passed"] == 25
        assert all(v["total"] == 5 for v in summary["track_layer"][track].values())
    target = out / "per_task" / PAIR[1].name / "trajectory.jsonl"
    target.write_text(target.read_text().replace('"turns": 1', '"turns": 2'))
    with pytest.raises(ValueError, match="inconsistent trajectory"):
        analysis.analyze(out)


@pytest.mark.parametrize("mini", [True, False])
def test_checkpoint_curve(tmp_path, monkeypatch, mini):
    from harness import checkpoint_eval as curve

    task = PAIR[0]
    folder = tmp_path / "per_task" / task.name
    folder.mkdir(parents=True)
    (tmp_path / "manifest.json").write_text(json.dumps({task.name: task_digest(task)}))
    (tmp_path / "run_config.json").write_text("{}")
    messages = [dict(role="assistant", extra=dict(actions=[dict(command=cmd)]))
                for cmd in ("inspect", "edit", "submit")]
    if mini:
        info = dict(model_stats=dict(api_calls=3), exit_status="Submitted")
        (folder / "mini.traj.json").write_text(json.dumps(dict(info=info, messages=messages)))
    else:
        messages.append(dict(event="result", turns=3, stop="Submitted"))
        (folder / "trajectory.jsonl").write_text("\n".join(map(json.dumps, messages)))

    def execute(ws, shell):
        if shell == "edit":
            (ws / "done").touch()
        return 0, "", None

    def grade(task, ws, *args):
        passed = (ws / "done").exists()
        (args[0] / "agent_diff.patch").write_text("done" if passed else "")
        return dict(passed=passed, violations=[], hidden_passed=int(passed), hidden_total=1,
                    items={"case": dict(hidden=True, checkpoint="cp1_contract",
                                        outcome="passed" if passed else "failed")})

    monkeypatch.setattr(curve, "execute", execute)
    monkeypatch.setattr(curve, "grade", grade)
    (folder / "agent_diff.patch").write_text("done")
    (folder / "eval_report.json").write_text(json.dumps(grade(task, tmp_path, tmp_path)))
    with pytest.raises(ValueError, match="trajectory replay differs"):
        curve.evaluate_task(task, tmp_path, [2])
    (tmp_path / "done").touch()
    (folder / "eval_report.json").write_text(json.dumps(grade(task, tmp_path, tmp_path)))
    curve.main([str(tmp_path), "--turns", "1", "2", "6", "--plots"])
    data = analysis.read(tmp_path / "checkpoint_curve.json")
    assert data["tasks"][0]["first_pass_turn"] == 2
    rows = data["aggregate"]
    assert rows["1"]["workspace_pass_rate"] == 0
    assert rows["2"]["workspace_pass_rate"] == rows["2"]["cp1_pass_rate"] == 1
    assert rows["2"]["submitted_pass_rate"] == 0
    assert rows["6"] == rows["final"]
    assert rows["final"]["submitted_pass_rate"] == 1
    assert (tmp_path / "checkpoint_curve.csv").stat().st_size
    for ext in ("png", "pdf"):
        assert (tmp_path / f"figures/checkpoint_progression.{ext}").stat().st_size


def test_checkpoint_analysis(tmp_path):
    folder = shutil.copytree(ROOT / "results/flash_max", tmp_path / "archive")
    path = folder / "per_task" / analysis.run_tasks(folder)[-1].name / "eval_report.json"
    report = analysis.read(path)
    cases = [v for v in report["items"].values() if v["hidden"]]
    for i, case in enumerate(cases):
        case["checkpoint"] = list(grading.CHECKPOINTS)[i % 5]
    path.write_text(json.dumps(report))
    summary = analysis.analyze(folder, plots=True)
    assert summary["checkpoints"]["mean_checkpoint_level"] == 5
    assert summary["checkpoints"]["cp1_contract"]["tasks"]["passed"] == 1
    assert "cp5" in (folder / "summary.csv").read_text().splitlines()[0]
    for ext in ("png", "pdf"):
        assert (folder / f"figures/checkpoint_funnel.{ext}").stat().st_size
    cases[1]["outcome"] = "failed"
    assert grading.checkpoint_scores(cases)[1] == 1
    report.update(passed=False, pytest_exit=1, hidden_passed=report["hidden_passed"] - 1)
    path.write_text(json.dumps(report))
    cps = analysis.analyze(folder, write=False)["checkpoints"]
    assert [cps[k]["tasks"]["passed"] for k in grading.CHECKPOINTS] == [1, 0, 1, 1, 1]
    assert [cps[k]["cumulative_tasks"]["passed"] for k in grading.CHECKPOINTS] == [1, 0, 0, 0, 0]


def test_strict_grade(tmp_path, monkeypatch):
    task = PAIR[1]
    meta = dict(analysis.read(task / "task_meta.json"), version="2.0")
    cfg = analysis.read(task / "eval/eval_config.json")
    items = {"public": dict(hidden=False, outcome="passed")}
    for checkpoint in grading.CHECKPOINTS:
        items[checkpoint] = dict(hidden=True, checkpoint=checkpoint, outcome="passed")
    probe = dict(items=items, errors=[], warning_violations=[], rng_violations=[])

    def execute(ws, *, strict, **kwargs):
        assert strict
        return 0, "", json.dumps(probe)

    monkeypatch.setattr(grading, "execute", execute)

    def grade():
        return grading.grade(task, task / "workspace", tmp_path, meta, cfg)

    result = grade()
    assert result["passed"] and result["checkpoint_level"] == 5
    for key in ("warning_violations", "rng_violations"):
        probe[key].append("cp1_contract")
        assert not grade()["passed"]
        probe[key].clear()
    items["cp3_stability"]["outcome"] = "failed"
    result = grade()
    assert not result["passed"] and result["checkpoint_level"] == 2
    assert result["checkpoints"]["cp3_stability"] == dict(passed=0, total=1, rate=0)
