import pytest

from src.engine import Studio
from src.model import Choice, Job, Rule
from src.policy import Policy

from src.defaults import fallback


@pytest.mark.retrieval
def test_alias_cost():
    assert fallback(Job("1", "lab/z", "sheet", "draft", 2)) == Choice(True, "trial")
    assert fallback(Job("2", "lab/z", "proof", "draft", 3)) == Choice(False, "heavy")


@pytest.mark.retrieval
def test_demo_scope():
    assert [fallback(Job("1", team, "proof", "draft")).reason for team in
            ("lab", "lab/", "lab/demo", "lab/demo/a", "Lab/a")] == [
                "unlisted", "unlisted", "unlisted", "trial", "unlisted"]


@pytest.mark.plan_contract
def test_freeze_clock():
    assert [fallback(Job("1", "lab/z", "sheet", "draft", 1, t)).reason
            for t in (19, 20, 45, 46)] == ["trial", "frozen", "frozen", "trial"]


@pytest.mark.core_logic
def test_reason_order():
    for team, album, why in [("lab/demo", "draft", "unlisted"), ("lab/x", "open", "unlisted"),
                             ("lab/x", "draft", "frozen")]:
        assert fallback(Job("1", team, "proof", album, 9, 20)) == Choice(False, why)


@pytest.mark.plan_contract
def test_preview_exemption():
    assert fallback(Job("1", "x", "thumb", units=2, tick=20)) == Choice(True, "sample")
    assert fallback(Job("1", "x", "preview", units=3, tick=21)) == Choice(False, "heavy")
    assert fallback(Job("1", "x", "thumb", "draft")) == Choice(False, "unlisted")


@pytest.mark.regression
def test_card_authority():
    j = Job("1", "x", "proof", tick=21)
    assert Policy(["p|x|proof|Y"]).decide(j) == Choice(True, "listed", "p")
    assert Policy().decide(Job("2", "x", "Thumb")) == Choice(False, "unlisted")

@pytest.mark.retrieval
def test_sheet_over_cap():
    for tool in ("sheet", "proof"):
        job = Job("print", "lab/ink", tool, "draft", units=3, tick=19)
        assert fallback(job) == Choice(False, "heavy")
