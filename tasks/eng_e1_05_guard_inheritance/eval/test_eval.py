import pytest

from src.engine import Studio
from src.model import Choice, Job, Rule
from src.policy import Policy

from src.match import select
from src.table import load


@pytest.mark.retrieval
def test_ancestors():
    p = Policy(["w|*|**|N", "n|art|**|Y", "m|art/a|ink|N"])
    assert [p.decide(Job("t", team, "ink")).key for team in
            ["art/ab", "art/a/c", "Art/a"]] == ["n", "m", "w"]


@pytest.mark.retrieval
def test_tail_sizes():
    p = Policy(["x|a|pen.*|Y", "y|a|pen.**|N"])
    assert [p.decide(Job("t", "a", tool)).key for tool in
            ["pen", "pen.a", "pen.a.b", "Pen.a"]] == ["y", "x", "y", None]


@pytest.mark.plan_contract
def test_distance_first():
    p = Policy(["r|a|x.y|N", "m|a/b|**|Y", "z|a/b/c|other|N"])
    assert p.decide(Job("1", "a/b/c", "x.y")) == Choice(True, "listed", "m")


@pytest.mark.core_logic
def test_literal_count():
    rows = ["x|a|pen.*|N", "y|a|pen.dot.**|Y"]
    j = Job("t", "a", "pen.dot")
    assert Policy(rows).decide(j).key == "y"
    assert Policy(rows + ["z|a|pen.dot|N"]).decide(j).key == "z"


@pytest.mark.core_logic
def test_tie():
    rules = load(["a|*|*|Y", "b|*|*|N", "c|*|*|N"])
    assert select(iter(rules), Job("q", "red", "ink")) == Choice(False, "listed", "b")


@pytest.mark.regression
def test_fallback():
    j = Job("q", "red", "preview")
    assert select(load(["r|red|preview.x|N"]), j) is None
    assert Policy().decide(j) == Choice(True, "sample")

@pytest.mark.core_logic
def test_grandparent_before_global():
    policy = Policy(["all|*|ink.dot|N", "near|art/red|cut|N", "root|art|ink.*|Y"])
    job = Job("q", "art/red/east", "ink.dot")
    assert policy.decide(job) == Choice(True, "listed", "root")
