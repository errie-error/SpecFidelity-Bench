import json
import pytest
from src.config import parse
from src.recorder import Recorder
from src.report import export, render
from src.snapshot import load
from src.tracker import Tracker


@pytest.mark.plan_contract
def test_config():
    for bad in (False, -1, None, 2.5, "3"):
        with pytest.raises(ValueError, match="^window$"):
            parse({"window": bad})
    assert parse({}).window == 0 and parse({"window": 3}).window == 3


@pytest.mark.core_logic
def test_revisions():
    s = Recorder({"window": 5})
    for name, step, v in [("z", 4, 1), ("a", 4, 2), ("z", 0, 3), (" z ", 4, 7)]:
        assert s.log(name, step, v) is True
    assert [(p["step"], p["name"], p["value"]) for p in s.pending()] == [
        (0, "z", 3), (4, "a", 2), (4, "z", 7)]
    assert s.series("z") == [(0, 3), (4, 7)]


@pytest.mark.retrieval
def test_boundary():
    s = Recorder({"window": 4})
    s.log("x", 3, 8)
    s.log("y", 4, 6)
    s.log("x", 20, 5)
    assert s.log("z", 19, 0) is False
    assert [len(b) for b in s.archive.batches()] == [1, 1]
    assert s.series("x") == [(3, 8), (20, 5)] and not s.series("z")


@pytest.mark.plan_contract
def test_validation():
    s = Recorder({"window": 2})
    s.log("a", 2, 1)
    for step in [0, 6]:
        with pytest.raises(ValueError, match="^value$"):
            s.log("x", step, True)
    assert s.archive.count() == 0 and len(s.pending()) == 1
    assert s.close() == s.close() == 1
    with pytest.raises(RuntimeError, match="^closed$"):
        s.log("", -1, True)


@pytest.mark.retrieval
def test_raw_summary():
    s = Recorder({"window": 3, "prefix": "x", "precision": 0})
    s.log("z", 2, 2.25)
    s.log("a", 1, 0)
    s.log("z", 0, 1.25)
    s.log("a", 3, 9)
    assert s.archive.count() == 3
    assert s.archive.summaries() == [
        dict(name="a", count=1, last=0, mean=0), dict(name="z", count=2, last=2.25, mean=1.75)]


@pytest.mark.core_logic
def test_dashboard(tmp_path):
    t = Tracker()
    s = t.start("a", options={"window": 2, "prefix": " val/ ", "precision": 1})
    other = t.start("b", options={"window": 2})
    s.log("x", 0, 1.04)
    s.log("x", 1, 1.14)
    s.log("x", 2, 2.34)
    view = t.report("a")["metrics"]
    assert view == json.loads(render(s)) == {
        "closed": False, "pending": [dict(name="val/x", step=2, value=2.3)],
        "archived": [[dict(name="val/x", step=0, value=1.0), dict(name="val/x", step=1, value=1.1)]],
        "windows": [dict(name="val/x", count=2, last=1.1, mean=1.1)]}
    assert export(other)["windows"] == [] and other.pending() == []
    assert t.finish("a", tmp_path / "snap") is True
    assert load(tmp_path / "snap") == {"run": "a", "metrics": {"x": 2.34}}
    assert s.close() == 3 and s.pending() == []
    assert export(s)["windows"] == view["windows"] + [dict(name="val/x", count=1, last=2.3, mean=2.3)]


@pytest.mark.plan_contract
def test_isolation():
    s = Recorder({"window": 1})
    s.log("x", 0, 2)
    s.log("x", 0, 4)
    s.log("x", 1, 6)
    assert s.archive.count() == 1
    s.archive.batches()[0][0].clear()
    s.pending()[0].clear()
    s.archive.summaries()[0].clear()
    export(s)["windows"][0].clear()
    assert s.series("x") == [(0, 4), (1, 6)]
    assert s.archive.summaries() == [dict(name="x", count=1, last=4, mean=4)]


@pytest.mark.regression
def test_disabled():
    for options in [{}, {"window": 0}]:
        s = Recorder(options)
        for step in [2, 0, 2]:
            s.log("x", step, 1)
        assert [p["step"] for p in s.pending()] == [2, 0, 2]
        assert export(s) == {"closed": False, "pending": s.pending(), "archived": []}
        assert s.close() == 3 and len(s.archive.batches()) == 1

@pytest.mark.retrieval
def test_round_after_mean():
    s = Recorder({"window": 2, "precision": 1, "prefix": " m/ "})
    s.log("x", 1, 1.06)
    s.log("x", 0, 1.01)
    s.log("y", 2, 0.25)
    view = export(s)
    assert [p["value"] for p in view["archived"][0]] == [1.0, 1.1]
    assert view["windows"] == [dict(name="m/x", count=2, last=1.1, mean=1.0)]
    assert view["pending"] == [dict(name="m/y", step=2, value=0.2)]
    assert s.archive.summaries() == [
        dict(name="x", count=2, last=1.06, mean=(1.01 + 1.06) / 2)]
    assert s.series("x") == [(0, 1.01), (1, 1.06)]
    assert json.loads(render(s)) == view


def point(name, step, value):
    return dict(name=name, step=step, value=value)


def publication(window, revision, *events):
    return dict(window=window, revision=revision, events=list(events))


@pytest.mark.plan_contract
def test_lateness_contract():
    assert parse({}).lateness == 0
    assert parse({"window": 2, "lateness": 3}).lateness == 3
    for bad in (True, -1, None, 1.0, "2"):
        with pytest.raises(ValueError, match="^lateness$"):
            parse({"window": 1, "lateness": bad})
    with pytest.raises(ValueError, match="^lateness$"):
        parse({"lateness": 1})
    with pytest.raises(ValueError, match="^window$"):
        parse({"window": False, "lateness": -1})
    for width in (0, 2):
        s = Recorder({"window": width, "lateness": 0})
        s.log("x", 2, 1)
        with pytest.raises(RuntimeError, match="^corrections disabled$"):
            s.correct([])
        s.close()
        assert s.archive.publications() == [] and "updates" not in export(s)
        with pytest.raises(RuntimeError, match="^closed$"):
            s.correct([])


@pytest.mark.retrieval
def test_late_gap_order():
    s = Recorder({"window": 4, "lateness": 2})
    s.log("z", 8, 8)
    s.log("y", 13, 13)
    assert s.log("x", 3, 0) is False
    assert s.log(" x ", 7, 7) is True  # Lowest eligible window, previously skipped.
    assert s.log("a", 8, 2) is True
    assert s.log("z", 8, 10) is True
    assert s.pending() == [point("y", 13, 13)]
    assert s.archive.publications() == [
        publication(2, 1, point("z", 8, 8)),
        publication(1, 1, point("x", 7, 7)),
        publication(2, 2, point("a", 8, 2), point("z", 8, 8)),
        publication(2, 3, point("a", 8, 2), point("z", 8, 10))]
    assert s.archive.batches() == [[point("x", 7, 7)], [point("a", 8, 2), point("z", 8, 10)]]
    assert [w["name"] for w in export(s)["windows"]] == ["x", "a", "z"]
    s.log("w", 40, 4)
    assert s.log("y", 13, 0) is False and s.series("y") == [(13, 13)]


@pytest.mark.plan_contract
def test_correction_atomicity():
    s = Recorder({"window": 3, "lateness": 1})
    assert s.correct([]) is True
    assert s.correct([point("x", 0, 1)]) is False
    s.log("a", 4, 7)
    s.log("b", 6, 2)
    before = export(s)
    edits = [point("a", 4, None), point("b", 7, 1)]
    for outside in (2, 9):
        assert s.correct(edits + [point("z", outside, 3)]) is False
        assert export(s) == before
    for bad, error in [(point(" ", 6, None), "name"), (point("z", False, None), "step"),
                       (point("x", 3, False), "value")]:
        with pytest.raises(ValueError, match=f"^{error}$"):
            s.correct(edits + [point("z", 0, 4), bad])
    with pytest.raises(ValueError, match="^value$"):
        s.log("x", 0, None)
    assert export(s) == before
    assert s.close() == 2
    with pytest.raises(RuntimeError, match="^closed$"):
        s.correct([point("", -1, False)])


@pytest.mark.core_logic
def test_coalesced_republication():
    s = Recorder({"window": 3, "lateness": 3})
    for step in (1, 3, 6, 9):
        s.log("a", step, step)
    original = s.archive.publications()
    edits = [point("a", 6, None), point("a", 9, 18), point("a", 3, 99),
             point(" a ", 1, 7), point("a", 3, 3), point("a", 6, 12),
             point("b", 0, 2), point("missing", 2, None)]
    assert s.correct(edits) is True
    assert edits[3]["name"] == " a "
    expected = original + [publication(0, 2, point("b", 0, 2), point("a", 1, 7)),
                           publication(2, 2, point("a", 6, 12))]
    assert s.archive.publications() == expected
    assert s.correct(edits) is True and s.log(" a ", 1, 7) is True
    assert s.archive.publications() == expected
    assert s.pending() == [point("a", 9, 18)]
    assert s.series("a") == [(1, 7), (3, 3), (6, 12), (9, 18)]
    assert s.close() == s.close() == 5
    assert s.archive.publications() == expected + [publication(3, 1, point("a", 9, 18))]


@pytest.mark.core_logic
def test_empty_tail_keeps_horizon():
    s = Recorder({"window": 2, "lateness": 1})
    s.log("x", 1, 1)
    s.log("x", 6, 2)
    assert s.correct([point("x", 6, None)]) is True and s.pending() == []
    assert s.log("x", 3, 3) is False
    assert s.correct([point("x", 8, 4)]) is False
    assert s.log("x", 4, 5) is True and s.pending() == []
    assert s.correct([point("y", 7, 9)]) is True
    assert s.pending() == [point("y", 7, 9)]
    assert s.correct([point("y", 7, None)]) is True
    s.log("z", 10, 1)
    assert s.correct([point("z", 10, None)]) is True
    assert s.close() == 2
    assert s.archive.publications() == [publication(0, 1, point("x", 1, 1)),
                                        publication(2, 1, point("x", 4, 5))]


@pytest.mark.core_logic
def test_retract_restore_snapshot(tmp_path):
    t = Tracker()
    s = t.start("train", options={"window": 2, "lateness": 3, "prefix": " v/ ", "precision": 0})
    s.log("x", 0, 1.125)
    s.log("x", 3, 2.25)
    s.log("gone", 4, 3)
    s.log("tail", 6, 4)
    assert s.correct([point("gone", 4, None), point("x", 3, None)]) is True
    assert s.archive.batches() == [[point("x", 0, 1.125)]]
    assert s.archive.count() == 1 and not s.series("gone")
    assert export(s)["updates"][-2:] == [publication(1, 2), publication(2, 2)]
    assert s.log(" y ", 5, 4.75) is True
    assert s.archive.publications()[-1] == publication(2, 3, point("y", 5, 4.75))
    assert t.finish("train", tmp_path / "snap") is True
    assert load(tmp_path / "snap") == {"run": "train", "metrics": {"x": 1.125, "y": 4.75, "tail": 4}}
    assert s.close() == 3
    view = t.report("train")["metrics"]
    assert view["closed"] and [w["name"] for w in view["windows"]] == ["v/x", "v/y", "v/tail"]
    assert view["updates"][-2:] == [publication(2, 3, point("v/y", 5, 5.0)),
                                    publication(3, 1, point("v/tail", 6, 4))]


@pytest.mark.retrieval
def test_raw_republication_precision():
    t = Tracker()
    options = {"window": 3, "lateness": 1, "precision": 1, "prefix": " m/ "}
    s = t.start("a", options=options)
    other = t.start("b", options=options)
    s.log("x", 0, 1.01)
    s.log("x", 2, 1.14)
    s.log("y", 3, 9)
    old = t.report("a")["metrics"]
    assert old["windows"] == [dict(name="m/x", count=2, last=1.1, mean=1.1)]
    changes = [point(" x ", 2, 1.06)]
    assert s.correct(changes) is True
    changes[0].clear()
    displayed = [point("m/x", 0, 1.0), point("m/x", 2, 1.1)]
    view = t.report("a")["metrics"]
    assert view == json.loads(render(s)) == {
        "closed": False, "pending": [point("m/y", 3, 9)], "archived": [displayed],
        "windows": [dict(name="m/x", count=2, last=1.1, mean=1.0)],
        "updates": [publication(0, 1, *displayed), publication(0, 2, *displayed)]}
    assert old["updates"] == [publication(0, 1, *displayed)]
    assert export(other)["updates"] == [] and other.archive.count() == 0
    view["updates"][0]["events"][0].clear()
    s.archive.publications()[1]["events"][1].clear()
    assert s.archive.publications() == [
        publication(0, 1, point("x", 0, 1.01), point("x", 2, 1.14)),
        publication(0, 2, point("x", 0, 1.01), point("x", 2, 1.06))]
    assert s.archive.summaries() == [dict(name="x", count=2, last=1.06, mean=(1.01 + 1.06) / 2)]


@pytest.mark.regression
def test_stress_gap_retract_reopen(tmp_path):
    t = Tracker()
    s = t.start("a", options={"window": 3, "lateness": 3, "precision": 0})
    s.log("a", 0, 1.25)
    s.log("b", 11, 2)
    edits = [point("x", 7, 2), point("b", 11, None), point("a", 0, None), point("a", 3, 3.5)]
    assert s.correct(edits) is True and s.correct(edits) is True
    assert s.pending() == []
    assert s.log(" a ", 0, 1.5) is True
    assert s.log("b", 12, 4.75) is True
    assert s.correct([point("b", 12, 5), point("a", 0, None)]) is False
    assert s.correct([point(" a ", 3, None), point("a", 4, 6.5)]) is True
    assert s.archive.publications() == [
        publication(0, 1, point("a", 0, 1.25)), publication(0, 2),
        publication(1, 1, point("a", 3, 3.5)), publication(2, 1, point("x", 7, 2)),
        publication(0, 3, point("a", 0, 1.5)), publication(1, 2, point("a", 4, 6.5))]
    assert s.series("a") == [(0, 1.5), (4, 6.5)]
    assert t.finish("a", tmp_path / "snap") is True
    assert s.close() == 4
    assert load(tmp_path / "snap") == {"run": "a", "metrics": {"a": 6.5, "b": 4.75, "x": 2}}


@pytest.mark.retrieval
def test_stress_net_zero_and_raw_mean():
    s = Recorder({"window": 4, "lateness": 1, "precision": 1, "prefix": " m/ "})
    for step, value in [(2, 1.14), (0, 1.01), (4, 5)]:
        s.log("x", step, value)
    before = export(s)
    edits = [point("x", 4, None), point(" x ", 0, None), point("x", 2, 1.06),
             point("x", 0, 1.01), point("x", 2, 1.14), point("x", 4, 5)]
    assert s.correct(edits) is True and export(s) == before
    assert s.correct(edits[:-2]) is True
    assert s.pending() == [] and s.archive.count() == 2
    assert s.log("z", 8, 8) is True
    view = json.loads(render(s))
    assert view["updates"] == before["updates"] + [publication(0, 2, *before["archived"][0])]
    assert view["windows"] == [dict(name="m/x", count=2, last=1.1, mean=1.0)]
    assert s.series("x") == [(0, 1.01), (2, 1.06)]


def move(source, name, step):
    return {"from": source, "name": name, "step": step}


@pytest.mark.core_logic
def test_transfer_basic_to_gap():
    s = Recorder({"window": 2, "lateness": 2})
    s.log("x", 0, 7)
    s.log("y", 4, 1)
    change = move(point(" x ", 0, 7), " z ", 3)
    assert s.correct([change]) is True
    assert change == move(point(" x ", 0, 7), " z ", 3)
    assert s.archive.publications() == [
        publication(0, 1, point("x", 0, 7)), publication(0, 2), publication(1, 1, point("z", 3, 7))]
    assert not s.series("x") and s.series("z") == [(3, 7)] and s.pending() == [point("y", 4, 1)]


@pytest.mark.core_logic
def test_transfer_cycle_snapshot(tmp_path):
    t = Tracker()
    s = t.start("r", options={"window": 3, "lateness": 2, "precision": 1, "prefix": " v/ "})
    a, b, c = point("x", 2, 1.14), point("y", 3, 4.25), point("z", 6, 1.06)
    s.log("x", 0, 1.01)
    for p in (a, b, c):
        s.log(**p)
    before = t.report("r")["metrics"]
    edits = [move(b, "z", 6), move(c, " x ", 2), move(a, "y", 3)]
    assert s.correct(edits) is True
    view = t.report("r")["metrics"]
    assert view == json.loads(render(s))
    assert view["updates"] == before["updates"] + [
        publication(0, 2, *before["archived"][0]), publication(1, 2, point("v/y", 3, 1.1))]
    assert view["windows"] == [dict(name="v/x", count=2, last=1.1, mean=1.0),
                               dict(name="v/y", count=1, last=1.1, mean=1.1)]
    assert s.pending() == [point("z", 6, 4.25)] and s.series("x") == [(0, 1.01), (2, 1.06)]
    assert s.correct(edits) is False and export(s) == view
    a.clear()
    view["updates"][0]["events"].clear()
    assert s.archive.publications()[0]["events"] == [point("x", 0, 1.01), point("x", 2, 1.14)]
    assert t.finish("r", tmp_path / "snap") is True and s.close() == 4
    assert load(tmp_path / "snap") == {"run": "r", "metrics": {"x": 1.06, "y": 1.14, "z": 4.25}}


@pytest.mark.plan_contract
def test_transfer_guards_and_precedence():
    s = Recorder({"window": 2, "lateness": 1, "precision": 1})
    s.log("frozen", 0, 0)
    s.log("x", 2, 1.14)
    s.log("y", 4, 3)
    original = s.archive.publications()
    edits = [point("x", 3, 2), point("y", 4, None)]
    for src in [point("x", 2, 1.1), point("frozen", 0, 0), point("x", 3, 2)]:
        assert s.correct(edits + [move(src, "new", 5)]) is False
        assert s.archive.publications() == original and s.pending() == [point("y", 4, 3)]
    outside = move(point("frozen", 0, 0), "new", 5)
    assert s.correct([outside, point("new", 5, 7)]) is False
    for bad, error in [(move(point("", 2, None), "a", False), "step"),
                       (move(point("x", 2, None), "a", 3), "value"),
                       (move(point(" ", 2, 1), "a", 3), "name")]:
        with pytest.raises(ValueError, match=f"^{error}$"):
            s.correct([outside, bad, point("a", 3, 4)])
    assert s.archive.publications() == original and s.pending() == [point("y", 4, 3)]
    assert s.correct([move(point("x", 2, 1.14), "new", 5)]) is True
    assert s.archive.publications() == original + [publication(1, 2)]
    assert s.series("new") == [(5, 1.14)]


@pytest.mark.core_logic
def test_transfer_shadowed_sources_and_refill():
    s = Recorder({"window": 2, "lateness": 2})
    a, b, c = point("a", 0, 1), point("b", 2, 2), point("c", 4, 3)
    for p in (a, b, c):
        s.log(**p)
    original = s.archive.publications()
    # Losing a destination also loses permission to vacate its source.
    assert s.correct([move(a, "d", 5), move(b, "a", 0), point(" d ", 5, None)]) is False
    assert s.archive.publications() == original and s.pending() == [c]
    assert s.correct([move(a, "d", 5), move(point("b", 2, -1), "x", 1),
                      point(" x ", 1, None), point("b", 2, 7), move(b, " d ", 5),
                      point("c", 4, None), move(c, "e", 3)]) is True
    assert s.series("a") == [(0, 1)] and s.pending() == [point("d", 5, 2)]
    assert s.archive.publications() == original + [
        publication(1, 2, point("b", 2, 7), point("e", 3, 3))]
    assert s.correct([move(point("d", 5, 2), "d", 5), move(a, "a", 0)]) is True
    assert s.archive.publications() == original + [
        publication(1, 2, point("b", 2, 7), point("e", 3, 3))]


@pytest.mark.core_logic
def test_transfer_partial_permutations():
    from itertools import permutations, product

    # Three distinct samples and one hole. A valid relocation extends to a
    # permutation with all non-moving samples fixed; the hole may move freely.
    starts = [point("m", i, i + 10) for i in (0, 1, 3)]
    for targets in product((None, 0, 1, 2, 3), repeat=3):
        if len(set(targets) - {None}) != sum(t is not None for t in targets):
            continue  # Destination ties are covered separately.
        s = Recorder({"window": 1, "lateness": 3})
        for p in starts:
            s.log(**p)
        initial = s.archive.publications()
        requested = tuple(p["step"] if t is None else t for p, t in zip(starts, targets))
        valid = any(order[:3] == requested for order in permutations(range(4)))
        batch = [move(p, "m", t) for p, t in zip(starts, targets) if t is not None]
        assert s.correct(batch[::-1]) is valid, targets
        positions = requested if valid else (0, 1, 3)
        expected = sorted((i, p["value"]) for i, p in zip(positions, starts))
        assert s.series("m") == expected
        updates = []
        for i in range(3):
            now = [point("m", j, v) for j, v in expected if j == i]
            if now != [p for p in starts if p["step"] == i]:
                updates.append(publication(i, 1 if i == 2 else 2, *now))
        assert s.archive.publications() == initial + updates
        assert s.correct([move(starts[0], "a", 0), move(point(" m ", 0, 10), "b", 3)]) is False
        assert s.series("m") == expected
