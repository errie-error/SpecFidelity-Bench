import pytest

from src.engine import Studio
from src.model import Choice, Job, Rule
from src.policy import Policy

from src.journal import Journal, event

j = Job("n", "赤", "ink")
no = Choice(False, "unlisted")


@pytest.mark.retrieval
def test_nested_notes():
    notes = {"pages": [{" Author ": 1, "x_Memo": [2], "memo": 3}], "caption": None}
    row = event(Job("n", "赤", "ink", notes=notes), no)
    assert row == dict(ticket="n", team="赤", tool="ink", reason="unlisted", allowed=False,
                       key=None, notes={"pages": [{" Author ": "[隐藏]", "x_Memo": "[隐藏]",
                                                    "memo": 3}], "caption": "[隐藏]"})
    assert notes["pages"][0]["x_Memo"] == [2]


@pytest.mark.plan_contract
def test_error_priority():
    log = Journal()
    log.record(j, no)
    for bad in (Choice(1, "sample"), Choice(False, "sample", "k"), Choice(True, "limit"),
                Choice(True, "unknown"), Choice(True, "unlisted")):
        with pytest.raises(ValueError, match="^decision$"):
            log.record(j, bad)
    assert log.counts() == {"unlisted": 1}


@pytest.mark.plan_contract
def test_source_matrix():
    for bad in (Choice(False, "listed"), Choice(True, "listed", " "), Choice(False, "limit", 0),
                Choice(False, "unlisted", "x"), Choice(True, "sample", "x")):
        with pytest.raises(ValueError, match="^source$"):
            event(j, bad)
    for key in (" k ", None):
        assert event(j, Choice(False, "limit", key))["key"] == key


@pytest.mark.core_logic
def test_masked_retry():
    log = Journal()
    for n in range(2):
        row = log.record(Job("t", "x", "ink", notes={"author": n, "a": [1]}), no)
        row["notes"]["a"].clear()
    assert [r["notes"] for r in log.rows()] == [{"a": [1], "author": "[隐藏]"}]


@pytest.mark.core_logic
def test_visible_notes_conflict():
    log = Journal()
    log.record(Job("n", "赤", "ink", notes={"pages": [1]}), no)
    before = log.rows()
    assert [row["notes"] for row in before] == [{"pages": [1]}]
    with pytest.raises(ValueError, match="^conflict$"):
        log.record(Job("n", "赤", "ink", notes={"pages": [2]}), no)
    assert log.rows() == before


@pytest.mark.core_logic
def test_conflict():
    log = Journal()
    log.record(j, no)
    log.record(j, Choice(True, "listed", "p"))
    log.record(Job("n", "蓝", "dot"), no)
    with pytest.raises(ValueError, match="^conflict$"):
        log.record(Job("n", "赤", "dot"), no)
    assert log.counts() == {"unlisted": 2, "listed": 1}


@pytest.mark.regression
def test_wire_copy():
    log = Journal()
    job = Job("n", "赤", "ink", notes={"author": ["甲"]})
    for _ in range(2):
        log.record(job, Choice(True, "sample"))
    job.notes.clear()
    log.rows()[0]["notes"].clear()
    line = '{"allowed":true,"key":null,"notes":{"author":["甲"]},"reason":"sample","team":"赤","ticket":"n","tool":"ink"}'
    assert log.lines() == line + "\n" + line

@pytest.mark.core_logic
def test_equal_retry_keeps_first_snapshot():
    log = Journal()
    first = Job("same", "red", "ink", notes={"pages": [1], "caption": "甲"})
    retry = Job("same", "red", "ink", notes={"pages": [True], "caption": "乙"})
    log.record(first, no)
    row = log.record(retry, no)
    assert type(row["notes"]["pages"][0]) is int
    assert row["notes"] == {"pages": [1], "caption": "[隐藏]"}
    row["notes"]["pages"].clear()
    assert len(log.rows()) == 1
    assert log.rows()[0]["notes"]["pages"] == [1]
    assert type(log.record(retry, no)["notes"]["pages"][0]) is int
