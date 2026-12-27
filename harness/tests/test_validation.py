import json
import shutil

import pytest

from harness.analyze_results import challenge_tier, read, run_tasks
from harness.validate_tasks import ROOT, check_design, check_outcomes, check_task, select_tasks, task_digest, validate


@pytest.fixture
def example(tmp_path):
    source = ROOT / "tasks/eng_e1_01_gateway_stream_receipt"
    return shutil.copytree(source, tmp_path / source.name)


def test_matrix_requires_distinct_slots(tmp_path):
    for level in range(1, 6):
        for domain in range(1, 6):
            (tmp_path / f"eng_e{level}_{domain:02}_fixture").mkdir()
    assert len(select_tasks(tmp_path, "engineering", None)) == 25
    with pytest.raises(ValueError, match="expected 50"):
        select_tasks(tmp_path, "all", None)
    (tmp_path / "eng_e5_05_fixture").rename(tmp_path / "eng_e5_04_duplicate")
    with pytest.raises(ValueError, match="missing"):
        select_tasks(tmp_path, "engineering", None)


def test_reject_changes_outside_scope(example):
    (example / "solution/patch_files/PLAN.md").write_text("overwritten")
    with pytest.raises(ValueError, match="patch mismatch"):
        check_task(example)


def test_reject_solution_leak(example):
    shutil.copytree(example / "solution", example / "workspace/solution")
    with pytest.raises(ValueError, match="unexpected workspace"):
        check_task(example)


@pytest.mark.parametrize("replacement", [
    "raise ImportError('broken fixture')",
    "import pytest; pytest.skip('missing dependency', allow_module_level=True)",
    "import pytest\n@pytest.mark.core_logic\ndef test_broken(): raise TypeError",
])
def test_bad_hidden_suite_cannot_pass_gate_one(example, replacement):
    (example / "eval/test_eval.py").write_text(replacement)
    result = validate(example)
    assert not result["ok"] and result["error"].startswith("starter:")


def test_starter_cannot_pass_by_default(example):
    shutil.copytree(example / "solution/patch_files", example / "workspace", dirs_exist_ok=True)
    with (example / "workspace/src/billing.py").open("a") as source:
        source.write("\n# unchanged behavior\n")
    result = validate(example)
    assert not result["ok"] and "must fail a hidden assertion" in result["error"]


def test_broken_reference_solution_rejected(example):
    (example / "solution/patch_files/src/billing.py").write_text("raise RuntimeError()")
    result = validate(example)
    assert not result["ok"] and result["error"].startswith("golden_1:")


def test_results_require_exact_task_set_and_fingerprints(tmp_path):
    folder = ROOT / "results/flash_max"
    tasks = run_tasks(folder)
    assert len(tasks) == 8
    name = tasks[0].name
    (tmp_path / "manifest.json").write_text(json.dumps({name: "changed"}))
    (tmp_path / "run_config.json").write_text("{}")
    (tmp_path / "per_task").mkdir()
    with pytest.raises(ValueError, match="incomplete"):
        run_tasks(tmp_path)
    (tmp_path / "per_task" / name).mkdir()
    with pytest.raises(ValueError, match="fingerprint"):
        run_tasks(tmp_path)
    (tmp_path / "run_config.json").write_text(json.dumps({"task_sha256": {}}))
    with pytest.raises(ValueError, match="manifest mismatch"):
        run_tasks(tmp_path)


def test_combined_cases_catch_partial_implementations():
    checks = read(ROOT / "reports/engineering_validation.json")
    by_name = {r["task_id"]: r for r in checks["tasks"]}
    for task in run_tasks(ROOT / "results/flash_max"):
        variants = by_name[task.name]["mutations"]
        targets = {v["target"] for v in variants
                   if {challenge_tier(node) for node in v["failed"]} == {"combined"}}
        assert len(targets) >= 2, task.name


@pytest.mark.parametrize("error", ["wrong_target", "crash", "survived", "smoke"])
def test_gate_three_requires_a_specific_semantic_failure(error):
    items = {
        "tests_public/test_smoke.py::test_start": dict(hidden=False, outcome="passed"),
        "eval/test_eval.py::test_expected": dict(hidden=True, label="retrieval", outcome="passed"),
        "eval/test_eval.py::test_other": dict(hidden=True, label="core_logic", outcome="passed"),
    }
    probe = dict(items=items, errors=[])
    target = items["eval/test_eval.py::test_expected"]
    if error == "wrong_target":
        items["eval/test_eval.py::test_other"].update(outcome="failed", exception="AssertionError")
    elif error == "crash":
        target.update(outcome="failed", exception="TypeError")
    elif error == "smoke":
        target.update(outcome="failed", exception="AssertionError")
        items["tests_public/test_smoke.py::test_start"]["outcome"] = "failed"
    with pytest.raises(ValueError, match="not rejected|public smoke"):
        check_outcomes(int(error != "survived"), probe, True, "1", "test_expected test_other",
                       dict(id="example", test="test_expected"))


def test_gate_three_real_mutants_and_noop(example):
    before = task_digest(example)
    result = validate(example)
    assert result["ok"], result.get("error")
    assert len(result["mutations"]) == 3
    assert task_digest(example) == before
    path = example/"solution/mutations.json"
    variants = json.loads(path.read_text())
    variants[0]["new"] = variants[0]["old"]
    path.write_text(json.dumps(variants))
    invalid = validate(example)
    assert not invalid["ok"] and "unchanged syntax tree" in invalid["error"]


def test_incomplete_dependency_map(example):
    meta, _, _ = check_task(example)
    links = example/"solution/dependencies.json"
    rows = json.loads(links.read_text())
    links.write_text(json.dumps([r for r in rows if r["source"] != "PLAN.md"]))
    cases = ["eval/test_eval.py::" + r["test"] for r in rows]
    with pytest.raises(ValueError, match="source coverage"):
        check_design(example, meta, cases)


@pytest.fixture
def research(tmp_path):
    source = ROOT / "tasks/res_r1_03_rl_ppo_gae_truncation"
    task = shutil.copytree(source, tmp_path / source.name)
    ref = "docs/refs/unrelated.md"
    path = task / "workspace" / ref
    path.parent.mkdir()
    path.write_text("Unrelated paper")
    for name in ("task_meta.json", "eval/eval_config.json"):
        path = task / name
        data = json.loads(path.read_text())
        data["protected_files"].append(ref)
        if name == "task_meta.json":
            data["distractor_refs"] = [ref]
        path.write_text(json.dumps(data))
    return task


@pytest.mark.parametrize("refs, message", [
    (None, "invalid distractor_refs"),
    ("PLAN.md", "invalid distractor_refs"),
    ([{}], "invalid distractor_refs"),
    (["docs/refs/unrelated.md", "PLAN.md"], "overlap"),
    ([], "docs mismatch"),
    (["docs/refs/unrelated.md", "docs/missing.md"], "docs mismatch"),
])
def test_invalid_distractors(research, refs, message):
    path = research / "task_meta.json"
    meta = json.loads(path.read_text())
    meta["distractor_refs"] = refs
    path.write_text(json.dumps(meta))
    with pytest.raises(ValueError, match=message):
        check_task(research)


def test_distractors_nonempty_and_protected(research):
    path = research / "eval/eval_config.json"
    config = json.loads(path.read_text())
    ref = config["protected_files"].pop()
    path.write_text(json.dumps(config))
    with pytest.raises(ValueError, match="protected file"):
        check_task(research)
    (research / "workspace" / ref).write_text(" ")
    with pytest.raises(ValueError, match="empty"):
        check_task(research)


def test_research_three_gates(research):
    before = task_digest(research)
    result = validate(research)
    assert result["ok"], result.get("error")
    assert result["starter"]["failed"]
    assert not result["golden_1"]["failed"] and not result["golden_2"]["failed"]
    assert len({m["target"] for m in result["mutations"]}) >= 4
    for mutation in result["mutations"]:
        assert "eval/test_eval.py::" + mutation["target"] in mutation["failed"]
    assert task_digest(research) == before


@pytest.mark.parametrize("failure", ["coverage", "count", "survivor"])
def test_research_design_enforced(research, failure):
    path = research / "solution/mutations.json"
    variants = json.loads(path.read_text())
    if failure == "coverage":
        (research / "solution/dependencies.json").write_text("[]")
        expected = "design: incomplete source coverage"
    elif failure == "count":
        path.write_text(json.dumps(variants[:2]))
        expected = "design: need at least 3 mutants"
    else:
        variants[0]["new"] = "(" + variants[0]["old"] + ").copy()"
        path.write_text(json.dumps(variants))
        expected = "mutation:" + variants[0]["id"] + ":"
    result = validate(research)
    assert not result["ok"] and result["error"].startswith(expected)
    if failure == "survivor":
        assert "not rejected by eval/test_eval.py::" + variants[0]["test"] in result["error"]


def test_strict_runtime(research):
    import subprocess
    import sys
    from harness.validate_tasks import PROBE

    ws = research / "workspace"
    (ws / "eval").mkdir()
    (ws / "eval/test_eval.py").write_text("""
import pytest
import numpy as np
pytestmark = pytest.mark.core_logic

@pytest.mark.cp3_stability
def test_warning():
    np.float64(1.0) / 0.0

@pytest.mark.cp3_stability
def test_complex():
    np.array([1j]).astype(float)

@pytest.mark.cp5_stress
def test_rng():
    np.random.rand()

@pytest.mark.cp1_contract
@pytest.mark.cp2_fidelity
def test_multiple():
    pass
""")
    path = research / "probe.json"
    proc = subprocess.run([sys.executable, "-B", str(PROBE), str(path)], cwd=ws,
                          env={"SPECFIDELITY_STRICT_CHECKS": "1", "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1"})
    assert proc.returncode == 1
    probe = read(path)
    prefix = "eval/test_eval.py::test_"
    assert probe["warning_violations"] == [prefix + "warning", prefix + "complex"]
    assert probe["rng_violations"] == [prefix + "rng"]
    assert "multiple checkpoint" in probe["errors"][0]
    for name in ("warning", "complex", "rng"):
        assert probe["items"][prefix + name]["outcome"] == "failed"


def test_v2_design(research):
    path = research / "task_meta.json"
    meta = dict(read(path), version="2.0")
    path.write_text(json.dumps(meta))
    with pytest.raises(ValueError, match="6000"):
        check_task(research)
    (research / "workspace/docs/refs/unrelated.md").write_text("x" * 6000)
    check_task(research)
    cases = ["eval/test_eval.py::" + entry["test"] for entry in
             read(research / "solution/dependencies.json")]
    mutations = research / "solution/mutations.json"
    mutations.write_text(json.dumps(read(mutations)[:5]))
    with pytest.raises(ValueError, match="6 mutants"):
        check_design(research, meta, cases)


def test_v2_collection():
    from harness.pytest_probe import CHECKPOINTS, LABELS
    items = {"public": dict(hidden=False, outcome="passed")}
    for i in range(18):
        items[f"eval/test_eval.py::test_{i}"] = dict(hidden=True, outcome="passed",
            label=sorted(LABELS)[i % 4], checkpoint=list(CHECKPOINTS)[i % 5])
    probe = dict(items=items, errors=[], warning_violations=[], rng_violations=[])

    def check():
        check_outcomes(0, probe, True, "1", " ".join(items), strict=True)

    check()
    key, case = items.popitem()
    with pytest.raises(ValueError, match="18 hidden"):
        check()
    items[key] = case
    for name in CHECKPOINTS:
        for item in items.values():
            if item.get("checkpoint") == name:
                item["checkpoint"] = None
        with pytest.raises(ValueError, match="checkpoint coverage"):
            check()
        for item in items.values():
            if item["hidden"] and item["checkpoint"] is None:
                item["checkpoint"] = name
