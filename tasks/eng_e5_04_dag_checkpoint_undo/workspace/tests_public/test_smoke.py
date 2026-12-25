import pytest
from src.runner import Runner
from src.ledger import Ledger
from src.cancel import cancel


@pytest.mark.regression
def test_resume_sum():
    jobs = [{"id": "b", "needs": ["a"], "op": "sum", "value": 5}, {"id": "a"}]
    r = Runner(jobs, cache={"a": 2})
    assert r.step()
    resumed = Runner(jobs, snapshot=r.log.dump())
    assert resumed.run() == {"a": "cached", "b": "ok"}
    assert resumed.log.inputs(["b"]) == {"b": 7}


@pytest.mark.regression
def test_worker_and_operator():
    r = Runner([{"id": "a"}, {"id": "b", "needs": ["a"]}])
    log = Ledger(r.graph.order)
    assert log.apply("k", "a", "start")["state"] == "running"
    assert cancel(r.graph, log.states, "b") == ["b"]
    assert log.counts() == {"running": 1, "cancelled": 1}


@pytest.mark.regression
def test_retry_budget():
    r = Runner([{"id": "x", "op": "fail", "value": "offline"}], {"retries": 1})
    assert r.run() == {"x": "failed"}
    assert r.report() == {"remaining": 0, "attempts": 2, "errors": {"x": "offline"}}


@pytest.mark.regression
def test_cycle():
    with pytest.raises(ValueError, match="cycle"):
        Runner([{"id": "loop", "needs": ["loop"]}])
