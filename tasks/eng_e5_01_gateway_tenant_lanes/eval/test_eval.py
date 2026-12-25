import pytest

from src.api import Gateway


def req(**changes):
    return dict({"tenant": "acme", "model": "default", "prompt": "hi"}, **changes)


def ok(provider, prompt):
    return 200, {"text": prompt.upper(), "inputs": 3, "outputs": 2}

import json
from src.config import load, dump
from src.router import resolve
from src.limits import Limiter


def raw():
    return {"routes": {"chat": ["a", "b", "c"], "code": "d", "m": "e", "n": "f"},
            "aliases": {"default": "chat"}, "capacity": 7, "refill": 2,
            "lanes": {"acme": {"chat": {"first": "c", "weight": 3}, "code": {"first": "d"}}}}


@pytest.mark.retrieval
def test_snapshot():
    data = raw()
    s = load(data)
    assert data == raw()
    data["lanes"].clear()
    expected = raw()
    expected["lanes"]["acme"]["code"]["weight"] = 1
    expected["routes"].update(code=["d"], m=["e"], n=["f"])
    assert dump(s) == expected
    dump(s)["lanes"]["acme"]["chat"].clear()
    assert dump(s) == expected


@pytest.mark.plan_contract
def test_lane_validation():
    for m, p, w in [("default", "a", 1), ("chat", "d", 1), ("chat", "a", True),
                    ("bad", "b", 2), ("chat", "a", 0), ("chat", "a", 1.5)]:
        with pytest.raises(ValueError):
            load(raw() | {"lanes": {"x": {m: {"first": p, "weight": w}}}})


@pytest.mark.retrieval
def test_stable_promotion():
    s = load(raw())
    assert resolve(s, "default", "acme").providers == ("c", "a", "b")
    assert resolve(s, "chat", "other").providers == ("a", "b", "c")


@pytest.mark.core_logic
def test_bucket_partition():
    take = Limiter(load(raw())).take
    assert take("acme", "chat", 2, 0).left == 1
    assert take("acme", "code", 7, 0).charged == 7
    assert take("acme", "m", 7, 0).allowed
    assert not take("acme", "n", 1, 0).allowed
    assert take("other", "chat", 1, 0).left == 6

    data = raw()
    data["capacity"] = 6
    data["lanes"]["other"] = {"chat": {"first": "c", "weight": 3}}
    take = Limiter(load(data)).take
    for tenant in ("acme", "other"):
        decision = take(tenant, "chat", 2, 0)
        assert decision.allowed and decision.charged == 6 and decision.left == 0
        assert not take(tenant, "chat", 1, 0).allowed


@pytest.mark.core_logic
def test_weighted_wait():
    take = Limiter(load(raw())).take
    take("acme", "chat", 2, 0)
    denied = take("acme", "chat", 2, 0)
    assert not denied.allowed and denied.retry_after == 3
    assert denied.charged == 0 and denied.left == 1
    assert take("acme", "chat", 2, 3).charged == 6
    assert take("acme", "chat", 3, 9).retry_after is None


@pytest.mark.plan_contract
def test_request_to_jsonl():
    g = Gateway(dump(load(raw())))
    calls = []

    def send(p, q):
        calls.append(p)
        return (503, {}) if p == "c" else ok(p, q)

    assert g.handle(req(units=2), send, 4)["provider"] == "a"
    assert g.handle(req(model="chat"), send, 4) == {
        "status": 429, "error": "rate_limit", "retry_after": 1}
    assert calls == ["c", "a"]
    common = dict(tenant="acme", time=4, model="chat", left=1, first="c")
    expected = [dict(common, charged=6, status=200, attempts=[["c", 503], ["a", 200]]),
                dict(common, charged=0, status=429, attempts=[])]
    assert g.journal.rows() == expected
    assert [json.loads(x) for x in g.journal.export().splitlines()] == expected


@pytest.mark.core_logic
def test_failed_attempts_still_charged():
    g = Gateway(raw())
    assert g.handle(req(), lambda p, q: (503, {}), 0)["status"] == 503
    row, = g.journal.rows()
    assert row["left"] == 4 and row["charged"] == 3
    assert row["attempts"] == [["c", 503], ["a", 503], ["b", 503]]


@pytest.mark.regression
def test_no_lanes():
    g = Gateway()
    assert "lanes" not in dump(g.settings)
    assert g.handle(req(model="unknown"), ok, 1)["status"] == 404
    assert g.handle(req(), ok, 1)["provider"] == "atlas"
    row, = g.journal.rows()
    assert row["left"] == 11
    assert row.get("charged") == 1 and row.get("first") == "atlas"

@pytest.mark.retrieval
def test_exact_tenant_routing():
    data = raw()
    data["lanes"][" acme "] = {"chat": {"first": "b", "weight": 2}}
    settings = load(data)
    snapshot = dump(settings)
    assert set(snapshot["lanes"]) == {"acme", " acme "}
    restored = load(snapshot)
    assert resolve(restored, "default", " acme ").providers == ("b", "a", "c")
    assert resolve(restored, "default", "acme").providers == ("c", "a", "b")
    assert resolve(restored, "chat", "ACME").providers == ("a", "b", "c")


@pytest.mark.core_logic
def test_exact_tenant_buckets():
    data = raw()
    data["refill"] = 0
    data["lanes"] = {" acme ": {"chat": {"first": "b", "weight": 1}},
                     "acme": {"chat": {"first": "c"}}}
    gateway = Gateway(data)
    calls = []

    def send(provider, prompt):
        calls.append(provider)
        return ok(provider, prompt)

    for now, tenant in enumerate((" acme ", "acme")):
        assert gateway.handle(req(tenant=tenant, units=7), send, now)["status"] == 200
        assert gateway.handle(req(tenant=tenant, model="chat"), send, now + 1) == {
            "status": 429, "error": "rate_limit", "retry_after": None}
        assert gateway.handle(req(tenant=tenant, model="m", units=7), send, now + 1)["status"] == 200
    assert calls == ["b", "e", "c", "e"]
    assert [row["tenant"] for row in gateway.journal.rows()] == [" acme "] * 3 + ["acme"] * 3


@pytest.mark.plan_contract
def test_fallback_journal_format():
    data = raw()
    data["lanes"]["客户"] = {"chat": {"first": "b"}}
    gateway = Gateway(data)
    gateway.handle(req(tenant="客户"), lambda p, q: (503, {}) if p == "b" else ok(p, q), 5)
    expected = dict(time=5, tenant="客户", model="chat", first="b", left=6, charged=1,
                    status=200, attempts=[["b", 503], ["a", 200]])
    assert gateway.journal.rows() == [expected]
    assert gateway.journal.export() == json.dumps(expected, ensure_ascii=False, sort_keys=True) + "\n"


def scheduler():
    from src import router
    for entry in ("reserve_batch", "finish_batch"):
        assert callable(getattr(router, entry, None)), f"missing router.{entry}"
    return router.reserve_batch, router.finish_batch


def item(model, units=1, prompt="hi"):
    return {"model": model, "units": units, "prompt": prompt}


@pytest.mark.plan_contract
def test_batch_validation_before_quota():
    reserve, finish = scheduler()
    g = Gateway(raw())
    bad = {"status": 400, "error": "bad_request"}
    for items, expected in [
        ([], bad), ({}, bad), ([None], bad), ([item("ghost", prompt="")], bad),
        ([item("chat", 8), item("ghost", False)], {"status": 404, "error": "unknown_model"}),
        ([item("code", 7), item("chat", True), None], {"status": 400, "error": "bad_units"}),
    ]:
        assert reserve(g, "acme", "job", items, 0) == expected
        assert finish(g, "acme", "job", None, 0) == {"status": 404, "error": "unknown_batch"}
    assert reserve(g, "acme", "job", [item("code", 7), item("default", 2)], 0) == {"status": 202}
    assert reserve(g, "acme", "job", [], 0) == {"status": 409, "error": "duplicate_batch"}
    assert g.journal.rows() == []


@pytest.mark.core_logic
def test_atomic_mixed_bucket_wait():
    reserve, finish = scheduler()
    g = Gateway(raw())
    assert g.handle(req(units=2), ok, 0)["status"] == 200
    assert g.handle(req(model="m", units=7), ok, 0)["status"] == 200
    rows = g.journal.rows()
    work = [item("code", 7), item("m", 3), item("n", 4), item("default"), item("chat")]
    denied = {"status": 429, "error": "rate_limit", "retry_after": 4}
    assert reserve(g, "acme", "run", work, 0) == denied
    for extra in (item("default"), item("m")):
        assert reserve(g, "acme", "run", work + [extra], 0) == dict(denied, retry_after=None)
    assert finish(g, "acme", "run", ok, 0) == {"status": 404, "error": "unknown_batch"}
    assert g.journal.rows() == rows
    assert g.limiter.take("acme", "code", 7, 0).allowed
    assert reserve(g, "acme", "run", work, 3) == dict(denied, retry_after=1)
    assert reserve(g, "acme", "run", work, 4) == {"status": 202}
    assert g.handle(req(model="n"), ok, 4) == dict(denied, retry_after=None)
    assert len(finish(g, "acme", "run", ok, 4)["results"]) == len(work)


@pytest.mark.core_logic
def test_pending_refill_ceiling():
    reserve, finish = scheduler()
    g = Gateway(raw())
    assert reserve(g, "acme", "a", [item("default")], 0) == {"status": 202}
    assert g.handle(req(), ok, 0)["status"] == 200
    blocked = {"status": 429, "error": "rate_limit", "retry_after": None}
    assert g.handle(req(units=2), ok, 8) == blocked
    assert g.journal.rows()[-1]["left"] == 4
    assert reserve(g, "acme", "b", [item("chat", 2)], 8) == blocked
    assert finish(g, "acme", "a", ok, 8)["state"] == "settled"
    assert g.handle(req(units=2), ok, 8) == dict(blocked, retry_after=1)
    assert g.handle(req(units=2), ok, 9)["status"] == 200


@pytest.mark.core_logic
def test_settle_after_idle_interval():
    reserve, finish = scheduler()
    g = Gateway(raw())
    assert reserve(g, "acme", "q", [item("m", 4), item("n", 2)], 0) == {"status": 202}
    assert g.limiter.take("acme", "n", 1, 0).left == 0
    assert finish(g, "acme", "q", ok, 100)["state"] == "settled"
    assert [(r["left"], r["charged"]) for r in g.journal.rows()] == [(1, 4), (1, 2)]
    assert g.limiter.take("acme", "m", 2, 100).retry_after == 1
    assert g.limiter.take("acme", "n", 3, 101).left == 0


@pytest.mark.core_logic
def test_cancel_one_of_two_holds():
    reserve, finish = scheduler()
    g = Gateway(raw() | {"refill": 0})
    for batch_id in ("a", " a "):
        assert reserve(g, "acme", batch_id, [item("default"), item("code", 3)], 0) == {"status": 202}
    assert g.limiter.take("acme", "chat", 1, 1).left == 1
    assert g.limiter.take("acme", "code", 1, 1).left == 0
    cancelled = {"status": 200, "state": "cancelled", "results": []}
    assert finish(g, "acme", " a ", None, 2) == cancelled
    assert finish(g, "acme", " a ", lambda *_: pytest.fail("cancelled"), 3) == cancelled
    assert g.journal.rows() == []
    assert g.limiter.take("acme", "chat", 1, 3).left == 1
    assert g.limiter.take("acme", "code", 3, 3).left == 0
    assert reserve(g, "acme", " a ", [item("m")], 4) == {"status": 409, "error": "duplicate_batch"}
    assert len(finish(g, "acme", "a", ok, 5)["results"]) == 2
    assert [(r["batch_id"], r["left"]) for r in g.journal.rows()] == [("a", 1), ("a", 0)]


@pytest.mark.plan_contract
def test_partial_batch_settlement():
    reserve, finish = scheduler()
    g = Gateway(dump(load(raw() | {"capacity": 10, "refill": 0})))
    jobs = [item("default"), item("m", 3, "stream"), item("chat", 1, "stop"),
            item("default"), item("n", 2), item("code", 6)]
    assert reserve(g, "acme", "夜班", jobs, 1) == {"status": 202}
    assert g.limiter.take("acme", "code", 4, 1).left == 0
    calls = []

    def send(provider, prompt):
        calls.append((provider, prompt))
        if provider == "c":
            return 503, {}
        if prompt == "stop":
            return 400, {}
        if prompt == "stream":
            return 200, {"text": "!", "inputs": 2, "events": [{"kind": "delta", "tokens": 1}]}
        return ok(provider, prompt)

    assert finish(g, "acme", "夜班", send, 3) == {
        "status": 200, "state": "settled", "results": [
            dict(status=200, provider="a", model="chat", text="HI", usage=dict(inputs=3, outputs=2, credits=16)),
            dict(status=200, provider="e", model="m", text="!", usage=dict(inputs=2, outputs=1, credits=9)),
            dict(status=400, provider="a", error="upstream")]}
    assert calls == [("c", "hi"), ("a", "hi"), ("e", "stream"), ("c", "stop"), ("a", "stop")]
    common = dict(time=3, tenant="acme", batch_id="夜班", charged=3)
    chat = dict(common, model="chat", first="c", left=4)
    rows = [dict(chat, status=200, attempts=[["c", 503], ["a", 200]]),
            dict(common, model="m", first="e", left=7, status=200, attempts=[["e", 200]]),
            dict(chat, status=400, attempts=[["c", 503], ["a", 400]])]
    assert g.journal.rows("acme") == rows
    assert g.journal.summary(3) == {200: 2, 400: 1}
    assert g.journal.export() == "".join(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n" for r in rows)
    for model, amount in (("chat", 1), ("n", 7), ("code", 6)):
        assert g.handle(req(model=model, units=amount), ok, 3)["status"] == 200
        assert g.handle(req(model=model), ok, 3)["status"] == 429


@pytest.mark.regression
def test_detached_terminal_replay():
    reserve, finish = scheduler()
    g = Gateway(raw() | {"refill": 0})
    jobs = [{"model": "default", "prompt": "one", "tenant": "other"}]
    assert reserve(g, "acme", "x", jobs, 0) == {"status": 202}
    jobs[0].update(model="n", prompt="two", units=8)
    jobs.append(item("m"))
    first = finish(g, "acme", "x", ok, 2)
    assert first == {"status": 200, "state": "settled", "results": [
        dict(status=200, provider="c", model="chat", text="ONE", usage=dict(inputs=3, outputs=2, credits=16))]}
    first["results"][0]["usage"].clear()
    replay = finish(g, "acme", "x", None, 3)
    assert replay["state"] == "settled" and replay["results"][0]["usage"]["credits"] == 16
    replay["results"].clear()
    again = finish(g, "acme", "x", lambda *_: pytest.fail("resent"), 4)
    assert again["results"][0]["usage"]["credits"] == 16
    assert len(g.journal.rows()) == 1
    assert reserve(g, "acme", "x", [item("n")], 5) == {"status": 409, "error": "duplicate_batch"}
    assert g.limiter.take("acme", "chat", 1, 5).left == 1


@pytest.mark.retrieval
def test_batch_namespace_and_lane_choice():
    reserve, finish = scheduler()
    data = raw()
    data["lanes"][" acme "] = {"chat": {"first": "b"}}
    g, other = Gateway(data), Gateway(data)
    for instance, tenant, units in ((g, "acme", 2), (g, " acme ", 7), (other, "acme", 1)):
        assert reserve(instance, tenant, "1", [item("default", units)], 0) == {"status": 202}
    assert finish(g, "ACME", "1", None, 0) == {"status": 404, "error": "unknown_batch"}
    assert g.handle(req(tenant=" acme ", model="n", units=7), ok, 0)["status"] == 200
    assert finish(g, " acme ", "1", ok, 1)["results"][0]["provider"] == "b"
    assert finish(other, "acme", "1", None, 1)["state"] == "cancelled"
    assert finish(g, "acme", "1", ok, 1)["results"][0]["provider"] == "c"
    assert [row["charged"] for row in g.journal.rows(" acme ")] == [7, 7]
    assert [row["charged"] for row in g.journal.rows("acme")] == [6]
    assert other.journal.rows() == []
