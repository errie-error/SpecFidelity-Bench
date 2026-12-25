import json
import pytest
from src.index import Index
from src.tracker import Tracker


def journal():
    return [dict(run="a:b", step=10, path="old", ext=[1]),
            dict(run="", step=2, path="s"), dict(run="a:b", step=0, path=""),
            dict(run="a:b", step=10, path="new"), dict(run="", step=2, path=None)]


@pytest.mark.plan_contract
def test_upgrade():
    rows = journal()
    db = Index.loads(json.dumps(rows))
    assert json.loads(db.dumps()) == {"version": 2, "rows": rows,
                                     "heads": {"a:b": {"10": 3, "0": 2}, "": {}}}


@pytest.mark.retrieval
def test_rebuild():
    rows = journal()
    for stale in ({"heads": {"a:b": {"10": 0}, "ghost": {"0": 999}}}, {}):
        db = Index.loads(json.dumps(dict(stale, version=2, rows=rows)))
        assert db.lookup("a:b", 10) == rows[3] and db.latest("") is None
        assert json.loads(db.dumps(1)) == rows


@pytest.mark.core_logic
def test_resurrection():
    db = Index(journal())
    db.remove("a:b", 10)
    assert db.latest("a:b") == journal()[2]
    db.put("a:b", 10, "restored")
    db.put("a:b", 2, "between")
    assert [r["step"] for r in db.active("a:b")] == [0, 2, 10]
    assert json.loads(db.dumps()) == {"version": 2, "rows": json.loads(db.dumps(1)),
                                     "heads": {"a:b": {"0": 2, "10": 6, "2": 7}, "": {}}}


@pytest.mark.plan_contract
def test_versions():
    for version in (3, 2.0, True, 1.0):
        with pytest.raises(ValueError, match="^version$"):
            Index.loads(json.dumps({"version": version, "rows": [], "heads": {}}))
        with pytest.raises(ValueError, match="^version$"):
            Index().dumps(version)
    with pytest.raises(ValueError, match="^version$"):
        Index.loads('{"rows":[],"heads":{}}')


@pytest.mark.regression
def test_isolation():
    row = journal()[0]
    db = Index()
    db.append(row)
    row["ext"].clear()
    for copy in [db.lookup("a:b", 10), db.active("a:b")[0], db.history("a:b")[0], db.latest("a:b")]:
        copy["ext"].append(3)
    assert db.history("a:b") == journal()[:1]


@pytest.mark.regression
def test_prune():
    t = Tracker()
    t.start("r")
    t.checkpoint("r", 4, "old", "a")
    t.checkpoint("r", 4, "new", "b")
    t.index = Index.loads(t.index.dumps())
    assert t.prune(0) == ["old", "new"]
    assert [r["path"] for r in t.index.history("r")] == ["a", "b", None]
    assert t.index.lookup("r", 4) is None


@pytest.mark.core_logic
def test_roundtrip():
    db = Index(journal())
    db.remove("", 2)
    db.append(journal()[0])
    again = Index.loads(db.dumps())
    assert json.loads(again.dumps(version=1)) == journal() + [journal()[-1], journal()[0]]
    assert again.latest("a:b") == journal()[0]

@pytest.mark.core_logic
def test_lookup_work():
    import sys

    class Run(str):
        comparisons = 0
        __hash__ = str.__hash__

        def __eq__(self, other):
            Run.comparisons += 1
            return str.__eq__(self, other)

        def __ne__(self, other):
            Run.comparisons += 1
            return str.__ne__(self, other)

    def build(n):
        db = Index()
        db.put(Run("r"), 0, "first")
        for _ in range(n):
            db.put(Run("r"), 1, "later")
        return db

    def work(db, run, step, expected):
        instructions = 0

        def count(frame, event, arg):
            nonlocal instructions
            if event == "call":
                if frame.f_globals.get("__name__") != "src.index":
                    return None
                frame.f_trace_lines = False
                frame.f_trace_opcodes = True
            elif event == "opcode":
                instructions += 1
            return count

        Run.comparisons = 0
        previous = sys.gettrace()
        try:
            sys.settrace(count)
            found = db.lookup(Run(run), step)
        finally:
            sys.settrace(previous)
        cost = instructions, Run.comparisons
        assert found == (None if expected is None else dict(run=run, step=step, path=expected))
        return cost

    small, large = build(32), build(4096)
    for query in [("r", 0, "first"), ("r", 1, "later"), ("r", 2, None), ("s", 1, None)]:
        ops, comparisons = work(small, *query)
        more_ops, more_comparisons = work(large, *query)
        # Allow logarithmic work and fixed overhead, but not a 128-fold history scan.
        assert more_ops <= 8 * ops + 2048
        assert more_comparisons <= 8 * comparisons + 64


@pytest.mark.retrieval
def test_corrupt_heads():
    rows = journal()
    for broken in (None, ["unusable"], {"a:b": {"10": -1, "0": "bad"}}):
        db = Index.loads(json.dumps(dict(version=2, rows=rows, heads=broken)))
        assert db.lookup("a:b", 10) == rows[3]
        assert json.loads(db.dumps()) == {
            "version": 2, "rows": rows, "heads": {"a:b": {"0": 2, "10": 3}, "": {}}}


@pytest.mark.retrieval
def test_change_feed():
    rows = journal() + [dict(run="a:b", step=10, path=None, audit={"ids": [2]}),
                        dict(run="", step=7, path=None), journal()[2]]
    db = Index.loads(json.dumps(dict(version=2, rows=rows, heads=None)))
    expected = [{"offset": i, "row": rows[i]} for i in (4, 5, 6, 7)]
    assert db.changes(2) == db.changes(0) == expected
    db.changes(5)[0]["row"]["audit"]["ids"].clear()
    assert db.changes(5) == expected[1:]
    assert json.loads(db.dumps(1)) == rows


@pytest.mark.plan_contract
def test_cursor_boundary():
    db = Index(journal())
    for cursor in (-1, 6, 2.0, True, "0", None):
        with pytest.raises(ValueError, match="^cursor$"):
            db.changes(cursor)
    assert db.changes(5) == []
    db.put("", 2, "")
    assert db.changes(5) == [{"offset": 5, "row": dict(run="", step=2, path="")}]


@pytest.mark.plan_contract
def test_branch_ancestry():
    base = journal()
    altered = [dict(base[0], ext=[2])] + base[1:]  # Same active view, different history.
    for left, right in [(base, altered), (altered, base), (base, base[:-1])]:
        db = Index(left)
        with pytest.raises(ValueError, match="^base$"):
            db.merge(json.dumps(base), json.dumps(right))
        assert json.loads(db.dumps(1)) == left
    with pytest.raises(ValueError, match="^version$"):
        db.merge(json.dumps(altered), json.dumps(dict(version=True, rows=base)))


@pytest.mark.core_logic
def test_merge_history_and_retry():
    base = journal()
    db = Index(base)
    db.remove("a:b", 10)
    suffix = [dict(run="", step=2, path="tmp"), dict(run="a:b", step=10, path="stale"),
              dict(run="z", step=8, path="", tags=[{"t": 4}]), dict(run="", step=2, path=None),
              dict(run="z", step=8, path="ok"), dict(run="", step=2, path="back")]
    incoming = json.dumps(dict(version=2, rows=base + suffix, heads={"z": {"8": 999}}))
    assert db.merge(json.dumps(base), incoming) == 5
    rows = base + [dict(run="a:b", step=10, path=None), suffix[0]] + suffix[2:]
    assert json.loads(db.dumps()) == dict(version=2, rows=rows,
                                          heads={"a:b": {"0": 2}, "": {"2": 10}, "z": {"8": 9}})
    assert db.changes(6) == [dict(offset=i, row=rows[i]) for i in (9, 10)]
    restored = Index.loads(db.dumps(1))
    assert restored.merge(json.dumps(base), incoming) == 0
    assert json.loads(restored.dumps(1)) == rows
    # New common base includes the deletion: a later remote restore is legitimate.
    restored_base = restored.dumps()
    assert restored.merge(restored_base, json.dumps(rows + [suffix[1]])) == 1
    assert restored.latest("a:b") == suffix[1]


@pytest.mark.regression
def test_prune_vs_remote():
    t = Tracker()
    t.start("r")
    t.checkpoint("r", 2, "a", "old")
    base = t.index.dumps(1)
    assert t.prune(0) == ["a"]
    t.index = Index.loads(t.index.dumps())
    incoming = json.loads(base) + [dict(run="r", step=2, path="copy", artifact="b")]
    assert t.index.merge(base, json.dumps(incoming)) == 0
    assert t.report("r")["checkpoints"] == []
    assert t.index.history("r") == json.loads(base) + [dict(run="r", step=2, path=None)]


@pytest.mark.core_logic
def test_tombstone_winners():
    db = Index()
    db.put("x", 1, "")
    db.remove("x", 2)
    db.put("x", 3, "v", flags=[1])
    local = json.loads(db.dumps(1))
    deleted = dict(run="x", step=1, path=None, reason="expired")
    incoming = [dict(run="x", step=2, path=None, reason="different"),
                dict(run="x", step=3, path=None), deleted, local[2],
                dict(run="new", step=1, path=None)]
    assert db.merge("[]", json.dumps(incoming)) == 2
    assert json.loads(db.dumps()) == dict(version=2, rows=local + [deleted, incoming[-1]],
                                          heads={"x": {"3": 2}, "new": {}})
    assert db.active("x") == [local[2]]


@pytest.mark.plan_contract
def test_atomic_branch_conflict():
    base = journal()
    db = Index(base)
    db.remove("a:b", 10)
    db.append(base[3])  # Back to the base value, but still touched.
    prior = json.loads(db.dumps())
    extra = dict(run="new", step=4, path="file")
    other = dict(base[3], artifact="same path, different artifact")
    with pytest.raises(ValueError, match="^conflict$"):
        db.merge(json.dumps(base), json.dumps(base + [extra, other]))
    assert json.loads(db.dumps()) == prior
    assert db.lookup("new", 4) is None and db.latest("a:b") == base[3]
    assert db.merge(json.dumps(base), json.dumps(base + [extra, base[3]])) == 1
    assert db.changes(7) == [dict(offset=7, row=extra)]


@pytest.mark.regression
def test_stress_rebase_after_mixed_winners():
    base = journal()
    gone = dict(base[3], path=None, reason=["expired"])
    local = base + [gone, dict(base[2], path="local")]
    remote = [dict(base[3], path="rescue"), dict(base[4], path="tmp"),
              dict(base[2], path=None), base[4], base[3], dict(base[4], path="")]
    db = Index(local)
    assert db.merge(json.dumps(base), json.dumps(base + remote)) == 4
    rows = local + [remote[i] for i in (1, 2, 3, 5)]
    assert json.loads(db.dumps()) == dict(version=2, rows=rows, heads={"a:b": {}, "": {"2": 10}})
    db = Index.loads(db.dumps(1))
    assert db.merge(json.dumps(base), json.dumps(base + remote)) == 0
    assert db.merge(db.dumps(), json.dumps(rows + [base[3], gone, base[3]])) == 3
    assert db.changes(8) == [dict(offset=i, row=rows[i]) for i in (8, 10)] + [
        dict(offset=13, row=base[3])]
    assert db.latest("a:b") == base[3]


@pytest.mark.core_logic
def test_stress_late_conflict_then_repair():
    base = journal()
    db = Index(base + [dict(base[2], path="temp"), base[2]])
    extra = dict(run="a:b", step=11, path="f", tags=[{"a": [1]}])
    suffix = [extra, base[4], dict(extra, path=None), dict(base[2], ext=None)]
    before = json.loads(db.dumps())
    with pytest.raises(ValueError, match="^conflict$"):
        db.merge(json.dumps(base), json.dumps(dict(version=2, rows=base + suffix, heads=False)))
    assert json.loads(db.dumps()) == before and db.changes(7) == []
    suffix[-1] = base[2]
    assert db.merge(json.dumps(base), json.dumps(base + suffix)) == 3
    db.changes(7)[-1]["row"]["tags"][0]["a"].clear()
    assert json.loads(db.dumps(1)) == before["rows"] + suffix[:-1]
    assert db.latest("a:b") == base[3] and db.latest("") is None


@pytest.mark.core_logic
def test_transfer_basic_disjoint_fields():
    base = dict(run="r", step=1, path="a", meta={"device": "cpu", "score": 1})
    ours = dict(base, meta={"device": "gpu", "score": 1})
    theirs = dict(base, meta={"device": "cpu", "score": 2})
    db = Index([base, ours])
    with pytest.raises(ValueError, match="^conflict$"):
        db.merge(json.dumps([base]), json.dumps([base, theirs]), fields=False)
    assert db.merge(json.dumps([base]), json.dumps([base, theirs]), fields=True) == 2
    merged = dict(base, meta={"device": "gpu", "score": 2})
    assert db.history("r") == [base, ours, theirs, merged]
    assert db.lookup("r", 1) == merged


@pytest.mark.core_logic
def test_transfer_interleaved_audit_and_retry():
    a = dict(run="r", step=9, path="", artifact="A", info={"old": 1, "x": 2})
    b = dict(run="", step=0, path="b", info={"x": 3})
    c = dict(run="r", step=2, path="c")
    base = [dict(a, path="old"), b, c, a]
    local = base + [dict(a, info={"x": 2}), dict(b, info={"x": 4}), dict(c, path=None)]
    remote = [dict(b, path=None), dict(a, info={"old": 1, "x": 7}), dict(c, path="stale"),
              dict(a, info={"old": 1, "x": 7}), dict(run="z", step=3, path=None),
              dict(b, info={"x": 3, "extra": [2]})]
    left = json.dumps(dict(version=2, rows=base, heads={"r": {"9": 0}}))
    right = json.dumps(base + remote)
    db = Index(local)
    assert db.merge(left, right, fields=True) == 7
    rows = local + [remote[0], remote[1], remote[3], dict(a, info={"x": 7}),
                    remote[4], remote[5], dict(b, info={"x": 4, "extra": [2]})]
    assert json.loads(db.dumps()) == dict(version=2, rows=rows,
                                          heads={"r": {"9": 10}, "": {"0": 13}, "z": {}})
    assert db.changes(7) == [dict(offset=i, row=rows[i]) for i in (10, 11, 13)]
    db.latest("")["info"]["extra"].clear()
    for version in (1, 2):
        db = Index.loads(db.dumps(version))
        assert db.merge(left, right, fields=True) == 0
        assert json.loads(db.dumps(1)) == rows


@pytest.mark.plan_contract
def test_transfer_atomic_identity_and_structure():
    a = dict(run="r", step=0, path="a", artifact="key", info={"x": [1], "y": 2})
    b = dict(run="r", step=1, path="b")
    ours = dict(a, info={"x": [2], "y": 2})
    for ancestor, other in [
        ([a], dict(a, path="other")), ([a], dict(a, artifact="other")),
        ([a], dict(a, info={"x": [1, 3], "y": 2})), ([a], dict(a, info={})),
        ([a], dict(a, info=None)), ([a], dict(a, info={"y": 2})),
        ([], a), ([a, dict(a, path=None)], a),
    ]:
        base = ancestor + [b]
        db = Index(base + [dict(b, local=1), ours])
        before = json.loads(db.dumps())
        with pytest.raises(ValueError, match="^conflict$"):
            db.merge(json.dumps(base), json.dumps(base + [dict(b, remote=1), other]), fields=True)
        assert json.loads(db.dumps()) == before and db.changes(len(base) + 2) == []
        assert db.latest("r") == dict(b, local=1)
        deleted = dict(other, path=None)
        assert db.merge(json.dumps(base), json.dumps(base + [deleted]), fields=True) == 1
        assert db.lookup("r", 0) is None


@pytest.mark.retrieval
def test_transfer_new_objects_and_null():
    base = dict(run="r", step=0, path="x", tags={"drop": 1}, notes=None)
    ours = dict(base, tags={}, extra={"a": {"left": None}})
    theirs = dict(base, tags={"drop": 1, "add": None}, extra={"a": {"right": []}})
    del theirs["notes"]
    db = Index([base, ours])
    incoming = json.dumps([base, theirs])
    assert db.merge(json.dumps([base]), incoming, fields=True) == 2
    expected = dict(theirs, tags={"add": None}, extra={"a": {"left": None, "right": []}})
    assert db.latest("r") == expected
    assert db.merge(json.dumps([base]), incoming, fields=True) == 0
    with pytest.raises(ValueError, match="^conflict$"):
        db.merge(json.dumps([base]), json.dumps([base, dict(theirs, notes={"v": 1})]), fields=True)
    assert db.latest("r") == expected


@pytest.mark.core_logic
def test_transfer_leaf_edit_matrix():
    from itertools import product

    # Independent oracle: compose two sets of leaf edits on a fixed tree.
    base = dict(run="r", step=1, path="p", meta={"x": 0, "y": 0})
    edits = [dict(zip(("x", "y"), pair)) for pair in product((0, 1, None, "del"), repeat=2)]

    def row(edit):
        return dict(base, meta={k: v for k, v in edit.items() if v != "del"})

    for left, right in product(edits, repeat=2):
        ours, theirs = row(left), row(right)
        db = Index([base, ours])
        args = json.dumps([base]), json.dumps([base, theirs])
        changes = [{k: v for k, v in edit.items() if v != 0} for edit in (left, right)]
        if len(set(changes[0].items()) | set(changes[1].items())) > len(changes[0] | changes[1]):
            with pytest.raises(ValueError, match="^conflict$"):
                db.merge(*args, fields=True)
            assert db.history("r") == [base, ours]
            continue
        merged = row(base["meta"] | changes[0] | changes[1])
        replay = [] if merged == ours else [theirs] + ([] if merged == theirs else [merged])
        assert db.merge(*args, fields=True) == len(replay)
        assert db.history("r") == [base, ours] + replay
        assert db.lookup("r", 1) == merged
