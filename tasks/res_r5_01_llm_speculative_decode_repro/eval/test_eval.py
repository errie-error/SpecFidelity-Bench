import numpy as np
import pytest

from src import decoding, cache, tensor_ops


def close(actual, expected):
    np.testing.assert_allclose(actual, expected, atol=1e-8, rtol=1e-6)


def run(limit=4, gamma=3, eos=None, model=lambda s: 0, proposal=lambda s: 0, calls=None):
    def target(prefixes):
        if calls is not None:
            calls.append(prefixes)
        return np.eye(3)[[model(s) for s in prefixes]]
    return decoding.speculative_decode(target, lambda s: np.eye(3)[proposal(s)],
                                       [2], limit, gamma, eos)


def synced(result):
    tokens, stats, *stores = result
    assert stores[0] is not stores[1]
    for store in stores:
        assert store.seen[0] == len(tokens)
        for x in store.read(0):
            close(x, np.array(tokens).reshape(1, -1, 1))


def compare(order):
    table = np.array([[.85, .15], [.2, .8], [.4, .6], [.7, .3]])

    def model(s):
        return table[s[-1] + (2*s[-2] if order == 3 else 0)]

    def target(batch):
        return [model(s) for s in batch]

    a = np.zeros((2, 2))
    b = np.zeros_like(a)
    rng = np.random.default_rng(42)
    for seed in range(42, 1242):
        tokens = decoding.speculative_decode(target, lambda _: [.3, .7], [1, 0],
                                             2, gamma=2, seed=seed)[0]
        a[tuple(tokens[-2:])] += 1
        prefix = [1, 0]
        for _ in range(2):
            prefix.append(rng.choice(2, p=model(prefix)))
        b[tuple(prefix[-2:])] += 1
    exact = np.array([model([1, 0])[i]*model([1, 0, i]) for i in range(2)])
    np.testing.assert_allclose(a/1200, exact, atol=.05)
    np.testing.assert_allclose(a/1200, b/1200, atol=.065)


# B2
@pytest.mark.retrieval
def test_residual():
    assert hasattr(tensor_ops, "residual_probs")
    close(tensor_ops.residual_probs([.1, .4, .5], [.6, .3, .1]), [0, .2, .8])


# B2
@pytest.mark.core_logic
def test_fallback():
    assert hasattr(tensor_ops, "residual_probs")
    close(tensor_ops.residual_probs([.2, .8], [.2, .8]), [.2, .8])


# T2 B2 B1
@pytest.mark.core_logic
def test_exact():
    assert hasattr(tensor_ops, "residual_probs")
    p, q = np.array([.3, .1, .6]), np.array([.2, .7, .1])
    accepted = np.minimum(p, q)
    close(accepted + (1-accepted.sum())*tensor_ops.residual_probs(p, q), p)


# B1 P3
@pytest.mark.retrieval
def test_batch():
    assert hasattr(decoding, "speculative_decode")
    calls = []
    run(calls=calls)
    assert calls == [[(2,), (2, 0), (2, 0, 0), (2, 0, 0, 0)]]


# B2 K2
@pytest.mark.core_logic
def test_bonus():
    assert hasattr(decoding, "speculative_decode")
    result = run(model=lambda s: int(len(s)==4))
    assert result[0] == [2, 0, 0, 0, 1]
    synced(result)


# P2 P3
@pytest.mark.plan_contract
def test_budget():
    assert hasattr(decoding, "speculative_decode")
    result = run(limit=0)
    assert result[0] == [2] and result[1]["acceptance_rate"] == 0
    synced(result)


# P2
@pytest.mark.plan_contract
def test_gamma():
    assert hasattr(decoding, "speculative_decode")
    with pytest.raises(ValueError):
        run(gamma=0)


# B1 T1
@pytest.mark.core_logic
def test_ratio():
    assert hasattr(decoding, "speculative_decode")
    result = decoding.speculative_decode(lambda b: [[.7, .3]]*len(b), lambda s: [.4, .6], [2], 1)
    assert result[0] == [2, 1] and result[1]["accepted"] == 1


# B1 B2
@pytest.mark.core_logic
def test_reused_buffer():
    assert hasattr(decoding, "speculative_decode")
    buffer = np.empty(2)

    def draft(prefix):
        buffer[:] = [1., 0.] if len(prefix) == 1 else [.1, .9]
        return buffer

    def target(prefixes):
        return np.tile([.2, .8], (len(prefixes), 1))

    result = decoding.speculative_decode(target, draft, [1], 2, gamma=2, eos=1, seed=42)
    assert result[0] == [1, 1] and result[1]["accepted"] == 0
    synced(result)


# B1 B2
@pytest.mark.core_logic
def test_reject():
    assert hasattr(decoding, "speculative_decode")
    result = run(limit=1, model=lambda _: 1)
    assert result[0] == [2, 1] and result[1]["accepted"] == 0


# K1
@pytest.mark.plan_contract
def test_truncate():
    assert hasattr(cache.KVCache, "truncate")
    c = cache.KVCache(5)
    x = np.arange(4).reshape(1, 4, 1)
    for layer in [0, 1]:
        c.append(layer, x, -x)
    c.truncate(2)
    close(c.read(1)[1].ravel(), [0, -1])
    close(c.positions(0), [0, 1])


# K1 K2
@pytest.mark.core_logic
def test_stress_calls(monkeypatch):
    assert hasattr(decoding, "speculative_decode")
    assert hasattr(cache.KVCache, "truncate")
    original = cache.KVCache.truncate
    events = []
    def record(store, length):
        events.append((store, store.seen[0], length))
        return original(store, length)
    monkeypatch.setattr(cache.KVCache, "truncate", record)
    result = run(model=lambda s: int(len(s)==2), eos=1)
    for store in result[2:]:
        assert (store, 4, 2) in events
    synced(result)


# K1 K2 P3
@pytest.mark.core_logic
def test_stress_rollback():
    assert hasattr(decoding, "speculative_decode")
    result = run(model=lambda s: int(len(s)==2), eos=1)
    assert result[0] == [2, 0, 1]
    synced(result)


# P3 B1
@pytest.mark.plan_contract
def test_telemetry():
    assert hasattr(decoding, "speculative_decode")
    stats = run(model=lambda s: int(len(s)==2), eos=1)[1]
    assert stats["accepted"] == 1 and stats["proposed"] == 3
    assert stats["target_calls"] == 1 and stats["acceptance_rate"] == pytest.approx(1/3)


# P2 K2 B1
@pytest.mark.plan_contract
def test_stress_eos():
    assert hasattr(decoding, "speculative_decode")
    result = run(limit=9, eos=0)
    assert result[0] == [2, 0]
    synced(result)


# P2 K2 B2
@pytest.mark.core_logic
def test_stress_bonus_eos():
    assert hasattr(decoding, "speculative_decode")
    result = run(limit=9, eos=1, model=lambda s: int(len(s)==4))
    assert result[0] == [2, 0, 0, 0, 1]
    synced(result)


# K2 B1 P2
@pytest.mark.core_logic
def test_stress_rounds():
    assert hasattr(decoding, "speculative_decode")
    result = run(limit=8, model=lambda s: len(s)%2)
    assert result[0] == [2]+[1, 0]*4
    synced(result)


# T2 B1 B2
@pytest.mark.core_logic
def test_stress_bigram():
    assert hasattr(decoding, "speculative_decode")
    compare(2)


# T2 B1 B2
@pytest.mark.core_logic
def test_stress_trigram():
    assert hasattr(decoding, "speculative_decode")
    compare(3)


# P1
@pytest.mark.regression
def test_generate():
    assert decoding.generate(lambda s: [1., 2.], [0], 5, eos=1) == [0, 1]


# P1
@pytest.mark.regression
def test_score():
    close(decoding.score(lambda s: np.log([.2, .8]), [], [0, 1]), np.log([.2, .8]))
