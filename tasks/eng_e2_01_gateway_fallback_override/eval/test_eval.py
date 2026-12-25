import pytest

from src.api import Gateway


def req(**changes):
    return dict({"tenant": "acme", "model": "default", "prompt": "hi"}, **changes)


def ok(provider, prompt):
    return 200, {"text": prompt.upper(), "inputs": 3, "outputs": 2}

from src.router import Route, dispatch


def run(*codes, providers="abcd"):
    calls = []

    def send(provider, prompt):
        assert prompt == "hello"
        calls.append(provider)
        return codes[min(len(calls), len(codes)) - 1], {"n": len(calls)}

    result = dispatch(Route("m", tuple(providers)), "hello", send)
    assert result.attempts == list(zip(calls, codes))
    return "".join(calls), result


@pytest.mark.retrieval
def test_final_override():
    assert run(429, 200)[0] == "aa"


@pytest.mark.retrieval
def test_terminal_set():
    for status in (500, 501, 599, 400, 301, 204):
        assert run(status, 200)[0] == "a"


@pytest.mark.core_logic
def test_retry_scope():
    assert run(504, 429, 504, 200)[0] == "aabb"


@pytest.mark.plan_contract
def test_global_cap():
    calls, out = run(502, 503, 429, 504, 200)
    assert calls == "abcc"
    assert (out.provider, out.status, out.body) == ("c", 504, {"n": 4})


@pytest.mark.core_logic
def test_last_host():
    assert run(503, 504, 429, providers="ab")[0] == "abb"
    assert run(504, 403, 200)[0] == "aa"


@pytest.mark.regression
def test_single_debit():
    gateway = Gateway()
    codes = iter([503, 200])
    gateway.handle(req(units=4), lambda p, q: (next(codes), ok(p, q)[1]), 0)
    row, = gateway.journal.rows()
    assert row["left"] == 8
    assert row["attempts"] == [["atlas", 503], ["swift", 200]]

@pytest.mark.plan_contract
def test_terminal_error_body():
    calls = []

    def send(provider, prompt):
        calls.append((provider, prompt))
        if len(calls) == 1:
            return 429, {"retry": True}
        return 500, b"opaque upstream failure"

    out = dispatch(Route("m", ("front", "backup")), "raw prompt", send)
    assert calls == [("front", "raw prompt")] * 2
    assert out.attempts == [("front", 429), ("front", 500)]
    assert (out.status, out.provider, out.body) == (500, "front", b"opaque upstream failure")
