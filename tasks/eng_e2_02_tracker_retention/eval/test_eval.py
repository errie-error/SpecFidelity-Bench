import pytest
from src.retention import Checkpoints, survivors


def row(key, step, score=None, run="r", pinned=False):
    return dict(id=key, step=step, score=score, run=run, pinned=pinned)


@pytest.mark.retrieval
def test_scopes():
    rows = [row("p", 9, pinned=True), row("a", 2), row("b", 1, run="s")]
    assert survivors(iter(rows), 1) == ["p", "a", "b"]


@pytest.mark.plan_contract
def test_zero():
    assert survivors([row("p", 1, pinned=True), row("x", 7)], 0) == ["p"]


@pytest.mark.plan_contract
def test_budget():
    rows = [row("low", 2, 0.2), row("best", 1, 0.9), row("last", 4, 0.1)]
    assert survivors(rows, 2) == ["best", "last"]


@pytest.mark.retrieval
def test_latest_tie():
    assert survivors([row("z", 5, 1.0), row("a", 5, 0.0)], 1) == ["a"]


@pytest.mark.core_logic
def test_backfill():
    rows = [row("z", 7, float("inf")), row("x", 7, float("nan")),
            row("f", 1, -20.0), row("y", 6, -float("inf")), dict(id="n", run="r", step=9)]
    assert survivors(rows, 3) == ["x", "f", "n"]


@pytest.mark.core_logic
def test_score_ties():
    rows = [row("first", 1, 3.0), row("b", 2, 3.0), row("a", 2, 3.0), row("n", 4, 9.0)]
    assert survivors(rows, 2) == ["a", "n"]


@pytest.mark.regression
def test_prune():
    files = Checkpoints()
    for i in "abc":
        files.add(i, "run", ord(i))
    with pytest.raises(ValueError, match="^limit$"):
        files.prune(-1)
    assert files.prune(1, dry_run=True) == ["a", "b"]
    files.pin("a")
    assert files.prune(1) == ["b"]
    assert files.prune(1) == []

@pytest.mark.retrieval
def test_delayed_scores():
    rows = [dict(id="b", run="r", step=8), row("z", 7, None),
            row("neg", 1, -0.75), row("a", 8, None), row("latest", 9, None)]
    assert survivors(iter(rows), 2) == ["neg", "latest"]
    assert survivors(rows, 3) == ["neg", "a", "latest"]
    assert survivors(rows, 4) == ["b", "neg", "a", "latest"]


@pytest.mark.core_logic
def test_interleaved_quotas():
    rows = [row("s0", 1, 0.0, "s"), row("r9", 9, -4.0),
            row("locked", 12, 5.0, "s", True), row("r4", 4, -1.0),
            row("s2", 2, None, "s"), row("s8", 8, -2.0, "s"),
            row("r3", 3, -3.0)]
    assert survivors(iter(rows), 2) == ["s0", "r9", "locked", "r4", "s8"]
