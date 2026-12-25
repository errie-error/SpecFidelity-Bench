import pytest
from src.policy import decide as d


@pytest.mark.retrieval
def test_still_retrying():
    for mode in ("failure", "settled", "success"):
        assert d({"when": mode}, {"a":"failed", "b":"retry"}, 20) == "wait"


@pytest.mark.retrieval
def test_failure_class():
    p = {"x":"timed_out", "y":"cancelled", "z":"skipped"}
    assert d({"when":"failure"}, p, 9) == "skip"
    assert d({"when":"settled"}, p, 9) == "run"


@pytest.mark.core_logic
def test_alarm():
    j = {"when":"failure", "timeout":7}
    p = {"bad":"failed", "hit":"cached"}
    assert [d(j, p, t) for t in (6, 7, 8)] == ["run", "timeout", "timeout"]


@pytest.mark.plan_contract
def test_zero():
    for state in ("running", "failed", "ok"):
        assert d({"timeout":0}, {"x":state}, 0) == "timeout"


@pytest.mark.core_logic
def test_roots():
    assert [d({"when": w, "timeout":None}, {}, 99) for w in
            ("success", "failure", "settled")] == ["run", "skip", "run"]


@pytest.mark.regression
def test_legacy_gate():
    j, p = {}, {"a":"cached", "b":"ok"}
    assert d(j, p, 100) == "run"
    assert j == {} and p == {"a":"cached", "b":"ok"}
    assert d({}, {"x":"skipped"}, 0) == "skip"

@pytest.mark.plan_contract
def test_positive_deadline_live():
    for mode in ("success", "failure", "settled"):
        for live in ("pending", "running", "retry"):
            job = {"when": mode, "timeout": 12}
            parents = {"bad": "failed", "busy": live}
            assert [d(job, parents, age) for age in (11, 12, 19)] == [
                "wait", "timeout", "timeout"
            ]
            assert job == {"when": mode, "timeout": 12}
            assert parents == {"bad": "failed", "busy": live}
