import pytest

from src.api import Gateway


def req(**changes):
    return dict({"tenant": "acme", "model": "default", "prompt": "hi"}, **changes)


def ok(provider, prompt):
    return 200, {"text": prompt.upper(), "inputs": 3, "outputs": 2}

from src.billing import Receipt, quote


def d(n, **extra):
    return dict(kind="delta", tokens=n, **extra)


@pytest.mark.retrieval
def test_zero_wins():
    assert quote(2, [d(0, seq=0), d(4, seq=0), d(1), d(1)]) == Receipt(2, 2, 14)


@pytest.mark.core_logic
def test_reordered_stream():
    events = [d(3, seq=7), d(1, seq=2), d(2, seq=7), d(4, seq=4)]
    for _ in range(2):
        assert quote(0, iter(events)) == Receipt(0, 8, 40)


@pytest.mark.retrieval
def test_high_water_mark():
    events = [dict(kind="cache", tokens=v) for v in (1, 4, 2)]
    assert quote(7, events) == Receipt(7, 0, 10)
    assert quote(3, events) == Receipt(3, 0, 3)


@pytest.mark.plan_contract
def test_no_overread():
    it = iter([d(1), {"kind": "done"}, d(8)])
    assert quote(1, it) == Receipt(1, 1, 7)
    assert next(it) == d(8)


@pytest.mark.core_logic
def test_buffered_response():
    def upstream(provider, prompt):
        events = [dict(kind="cache", tokens=2, seq=3), d(3, seq=3),
                  dict(kind="usage", tokens=33), {"kind": "done"}, d(1)]
        return 200, dict(text="x", inputs=6, events=events)

    assert Gateway().handle(req(), upstream, 1)["usage"] == {
        "inputs": 6, "outputs": 3, "credits": 25,
    }


@pytest.mark.regression
def test_flat_and_empty():
    assert Gateway().handle(req(), ok, 0)["usage"]["credits"] == 16
    assert quote(0, []) == Receipt(0, 0, 0)

@pytest.mark.retrieval
def test_debug_cache_is_not_a_receipt():
    debug = {"kind": "usage", "cache": {"tokens": 9}}
    assert quote(10, [debug]) == Receipt(10, 0, 20)
    events = iter([{"kind": "cache", "tokens": 3}, debug,
                   {"kind": "prefetch", "tokens": 8}, d(2)])
    assert quote(10, events) == Receipt(10, 2, 27)


@pytest.mark.core_logic
def test_cache_reconnect_window():
    snapshots = [dict(kind="cache", seq=4, tokens=n) for n in (2, 7, 3)]
    late = {"kind": "cache", "tokens": 10}
    stream = iter([*snapshots, d(1, seq=4), {"kind": "done"}, late])
    assert quote(10, stream) == Receipt(10, 1, 18)
    assert next(stream) == late
