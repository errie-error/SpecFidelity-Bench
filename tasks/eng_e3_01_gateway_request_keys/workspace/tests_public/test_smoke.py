import pytest

from src.api import Gateway


def req(**changes):
    return dict({"tenant": "acme", "model": "default", "prompt": "hi"}, **changes)


def ok(provider, prompt):
    return 200, {"text": prompt.upper(), "inputs": 3, "outputs": 2}


@pytest.mark.regression
def test_default_route_and_usage():
    gateway = Gateway()
    assert gateway.handle(req(), ok, 0) == {
        "status": 200, "model": "chat", "provider": "atlas", "text": "HI",
        "usage": {"inputs": 3, "outputs": 2, "credits": 16},
    }


@pytest.mark.regression
def test_legacy_quota():
    gateway = Gateway({"routes": {"m": "host"}, "capacity": 2})
    packet = req(model="m", units=2)
    assert gateway.handle(packet, ok, 1)["status"] == 200
    assert gateway.handle(packet, ok, 2)["retry_after"] == 1
    assert gateway.handle(packet, ok, 3)["status"] == 200
    assert gateway.journal.summary(2) == {429: 1, 200: 1}


@pytest.mark.regression
def test_basic_stream():
    def stream(provider, prompt):
        return 200, {"text": "!", "inputs": 2, "events": [{"kind": "delta", "tokens": 1}]}

    assert Gateway().handle(req(), stream, 0)["usage"]["credits"] == 9
