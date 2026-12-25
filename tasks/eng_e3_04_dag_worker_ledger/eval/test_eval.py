import pytest
from src.ledger import Ledger

def reject(log, code, *args):
    with pytest.raises(ValueError) as error:
        log.apply(*args)
    assert error.value.args == (code,)


@pytest.mark.core_logic
def test_edge_matrix():
    paths = {"pending":[], "running":["start"], "failed":["start","fail"],
             "retry":["start","fail","retry"], "ok":["start","finish"], "cancelled":["cancel"]}
    for state, path in paths.items():
        for event, dest, origins in [
            ("start","running",{"pending","retry"}), ("finish","ok",{"running"}),
            ("fail","failed",{"running"}), ("retry","retry",{"failed"}),
            ("cancel","cancelled",{"pending","running","retry"})]:
            l = Ledger(["x"])
            for e in path:
                l.apply(e, "x", e)
            if state in origins:
                assert l.apply("k","x",event)["state"] == dest
                assert l.states == {"x":dest}
            else:
                reject(l,"TRANSITION","k","x",event)
                assert l.states == {"x":state}


@pytest.mark.plan_contract
def test_priority():
    l = Ledger(["x","y"])
    l.apply("a","x","start")
    for k in ("  ", None, 1):
        reject(l,"KEY",k,"?","?")
    for pair in [("?","?"),("x","?"),("y","start")]:
        reject(l,"CONFLICT","a",*pair)
    reject(l,"NODE","b","?","?")
    reject(l,"EVENT","b","x","?")


@pytest.mark.plan_contract
def test_atomic():
    l = Ledger(["x"])
    reject(l,"TRANSITION","k","x","finish")
    assert l.since(0) == []
    assert l.apply("k","x","cancel") == dict(seq=1,node="x",event="cancel",state="cancelled")


@pytest.mark.retrieval
def test_literal():
    l = Ledger(["x"])
    l.apply(" a","x","start")
    assert l.apply("a","x","finish")["seq"] == 2
    assert l.counts() == {"ok":1}


@pytest.mark.retrieval
def test_old_receipt():
    l = Ledger(["x"])
    for i,e in enumerate(["start","fail","retry","start","finish"]):
        l.apply(str(i),"x",e)
    assert l.apply("1","x","fail") == dict(seq=2,node="x",event="fail",state="failed")
    assert l.states == {"x":"ok"} and len(l.since(0)) == 5


@pytest.mark.regression
def test_subscription():
    l = Ledger(["a","b"])
    l.apply("z","b","start")["seq"] = 99
    l.apply("x","a","start")
    l.apply("y","b","finish")
    l.since(0)[1].clear()
    assert [r["seq"] for r in l.since(0)] == [1,2,3]
    assert [r["node"] for r in l.since(1)] == ["a","b"]
    assert l.counts() == {"ok":1,"running":1}


@pytest.mark.regression
def test_shared_states():
    l = Ledger(["x"])
    l.states["x"] = "cancelled"
    l.counts().clear()
    assert l.counts() == {"cancelled":1}
    assert l.since(0) == []
    reject(l,"TRANSITION","k","x","start")

@pytest.mark.retrieval
def test_replay_isolation():
    log = Ledger(["n"])
    first = log.apply("a", "n", "start")
    last = log.apply("b", "n", "finish")
    replay = log.apply("a", "n", "start")
    assert replay == first
    replay["state"] = "cancelled"
    replay["seq"] = 90
    assert log.apply("a", "n", "start") == first
    assert log.since(-1) == [first, last]
    assert log.since(2) == []
    assert log.states == {"n": "ok"}
    assert log.counts() == {"ok": 1}
