import pytest
from src.graph import Graph
from src.cancel import cancel

g = Graph([{"id":"z","needs":["b","a"]}, {"id":"x","shield":True},
           {"id":"a","needs":["x"],"shield":True}, {"id":"b","needs":["x"]},
           {"id":"u","needs":["a"]}])


@pytest.mark.plan_contract
def test_grace():
    s = dict.fromkeys(g.jobs, "running")
    assert cancel(g, s, "b") == ["b", "z"]
    assert s["b"] == s["z"] == "draining"


@pytest.mark.retrieval
def test_alternate():
    for shielded in ("retry", "running", "draining", "cancelled"):
        s = dict.fromkeys(g.jobs, "retry")
        s["a"] = shielded
        assert cancel(g, s, "x") == ["x", "b", "z"]
        assert s == dict(x="cancelled", a=shielded, b="cancelled", z="cancelled", u="retry")


@pytest.mark.core_logic
def test_closed():
    for state in ("ok","cached","failed","skipped"):
        s = dict.fromkeys(g.jobs, "pending")
        s["b"] = state
        assert cancel(g, s, "x") == ["x"]
        assert s["b"] == state and s["z"] == "pending"
        assert cancel(g, s, "b") == []


@pytest.mark.plan_contract
def test_repair():
    s = dict.fromkeys(g.jobs, "pending")
    s.update(x="cancelled", b="draining")
    assert cancel(g, s, "x") == ["z"]
    assert cancel(g, s, "x") == []
    assert s["b"] == "draining"


@pytest.mark.plan_contract
def test_unknown():
    s = dict.fromkeys(g.jobs, "pending")
    with pytest.raises(ValueError, match="^UNKNOWN$"):
        cancel(g, s, "q")
    assert s == dict.fromkeys(g.jobs, "pending")


@pytest.mark.regression
def test_diamond():
    dag = Graph([{"id":"d","needs":["l","r"]}, {"id":"r","needs":["p"]},
                 {"id":"l","needs":["p"]}, {"id":"p"}, {"id":"side"}])
    s = dict.fromkeys(dag.jobs, "pending")
    assert cancel(dag, s, "p") == ["p","r","l","d"]
    assert s["side"] == "pending"

@pytest.mark.retrieval
def test_relay_without_rewrite():
    class Watched(dict):
        def __setitem__(self, key, value):
            writes.append((key, value))
            super().__setitem__(key, value)

    dag = Graph([{"id": "head", "shield": True},
                 {"id": "mid", "needs": ["head"]},
                 {"id": "leaf", "needs": ["mid"]}])
    for start, mid in (("draining", "cancelled"), ("cancelled", "draining")):
        writes = []
        states = Watched(head=start, mid=mid, leaf="retry")
        assert cancel(dag, states, "head") == ["leaf"]
        assert states == {"head": start, "mid": mid, "leaf": "cancelled"}
        assert writes == [("leaf", "cancelled")]
        assert cancel(dag, states, "head") == []
        assert writes == [("leaf", "cancelled")]
