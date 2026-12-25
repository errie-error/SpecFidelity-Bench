import pytest

from src.api import Gateway


def req(**changes):
    return dict({"tenant": "acme", "model": "default", "prompt": "hi"}, **changes)


def ok(provider, prompt):
    return 200, {"text": prompt.upper(), "inputs": 3, "outputs": 2}

from copy import deepcopy


@pytest.mark.retrieval
def test_error_order():
    g = Gateway()
    r = req(key=None, model="missing", units=True)
    for change, status, code in [
        ({"prompt": ""}, 400, "bad_request"), ({}, 400, "bad_key"),
        ({"key": "a"}, 404, "unknown_model"),
        ({"key": "a", "model": "fast"}, 400, "bad_units"),
    ]:
        assert g.handle(r | change, ok, 0) == {"status": status, "error": code}
    assert not g.journal.rows()


@pytest.mark.plan_contract
def test_ascii_key():
    g = Gateway()
    for key in ("", "a" * 33, "é", "k ", "x\n", 7, [], "."):
        assert g.handle(req(key=key), ok, 0) == {"status": 400, "error": "bad_key"}
    assert g.handle(req(key="A_9-" * 8), ok, 0)["status"] == 200


@pytest.mark.core_logic
def test_alias_snapshot():
    g = Gateway()
    packet = req(key="a", extra=[1])
    before = deepcopy(packet)
    first = g.handle(packet, ok, 0)
    assert packet == before
    original = deepcopy(first)
    first["usage"].clear()
    again = g.handle(req(key="a", model="chat", units=1), ok, 1)
    assert again == original
    again["usage"].clear()
    assert g.handle(packet, ok, 2) == original
    assert len(g.journal.rows()) == 1


@pytest.mark.plan_contract
def test_conflict_before_debit():
    g = Gateway()
    calls = []

    def send(p, q):
        calls.append(p)
        return ok(p, q)

    packet = req(key="k")
    answer = g.handle(packet, send, 0)
    for change in ({"units": 2}, {"prompt": "hi "}, {"model": "code"}):
        assert g.handle(packet | change, send, 0) == {"status": 409, "error": "key_conflict"}
    assert g.handle(packet | {"units": False}, send, 0)["error"] == "bad_units"
    assert g.handle(packet, send, 0) == answer
    assert calls == ["atlas"] and len(g.journal.rows()) == 1
    assert g.handle(req(units=11), ok, 0)["status"] == 200


@pytest.mark.core_logic
def test_fixed_expiry():
    g = Gateway()
    for t in (3, 62, 63):
        g.handle(req(key="x"), ok, t)
    assert [r["time"] for r in g.journal.rows()] == [3, 63]


@pytest.mark.retrieval
def test_success_only():
    g = Gateway()
    packet = req(key="a", units=12)
    assert g.handle(packet, lambda p, q: (403, {}), 0)["status"] == 403
    assert g.handle(packet, ok, 1)["status"] == 429
    created = lambda p, q: (201, ok(p, q)[1])
    assert g.handle(packet, created, 6)["status"] == 201
    assert g.handle(packet, ok, 7)["status"] == 201


@pytest.mark.regression
def test_isolation():
    calls = []

    def send(provider, prompt):
        calls.append((provider, prompt))
        return ok(provider, prompt)

    gateway = Gateway()
    for key in ("a", "b"):
        assert gateway.handle(req(key=key), send, 0)["status"] == 200
    assert calls == [("atlas", "hi"), ("atlas", "hi")]
    assert len(gateway.journal.rows("acme")) == 2

    for g in (Gateway(), Gateway()):
        for fields in ({"key": "K"}, {"key": "K", "tenant": "other"}, {}, {}):
            g.handle(req(**fields), ok, 0)
        assert len(g.journal.rows()) == 4

@pytest.mark.core_logic
def test_expired_key_rebinds():
    g = Gateway()
    calls = []

    def send(provider, prompt):
        calls.append((provider, prompt))
        return ok(provider, prompt)

    old = req(key="reuse")
    new = req(key="reuse", prompt="second", units=2)
    assert g.handle(old, send, 7)["status"] == 200
    fresh = g.handle(new, send, 67)
    assert fresh["status"] == 200 and fresh["text"] == "SECOND"
    assert g.handle(old, send, 68) == {"status": 409, "error": "key_conflict"}
    assert g.handle(new, send, 126) == fresh
    assert calls == [("atlas", "hi"), ("atlas", "second")]
    assert [r["time"] for r in g.journal.rows()] == [7, 67]
