import pytest
from copy import deepcopy
from src.catalog import Catalog, search


@pytest.mark.retrieval
def test_layers():
    c = Catalog({"a": "p", "b": "p", "c": "p"})
    c.submit("r", {"a": "s"}, {"a": "e", "b": "e"})
    assert c.select(a="s", b="e", c="p") == ["r"]
    assert c.select(a="s", b="p") == []


@pytest.mark.retrieval
def test_tombstone():
    c = Catalog({"x": "base"})
    c.submit("a", env={"x": None})
    c.submit("b", {"x": None}, {"x": "val"})
    c.submit("c")
    assert c.select(x=None, y=None) == ["a", "b"]
    assert c.select(x="base") == ["c"]


@pytest.mark.core_logic
def test_blank():
    rows = [{"id": 1, "env": {"k": "  "}}, {"id": 2}]
    assert search(rows, {"k": ""}) == [1]
    assert search(rows, {"k": None}) == [2]


@pytest.mark.core_logic
def test_choices():
    c = Catalog()
    c.submit("r", {"K": " Straße  A "})
    assert c.select(K=["other", "STRASSE  a"]) == ["r"]
    assert c.select(K=[]) == c.select(k="straße  a") == c.select(K="straße a") == []


@pytest.mark.plan_contract
def test_stream():
    rows = [{"id": i, "defaults": {"z": "X"}} for i in (3, 1, 3)]
    before = deepcopy(rows)
    assert search(iter(rows), {"z": "x"}) == [3, 1, 3]
    assert rows == before


@pytest.mark.regression
def test_frozen():
    c = Catalog({"k": "old"})
    c.submit("r")
    c.defaults["k"] = "new"
    assert c.select() == ["r"]
    assert c.get("r")["defaults"] == {"k": "old"}

@pytest.mark.retrieval
def test_blank_override():
    c = Catalog({"k": "base"})
    c.submit("form", {"k": "  "}, {"k": "env"})
    c.submit("container", env={"k": "\t"})
    c.submit("revoked", {"k": None}, {"k": "  "})
    c.submit("inherited")
    assert c.select(k=["other", ""]) == ["form", "container"]
    assert c.select(k=["env", "base"]) == ["inherited"]
    assert c.select(k=None) == ["revoked"]


@pytest.mark.plan_contract
def test_imported_keys():
    rows = [{"id": "a", "defaults": {"self": "base", " model ": "v1"},
             "env": {"self": "New"}, "labels": {"model": "v2"}},
            {"id": "b", "labels": {"Self": "new", "model": "v1"}}]
    assert search(rows, {"self": " NEW ", " model ": "v1", "model": "V2"}) == ["a"]
    assert search(rows, {"self": None, "Self": "new"}) == ["b"]
    assert search(rows, {" model ": "v2"}) == []
