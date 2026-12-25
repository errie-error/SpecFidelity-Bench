import pytest

from src.engine import Studio
from src.model import Choice, Job, Rule
from src.policy import Policy

from src.replay import replay, transitions


@pytest.mark.regression
def test_card_precedes_preview():
    policy = Policy([" hide | blue | preview | N "])
    assert policy.decide(Job("1", "blue", "preview")) == Choice(False, "listed", "hide")
    assert policy.export() == ["hide|blue|preview|deny"]


@pytest.mark.regression
def test_team_allowance():
    studio = Studio(["a|blue|draw|Y"], {"limit": 1})
    events = studio.run([Job("x", "blue", "draw"), Job("y", "blue", "draw")])
    assert [event["allowed"] for event in events] == [True, False]
    assert studio.report("blue")["remaining"] == 0


@pytest.mark.regression
def test_replay_diff():
    records = [dict(ticket="t", team="pink", tool="ink")]
    old = replay(records, ["x|pink|ink|Y"])
    new = replay(records, ["x|pink|ink|N"])
    assert transitions(old, new) == {((True, "listed"), (False, "listed")): 1}
