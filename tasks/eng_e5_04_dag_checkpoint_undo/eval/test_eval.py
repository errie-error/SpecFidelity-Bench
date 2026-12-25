import pytest
import json
from src.config import settings
from src.runner import Runner
from src.store import Journal

on = {"rollback":True, "retries":2}
jobs = [{"id":"b","op":"sum","value":3,"needs":["a"],"undo":"drop"},
        {"id":"a","value":1,"undo":"drop"},
        {"id":"hit","undo":"drop"},
        {"id":"free","value":7},
        {"id":"bad","op":"fail","value":"停","undo":"drop","needs":["a"],"retries":1},
        {"id":"tail","needs":["bad"]},{"id":"other"}]

def build(calls, snap=None):
    def drop(v,p):
        calls.append((v,p))
        if p:
            raise RuntimeError("忙")
    return Runner(jobs,on,{"drop":drop},{"hit":5},snap)


@pytest.mark.plan_contract
def test_switch():
    assert settings({}) == dict(cache=True,retries=0,rollback=False)
    assert settings(on)["rollback"] is True
    for x in (0,1,None,"false"):
        with pytest.raises(ValueError, match="^rollback$"):
            Runner([], {"rollback":x})


@pytest.mark.core_logic
def test_trip():
    r = build([])
    assert r.run() == dict(a="ok", b="ok", hit="cached", free="ok", bad="failed")
    assert r.report() == dict(remaining=2, attempts=5, errors={"bad":"停"})
    assert not r.step()


@pytest.mark.retrieval
def test_reverse():
    calls = []
    r = build(calls)
    r.run()
    assert calls == [(4,{"a":1}),(1,{})]
    assert json.loads(r.log.dump())["undo"] == [dict(node="b",error="忙"),dict(node="a",error=None)]


@pytest.mark.core_logic
def test_each_cut():
    calls, snap = [], None
    for tick in range(7):
        r = build(calls, snap)
        assert r.step() is True
        snap = r.log.dump()
        assert len(calls) == max(0,tick-4)
        data = json.loads(snap)
        assert data["version"] == (1 if tick < 5 else 2)
        assert len(data["rows"]) == min(tick+1,5)
        if tick >= 5:
            assert set(data) == {"version","rows","undo"}
            assert len(data["undo"]) == tick-4
        assert snap == json.dumps(data,sort_keys=True,ensure_ascii=False,separators=(",",":"))
        assert Journal(snap).dump() == snap
    assert build(calls,snap).step() is False
    assert calls == [(4,{"a":1}),(1,{})]


@pytest.mark.plan_contract
def test_last_failure():
    prefix = [{"id":"a","value":[8],"undo":"clear"},{"id":"b","op":"fail"}]
    seen = []
    def clear(v,p):
        seen.append(v.pop())
    plugins = {"clear":clear}
    r = Runner(prefix,on,plugins)
    assert r.step() and r.step() and not seen
    r = Runner(prefix,on,plugins,snapshot=r.log.dump())
    assert r.step() and seen == [8]
    assert r.log.inputs(["a"]) == {"a":[8]}
    assert not r.step()


@pytest.mark.retrieval
def test_transient():
    calls = []
    def flaky(v,p):
        calls.append(v)
        if len(calls) == 1:
            raise RuntimeError()
    r = Runner([{"id":"x","op":"f","undo":"f","value":5}],on,{"f":flaky})
    assert r.run() == {"x":"ok"} and calls == [5,5]
    assert json.loads(r.log.dump()) == {"version":1,"rows":[dict(node="x",state="ok",value=None,attempts=2)]}


@pytest.mark.regression
def test_legacy():
    calls = []
    r = Runner(jobs,plugins={"drop":lambda v,p: calls.append(v)},cache={"hit":5})
    assert r.run() == dict(a="ok",b="ok",hit="cached",free="ok",bad="failed",tail="skipped",other="ok")
    assert calls == []
    assert set(json.loads(r.log.dump())) == {"version","rows"}
    with pytest.raises(ValueError,match="^version$"):
        Journal('{"version":3,"rows":[]}')

@pytest.mark.core_logic
def test_version_type():
    for version in (0, True, 2.0, 1.0, False, "1", None, -1):
        snap = json.dumps({"version": version, "rows": [], "undo": []})
        with pytest.raises(ValueError, match="^version$"):
            Journal(snap)
    with pytest.raises(ValueError, match="^version$"):
        Journal('{"rows":[]}')

@pytest.mark.plan_contract
def test_canonical_undo_error():
    manifest = [
        {"id": "x", "value": {"z": [{"y": 2, "b": 1}, 0], "a": "甲"}, "undo": "fail"},
        {"id": "bad", "op": "fail", "value": "停"},
    ]
    options = {"rollback": True}
    uninterrupted = Runner(manifest, options)
    uninterrupted.run()
    expected = uninterrupted.log.dump()
    assert json.loads(expected)["undo"] == [
        {"node": "x", "error": "{'a': '甲', 'z': [{'b': 1, 'y': 2}, 0]}"}
    ]
    for cut in (1, 2, 3):
        before = Runner(manifest, options)
        for _ in range(cut):
            assert before.step() is True
        after = Runner(manifest, options, snapshot=before.log.dump())
        after.run()
        assert after.log.dump() == expected

@pytest.mark.retrieval
def test_parent_order_across_restart():
    manifest = [
        {"id": "a", "value": {"z": 1, "a": 2}},
        {"id": "z"},
        {"id": "child", "needs": ["z", "a", "z"], "value": {"y": 1, "b": 2},
         "op": "observe", "undo": "observe"},
        {"id": "bad", "op": "fail"},
    ]
    cache = {"z": {"z": 3, "a": 4}}
    options = {"rollback": True}
    for restart in (False, True):
        seen = []

        def observe(value, inputs):
            seen.append((list(value), list(inputs), [list(v) for v in inputs.values()]))
            return value

        plugins = {"observe": observe}
        r = Runner(manifest, options, plugins, cache)
        for _ in range(5):
            assert r.step() is True
            if restart:
                r = Runner(manifest, options, plugins, cache, r.log.dump())
        assert r.step() is False
        assert seen == [
            (["y", "b"], ["z", "a"], [["a", "z"], ["a", "z"]]),
            (["b", "y"], ["z", "a"], [["a", "z"], ["a", "z"]]),
        ]


def receipt(budget):
    return {"op": "release", "retries": budget}


def record(node, attempt, error=None, retry=False):
    return dict(node=node, attempt=attempt, error=error, retry=retry)


@pytest.mark.plan_contract
def test_undo_budget_at_startup():
    for invalid in (False, True, None, 0.0, -1, "1"):
        manifest = [{"id": "bad", "op": "fail"}, {"id": "after", "undo": receipt(invalid)}]
        plugins = {"release": lambda v, p: None}
        with pytest.raises(ValueError, match=r"^undo\.retries$"):
            Runner(manifest, on, plugins, cache={"after": 3})
        assert Runner(manifest, plugins=plugins).run() == {"bad": "failed", "after": "ok"}


@pytest.mark.core_logic
def test_lost_ack_uses_one_business_key():
    committed, calls = set(), []

    def release(value, parents):
        key = tuple(value["key"])
        calls.append(value)
        if key not in committed:
            committed.add(key)
            raise TimeoutError("已提交")
        return False

    manifest = [{"id": "a:b", "value": 0, "undo": receipt(1)},
                {"id": "a", "value": 0, "undo": receipt(1)},
                {"id": "b:c", "op": "fail"}]
    r = Runner(manifest, {"rollback": True}, {"release": release})
    assert r.run() == {"a:b": "ok", "a": "ok", "b:c": "failed"}
    assert committed == {("b:c", "a"), ("b:c", "a:b")}
    assert calls == [
        dict(key=["b:c", node], attempt=n, result=0, last_error=last)
        for node in ("a", "a:b") for n, last in [(1, None), (2, "已提交")]
    ]
    assert json.loads(r.log.dump())["undo"] == [
        row for node in ("a", "a:b")
        for row in (record(node, 1, "已提交", True), record(node, 2))
    ]
    assert r.run() == r.log.states() and len(calls) == 4


@pytest.mark.core_logic
def test_mixed_recovery_every_boundary():
    manifest = [
        {"id": "child", "op": "sum", "needs": ["hit", "root"], "undo": receipt(2)},
        {"id": "root", "value": 2, "undo": receipt(1)},
        {"id": "hit", "undo": receipt(9)},
        {"id": "side", "value": 17, "undo": "old"},
        {"id": "stop", "op": "fail", "value": "停", "retries": 1},
        {"id": "later", "undo": receipt(1)},
    ]
    expected = [
        {"node": "side", "error": "忙"},
        record("child", 1, "忙", True), record("child", 2, "再忙", True),
        record("child", 3), record("root", 1, "忙", True), record("root", 2, "再忙"),
    ]
    transcript = [("side", 17), ("child", 1), ("child", 2), ("child", 3),
                  ("root", 1), ("root", 2)]
    states = dict(root="ok", hit="cached", child="ok", side="ok", stop="failed")
    report = dict(remaining=1, attempts=5, errors={"stop": "停"})

    def replay(cuts):
        events, snapshots = [], []

        def old(value, inputs):
            events.append(("side", value))
            raise TimeoutError("忙")

        def release(value, inputs):
            n = value["attempt"]
            events.append((value["key"][1], n))
            if n < 3:
                raise TimeoutError("忙" if n == 1 else "再忙")

        def start(snapshot=None):
            return Runner(manifest, on, {"old": old, "release": release}, {"hit": 4}, snapshot)

        runner = start()
        for tick in range(1, 12):
            assert runner.step() is True
            snap = runner.log.dump()
            data = json.loads(snap)
            count = max(0, tick - 5)
            assert events == transcript[:count]
            assert len(data["rows"]) == min(tick, 5)
            if count:
                assert set(data) == {"version", "rows", "undo"} and data["version"] == 2
                assert data["undo"] == expected[:count]
            else:
                assert set(data) == {"version", "rows"} and data["version"] == 1
            if tick >= 5:
                assert runner.report() == report
            assert snap == json.dumps(data, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
            assert Journal(snap).dump() == snap
            snapshots.append(snap)
            if tick in cuts:
                runner = start(snap)
        assert runner.step() is False and runner.run() == states
        assert events == transcript and runner.log.dump() == snapshots[-1]
        return snapshots

    uninterrupted = replay(set())
    assert replay(set(range(1, 12))) == uninterrupted
    assert replay({2, 5, 7, 10}) == uninterrupted


@pytest.mark.retrieval
def test_retry_rebuilds_isolated_arguments():
    class LostReply(TimeoutError):
        pass

    seen = []

    def release(value, inputs):
        result = value["result"]
        seen.append((value["key"].pop(), value["last_error"], list(result),
                     result["z"].pop(), list(inputs), list(inputs["z"]), inputs["a"].pop()))
        inputs["z"].clear()
        if len(seen) < 3:
            raise LostReply("" if len(seen) == 1 else "二")

    manifest = [{"id": "a", "value": [7]}, {"id": "z"},
                {"id": "c", "value": {"z": [5], "a": 9}, "needs": ["z", "a", "z"],
                 "undo": receipt(2)}, {"id": "bad", "op": "fail"}]
    cache = {"z": {"z": 1, "a": 2}}
    plugins = {"release": release}
    runner = Runner(manifest, {"rollback": True}, plugins, cache)
    for _ in range(6):
        assert runner.step() is True
    runner = Runner(manifest, {"rollback": True}, plugins, cache, runner.log.dump())
    assert runner.step() is True and runner.step() is False
    assert seen == [
        ("c", last, ["a", "z"], 5, ["z", "a"], ["a", "z"], 7) for last in (None, "", "二")
    ]
    assert runner.log.inputs(["a", "z", "c"]) == {
        "a": [7], "z": {"a": 2, "z": 1}, "c": {"a": 9, "z": [5]}}


@pytest.mark.plan_contract
def test_same_message_distinct_terminal_errors():
    events = []

    def release(value, inputs):
        node = value["key"][1]
        events.append((node, value["attempt"]))
        if node == "permanent":
            raise RuntimeError("timeout")
        raise TimeoutError("timeout")

    manifest = [{"id": "zero", "undo": receipt(0)},
                {"id": "permanent", "undo": receipt(3)},
                {"id": "bad", "op": "fail", "retries": 0}]
    plugins = {"release": release}
    runner = Runner(manifest, on, plugins)
    for _ in range(4):
        assert runner.step() is True
    after = Runner(manifest, on, plugins, snapshot=runner.log.dump())
    after.run()
    assert events == [("permanent", 1), ("zero", 1)]
    assert json.loads(after.log.dump())["undo"] == [
        record("permanent", 1, "timeout"), record("zero", 1, "timeout")]
    assert after.report()["attempts"] == 3


def recovery_prefix():
    manifest = [{"id": "a", "undo": "old"}, {"id": "b", "value": 8, "undo": receipt(2)},
                {"id": "stop", "op": "fail", "value": "x"}]
    rows = [dict(node="a", state="ok", attempts=1, value=None),
            dict(node="b", state="ok", attempts=1, value=8),
            dict(node="stop", state="failed", attempts=1, value="x")]
    return manifest, rows


@pytest.mark.core_logic
def test_resume_pending_from_wire():
    manifest, rows = recovery_prefix()
    calls = []
    plugins = {"release": lambda v, p: calls.append(v), "old": lambda v, p: calls.append("old")}
    history = [record("b", 1, "一", True), record("b", 2, "二", True)]
    snap = json.dumps(dict(version=2, rows=rows, undo=history))
    r = Runner(manifest, {"rollback": True}, plugins, snapshot=snap)
    assert not calls and r.step() is True
    assert calls == [dict(key=["stop", "b"], attempt=3, result=8, last_error="二")]
    assert json.loads(r.log.dump())["undo"] == history + [record("b", 3)]
    assert r.step() is True and calls[-1] == "old" and not r.step()
    done = Runner(manifest, {"rollback": True}, plugins, snapshot=r.log.dump())
    assert done.step() is False and len(calls) == 2


@pytest.mark.plan_contract
def test_history_cannot_skip_or_replay_work():
    manifest, rows = recovery_prefix()
    calls = []
    plugins = {op: lambda v, p: calls.append(v) for op in ("release", "old")}
    legacy = dict(node="a", error=None)
    pending = record("b", 1, "x", True)
    for prefix, history in [
        (rows[:-1], [record("b", 1)]),
        (rows, [legacy]),
        (rows, [pending, legacy]),
        (rows, [record("b", 1), record("b", 2)]),
        (rows, [record("b", 1), legacy, legacy]),
        (rows, [pending, record("b", 3)]),
        (rows, [pending, record("b", 2, "x", True), record("b", 3, "x", True)]),
    ]:
        snap = json.dumps(dict(version=2, rows=prefix, undo=history))
        with pytest.raises(ValueError, match="^undo history$"):
            Runner(manifest, {"rollback": True}, plugins, snapshot=snap)
    assert not calls


@pytest.mark.retrieval
def test_history_matches_operator_protocol():
    manifest, rows = recovery_prefix()
    plugins = {op: lambda v, p: None for op in ("release", "old")}
    for history in [
        [dict(node="b", error=None)], [record("b", 1), record("a", 1)],
        [record("b", True)], [record("b", 1.0)], [record("b", 1, "x", 1)],
        [record("b", 1, None, True)], [record("b", 1, 0)],
        [dict(record("b", 1), cursor=1)], [record("b", 1), dict(node="a", error=False)],
    ]:
        snap = json.dumps(dict(version=2, rows=rows, undo=history))
        with pytest.raises(ValueError, match="^undo history$"):
            Runner(manifest, {"rollback": True}, plugins, snapshot=snap)


@pytest.mark.regression
def test_stress_timeout_then_permanent_from_snapshot():
    manifest, rows = recovery_prefix()
    pending = record("b", 1, "", True)
    calls = []

    def release(value, inputs):
        calls.append(value)
        raise RuntimeError("")

    plugins = {"release": release, "old": lambda v, p: calls.append("old")}
    snap = json.dumps(dict(version=2, rows=rows, undo=[pending]))
    runner = Runner(manifest, on, plugins, snapshot=snap)
    assert runner.step() is True
    assert calls == [dict(key=["stop", "b"], attempt=2, result=8, last_error="")]
    runner = Runner(manifest, on, plugins, snapshot=runner.log.dump())
    assert runner.step() is True and runner.step() is False and calls[1:] == ["old"]
    assert json.loads(runner.log.dump())["undo"] == [
        pending, record("b", 2, ""), dict(node="a", error=None)]


@pytest.mark.regression
def test_stress_forward_retry_before_rollback():
    manifest = [{"id": "p", "undo": "old"}, {"id": "x", "op": "flaky", "needs": ["p"],
                 "retries": 1, "undo": receipt(0)}, {"id": "stop", "op": "fail", "retries": 0},
                {"id": "tail", "undo": "old"}]
    calls = []

    def flaky(value, inputs):
        calls.append(inputs["p"].pop())
        if len(calls) == 1:
            raise TimeoutError("forward")
        return {"z": 1, "a": 2}

    def release(value, inputs):
        calls.append((value["key"], list(value["result"]), inputs["p"].pop()))
        raise TimeoutError("undo")

    plugins = {"flaky": flaky, "release": release, "old": lambda v, p: calls.append("old")}
    snap = None
    for _ in range(4):
        runner = Runner(manifest, on, plugins, {"p": [8]}, snap)
        assert runner.step() is True
        snap = runner.log.dump()
    assert not Runner(manifest, on, plugins, {"p": [8]}, snap).step()
    assert calls == [8, 8, (["stop", "x"], ["a", "z"], 8)]
    assert json.loads(snap)["undo"] == [record("x", 1, "undo")]
    assert runner.report() == dict(remaining=1, attempts=3, errors={"stop": "None"})


fair = {"rollback": True, "undo_order": "fair"}


@pytest.mark.retrieval
def test_transfer_basic_independent_release():
    manifest = [{"id": "a", "value": 4, "undo": "old"},
                {"id": "b", "undo": receipt(1)}, {"id": "stop", "op": "fail"}]
    calls = []

    def release(value, parents):
        calls.append((value["attempt"], value["last_error"]))
        if value["attempt"] == 1:
            raise TimeoutError("busy")

    plugins = {"release": release, "old": lambda v, p: calls.append(v)}
    assert settings(fair) == settings({"rollback": True})
    runner = Runner(manifest, fair, plugins)
    assert runner.run() == {"a": "ok", "b": "ok", "stop": "failed"}
    assert calls == [(1, None), 4, (2, "busy")]
    assert json.loads(runner.log.dump())["undo"] == [
        record("b", 1, "busy", True), dict(node="a", error=None), record("b", 2)]


@pytest.mark.core_logic
def test_transfer_block_through_cached_and_unmanaged():
    manifest = [{"id": "leaf", "needs": ["plain"], "undo": receipt(3)},
                {"id": "side", "undo": receipt(1)}, {"id": "root", "value": 8, "undo": "old"},
                {"id": "hit", "needs": ["root"], "undo": "old"},
                {"id": "plain", "needs": ["hit"]}, {"id": "stop", "op": "fail"}]
    calls = []

    def release(value, inputs):
        name = value["key"][1]
        calls.append((name, value["last_error"]))
        if value["attempt"] == 1:
            raise TimeoutError(name)
        if name == "leaf":
            raise RuntimeError("permanent")

    plugins = {"release": release, "old": lambda v, p: calls.append(v)}
    expected = [record("leaf", 1, "leaf", True), record("side", 1, "side", True),
                record("leaf", 2, "permanent"), dict(node="root", error=None), record("side", 2)]
    snap = None
    for tick in range(1, 12):
        runner = Runner(manifest, fair, plugins, {"hit": 5}, snap)
        assert runner.step() is True
        snap = runner.log.dump()
        assert json.loads(snap).get("undo", []) == expected[:max(0, tick - 6)]
    assert not Runner(manifest, fair, plugins, {"hit": 5}, snap).step()
    assert calls == [("leaf", None), ("side", None), ("leaf", "leaf"), 8, ("side", "side")]


@pytest.mark.core_logic
def test_transfer_multiple_unconfirmed_receipts():
    manifest = [{"id": "z", "value": [1], "undo": receipt(1)},
                {"id": "a", "value": [2], "undo": receipt(2)},
                {"id": "stop", "op": "fail"}, {"id": "tail"}]
    expected = [record("a", 1, "", True), record("z", 1, "z1", True),
                record("a", 2, "a2", True), record("z", 2, "z2"), record("a", 3)]

    def run(cuts):
        calls = []

        def release(value, inputs):
            name, n = value["key"].pop(), value["attempt"]
            calls.append((name, n, value["last_error"], value["result"].pop()))
            if n < 3:
                raise TimeoutError("" if (name, n) == ("a", 1) else f"{name}{n}")
            return False

        plugins = {"release": release}
        runner = Runner(manifest, fair, plugins)
        dumps = []
        for tick in range(1, 9):
            assert runner.step() is True
            snap = runner.log.dump()
            dumps.append(snap)
            assert json.loads(snap).get("undo", []) == expected[:max(0, tick - 3)]
            if tick in cuts:
                runner = Runner(manifest, fair, plugins, snapshot=snap)
        assert runner.step() is False
        assert calls == [("a", 1, None, 2), ("z", 1, None, 1), ("a", 2, "", 2),
                         ("z", 2, "z1", 1), ("a", 3, "a2", 2)]
        assert runner.report() == dict(remaining=1, attempts=3, errors={"stop": "None"})
        assert runner.log.inputs(["a", "z"]) == {"a": [2], "z": [1]}
        return dumps

    assert run(set()) == run(range(1, 9)) == run({3, 5, 7})


@pytest.mark.plan_contract
def test_transfer_replay_requires_exact_ready_winner():
    manifest = [{"id": "root", "undo": "old"}, {"id": "b", "undo": receipt(1)},
                {"id": "c", "undo": receipt(2), "needs": ["root"]},
                {"id": "stop", "op": "fail"}]
    rows = [dict(node=n, value=None, state="ok", attempts=1) for n in ("root", "b", "c")]
    rows.append(dict(node="stop", value="None", state="failed", attempts=1))
    c1, b1 = record("c", 1, "x", True), record("b", 1, "y", True)
    c2, b2 = record("c", 2), record("b", 2)
    root = dict(node="root", error=None)
    calls = []
    plugins = {"release": lambda v, p: calls.append(v), "old": lambda v, p: calls.append("old")}

    def restore(history):
        snap = json.dumps(dict(version=2, rows=rows, undo=history))
        return Runner(manifest, fair, plugins, snapshot=snap)

    for history in ([c1, c2], [c1, root], [c1, b1, b2], [c1, b1, record("c", 1)],
                    [c1, b1, c2, b2], [c1, b1, c2, root, record("b", 2, "y", True)]):
        with pytest.raises(ValueError, match="^undo history$"):
            restore(history)
    runner = restore([c1, b1])
    assert not calls
    runner.run()
    assert calls == [dict(key=["stop", "c"], attempt=2, result=None, last_error="x"), "old",
                     dict(key=["stop", "b"], attempt=2, result=None, last_error="y")]
    assert json.loads(runner.log.dump())["undo"] == [c1, b1, c2, root, b2]


@pytest.mark.core_logic
def test_transfer_all_small_schedules():
    from itertools import combinations, permutations, product

    # Enumerate complete legal transcripts, not the runner's next-step selection.
    names = ("z", "a", "q")
    pairs = list(combinations(range(3), 2))
    for flags, counts in product(product((0, 1), repeat=3), product((1, 2), repeat=3)):
        edges = [pair for pair, flag in zip(pairs, flags) if flag]
        manifest = [{"id": name, "needs": [names[p] for p, child in edges if child == i],
                     "undo": receipt(1)} for i, name in enumerate(names)]
        manifest.append({"id": "stop", "op": "fail"})
        events = [(n, -i) for i, count in enumerate(counts) for n in range(1, count + 1)]
        before = [((1, -i), (2, -i)) for i, count in enumerate(counts) if count == 2]
        before += [((counts[child], -child), (1, -parent)) for parent, child in edges]
        best = min(seq for seq in permutations(events)
                   if all(seq.index(a) < seq.index(b) for a, b in before))

        def release(value, parents):
            if value["attempt"] < counts[names.index(value["key"][1])]:
                raise TimeoutError("pending")

        runner = Runner(manifest, fair, {"release": release})
        runner.run()
        history = json.loads(runner.log.dump())["undo"]
        assert [(row["node"], row["attempt"]) for row in history] == [
            (names[-rank], n) for n, rank in best], (edges, counts)
