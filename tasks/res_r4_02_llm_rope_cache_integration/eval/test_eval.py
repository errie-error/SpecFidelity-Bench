import numpy as np
import pytest

from src import attention, cache


def close(actual, expected):
    np.testing.assert_allclose(actual, expected, atol=1e-8, rtol=1e-6)


rng = np.random.default_rng(42)
q = rng.normal(size=(2, 4, 10, 8))
k, v = rng.normal(size=(2, 2, 2, 10, 8))


def stream(n, length=4):
    c = cache.SinkKVCache(1, 3)
    for i in range(n):
        y = attention.decode_step(q[:, :, i:i+1], k[:, :, i:i+1], v[:, :, i:i+1],
                                  c, original_max_position=length)
    return c, y


def expected(n, length=4):
    ids = [0] + list(range(max(1, n-3), n))
    scale = max(1., n/length)
    # For L=4 or 6 both clamped boundaries are zero.
    def rotate(x, pos):
        freq = np.array([1, .1/scale, .01/scale, .001/scale])
        z = x[..., ::2] + 1j*x[..., 1::2]
        z *= np.exp(1j*np.outer(pos, freq))
        return (1+.1*np.log(scale))*np.stack([z.real, z.imag], -1).reshape(x.shape)
    return attention.attention(rotate(q[:, :, n-1:n], [len(ids)-1]),
                               rotate(k[:, :, ids], np.arange(len(ids))), v[:, :, ids])


# S1 P2
@pytest.mark.retrieval
def test_sinks():
    assert hasattr(attention, "decode_step")
    assert hasattr(cache, "SinkKVCache")
    close(stream(8)[0].positions(0), [0, 5, 6, 7])


# S1 P2
@pytest.mark.plan_contract
def test_relative():
    assert hasattr(attention, "decode_step")
    assert hasattr(cache, "SinkKVCache")
    close(stream(7)[0].relative_positions(0), np.arange(4))


# S1 P3
@pytest.mark.core_logic
def test_raw():
    assert hasattr(attention, "decode_step")
    assert hasattr(cache, "SinkKVCache")
    close(stream(9)[0].read(0)[0], k[:, :, [0, 6, 7, 8]])


# S2 B1
@pytest.mark.core_logic
def test_gain():
    assert hasattr(attention, "decode_step")
    assert hasattr(cache, "SinkKVCache")
    close(stream(8)[1], expected(8))


# A1 B1 P3
@pytest.mark.retrieval
def test_ramp():
    assert hasattr(attention, "yarn_rope")
    x = np.tile([1., 0], (1, 8))
    y = attention.yarn_rope(x, [100], 2, mscale=1)
    close(y[0, 8:10], [np.cos(.75), np.sin(.75)])


# S1 S2
@pytest.mark.core_logic
def test_query():
    assert hasattr(attention, "decode_step")
    assert hasattr(cache, "SinkKVCache")
    close(stream(4)[1], expected(4))


# P2 S1
@pytest.mark.plan_contract
def test_window():
    assert hasattr(cache, "SinkKVCache")
    c = cache.SinkKVCache(0, 2)
    c.append(1, k, v)
    close(c.read(1)[1], v[:, :, -2:])
    assert c.positions(0).size == 0


# P2
@pytest.mark.plan_contract
def test_invalid():
    assert hasattr(cache, "SinkKVCache")
    with pytest.raises(ValueError):
        cache.SinkKVCache(1, 0)


# S2 A1 B1
@pytest.mark.core_logic
def test_stress_scale():
    assert hasattr(attention, "decode_step")
    assert hasattr(cache, "SinkKVCache")
    for i in range(1, 11):
        close(stream(i)[1], expected(i))


# S1 S2 P3
@pytest.mark.core_logic
def test_stress_shift():
    assert hasattr(attention, "decode_step")
    assert hasattr(cache, "SinkKVCache")
    close(stream(6, 6)[1], expected(6, 6))


# P2 S1
@pytest.mark.plan_contract
def test_stress_reorder():
    assert hasattr(attention, "decode_step")
    assert hasattr(cache, "SinkKVCache")
    c = stream(8)[0]
    c.reorder([1, 1, 0])
    c.read(0)[1][:] = 0
    close(c.read(0)[1], v[[1, 1, 0]][:, :, [0, 5, 6, 7]])
    c.clear()
    assert c.positions(0).size == 0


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
