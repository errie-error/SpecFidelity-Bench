import numpy as np
import pytest

from src import attention, cache


def close(actual, expected):
    np.testing.assert_allclose(actual, expected, atol=1e-8, rtol=1e-6)


def inputs():
    rng = np.random.default_rng(42)
    return [rng.normal(size=s) for s in [(2, 3, 5, 4), (2, 3, 5, 2), (2, 5, 3),
                                         (2, 5, 2), (3, 3, 4), (3, 3, 6)]]


def step(c, start=0, stop=5, absorbed=False, layer=0, beams=None):
    data = inputs()
    chunk = [x[..., start:stop, :] for x in data[:4]]
    if beams is not None:
        chunk = [x[beams] for x in chunk]
    return attention.mla_attention(*chunk, *data[4:], c, layer, absorbed)


def oracle():
    q, r, z, p, uk, uv = inputs()
    out = np.empty((2, 3, 5, 6))
    for b, h, t in np.ndindex(out.shape[:3]):
        prefix = z[b, :t+1]
        keys = np.hstack((prefix @ uk[h], attention.rope(p[b, :t+1], np.arange(t+1))))
        query = np.r_[q[b, h, t], attention.rope(r[b, h, t], t)]
        w = np.exp(keys @ query / np.sqrt(6))
        out[b, h, t] = (w / w.sum()) @ (prefix @ uv[h])
    return out


# B1 P3
@pytest.mark.retrieval
def test_scale():
    assert hasattr(attention, "mla_attention")
    assert hasattr(cache, "MLACache")
    close(step(cache.MLACache(5)), oracle())


# B2 P3
@pytest.mark.core_logic
def test_absorbed():
    assert hasattr(attention, "mla_attention")
    assert hasattr(cache, "MLACache")
    close(step(cache.MLACache(5), absorbed=True), oracle())


# B1 I1
@pytest.mark.core_logic
def test_causal():
    assert hasattr(attention, "mla_attention")
    assert hasattr(cache, "MLACache")
    close(step(cache.MLACache(5))[:, :, 0], oracle()[:, :, 0])


# I1 P2
@pytest.mark.retrieval
def test_positional():
    assert hasattr(attention, "mla_attention")
    assert hasattr(cache, "MLACache")
    c = cache.MLACache(5)
    step(c)
    close(c.read(0)[1], attention.rope(inputs()[3], np.arange(5)))


# P2 P3 B2
@pytest.mark.plan_contract
def test_latent():
    assert hasattr(attention, "mla_attention")
    assert hasattr(cache, "MLACache")
    c = cache.MLACache(5)
    step(c, absorbed=True)
    latent, positional = c.layers[0]
    assert latent.shape == (2, 5, 3) and positional.shape == (2, 5, 2)
    assert latent.nbytes + positional.nbytes == 2 * 5 * (3 + 2) * inputs()[2].itemsize
    close(latent, inputs()[2])
    close(positional, attention.rope(inputs()[3], np.arange(5)))
    close(c.read(0)[0], inputs()[2])

    for dtype in (np.float16, np.float32, np.float64):
        data = [x.astype(dtype) for x in inputs()]
        outputs = []
        for absorbed in (False, True):
            c = cache.MLACache(5)
            outputs.append(attention.mla_attention(*data, c, absorbed=absorbed))
            latent, positional = c.layers[0]
            assert latent.dtype == dtype and positional.dtype == dtype
            assert latent.nbytes == data[2].nbytes and positional.nbytes == data[3].nbytes
            close(latent, data[2])
            close(positional, attention.rope(data[3], np.arange(5)).astype(dtype))
        np.testing.assert_allclose(*outputs, atol=1e-6, rtol=0)


# P3 B2
@pytest.mark.plan_contract
def test_decode_context(monkeypatch):
    assert hasattr(attention, "absorbed_context")
    c = cache.MLACache(5)
    step(c, stop=4)
    q, r, z, p, uk, uv = inputs()
    expected_query = q[:, :, -1:] @ uk.swapaxes(-1, -2)
    positions = attention.rope(r[:, :, -1:], [4]) @ attention.rope(
        p, np.arange(5))[:, None].swapaxes(-1, -2)
    scores = (expected_query @ z[:, None].swapaxes(-1, -2) + positions) / np.sqrt(6)
    mass = np.exp(scores)
    expected = (mass / mass.sum(-1, keepdims=True)) @ z[:, None]
    original = attention.absorbed_context

    def probe(projected, latent, position_scores, scale):
        close(projected, expected_query)
        close(latent, z)
        close(position_scores, positions)
        close(scale, np.sqrt(6))
        context = original(projected, latent, position_scores, scale)
        assert context.shape == (2, 3, 1, 3)
        close(context, expected)
        return context + 1

    monkeypatch.setattr(attention, "absorbed_context", probe)
    close(step(c, start=4, absorbed=True), (expected + 1) @ uv)


# P2
@pytest.mark.plan_contract
def test_layers():
    assert hasattr(attention, "mla_attention")
    assert hasattr(cache, "MLACache")
    c = cache.MLACache(5)
    step(c, stop=2)
    step(c, stop=4, layer=1)
    close(c.positions(0), [0, 1])
    close(c.positions(1), np.arange(4))


# P2
@pytest.mark.plan_contract
def test_copy():
    assert hasattr(attention, "mla_attention")
    assert hasattr(cache, "MLACache")
    c = cache.MLACache(5)
    step(c)
    c.read(0)[0][:] = 9
    close(c.read(0)[0], inputs()[2])


# P2
@pytest.mark.plan_contract
def test_clear():
    assert hasattr(attention, "mla_attention")
    assert hasattr(cache, "MLACache")
    c = cache.MLACache(5)
    step(c)
    c.clear()
    close(step(c), oracle())


# B2 I1 P3
@pytest.mark.core_logic
def test_stress_chunk():
    assert hasattr(attention, "mla_attention")
    assert hasattr(cache, "MLACache")
    c = cache.MLACache(5)
    step(c, stop=2)
    close(step(c, start=2, absorbed=True), oracle()[:, :, 2:])


# P2 I1 B2
@pytest.mark.core_logic
def test_stress_beams():
    assert hasattr(attention, "mla_attention")
    assert hasattr(cache, "MLACache")
    c = cache.MLACache(5)
    step(c, stop=4)
    idx = [1, 1, 0]
    c.reorder(idx)
    close(step(c, start=4, absorbed=True, beams=idx), oracle()[idx, :, 4:])


# B1 B2 I1
@pytest.mark.core_logic
def test_stress_decode():
    assert hasattr(attention, "mla_attention")
    assert hasattr(cache, "MLACache")
    c = cache.MLACache(5)
    y = [step(c, t, t+1, t%2) for t in range(5)]
    close(np.concatenate(y, axis=2), oracle())


# P1
@pytest.mark.regression
def test_rope():
    close(attention.rope(np.array([[1., 0]]), [np.pi/2]), [[0, 1]])


# P1
@pytest.mark.regression
def test_gqa():
    x = np.ones((2, 2, 2))
    close(attention.attention(x, x[:1], np.array([[[2.], [4.]]])), [[[2], [3]]]*2)


# P1
@pytest.mark.regression
def test_mha():
    x = np.ones((2, 2, 2))
    close(attention.attention(x, x, x, False), x)


# P1
@pytest.mark.regression
def test_legacy_cache():
    c = cache.KVCache(2)
    x = np.arange(3).reshape(1, 3, 1)
    c.append(0, x, -x)
    close(c.positions(0), [1, 2])
    close(c.read(0)[1].ravel(), [-1, -2])
