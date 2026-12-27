import numpy as np
import pytest

from src import cache


def close(actual, expected):
    np.testing.assert_allclose(actual, expected, atol=1e-8, rtol=1e-6)


def run(n=4, **kw):
    c = cache.H2OCache(3, **kw)
    for i in range(n):
        c.append([i], [-i], np.zeros(min(i+1, 4)))
    return c


# P2 E1
@pytest.mark.plan_contract
def test_sink():
    assert hasattr(cache, "H2OCache")
    c = run(3)
    c.append([3], [-3], [0, .1, .2, .7])
    close(c.positions, [0, 2, 3])


# E1 P2
@pytest.mark.plan_contract
def test_oldest():
    assert hasattr(cache, "H2OCache")
    close(run(sink_size=0).positions, [1, 2, 3])


# B1 E1
@pytest.mark.retrieval
def test_recent():
    assert hasattr(cache, "H2OCache")
    c = run(3)
    c.append([3], [-3], [0, .6, .4, 0])
    close(c.positions, [0, 1, 3])


# E2 P2
@pytest.mark.plan_contract
def test_decay():
    assert hasattr(cache, "H2OCache")
    c = run(0, decay=.5)
    c.append([0], [0], [1])
    c.append([1], [-1], [.2, .8])
    close(c.scores, [.7, .8])


# P3 E1
@pytest.mark.core_logic
def test_order():
    assert hasattr(cache, "H2OCache")
    with pytest.raises(KeyError):
        run(0).read()
    k, v = run(9).read()
    close(k.ravel(), [0, 7, 8])
    close(v.ravel(), [0, -7, -8])


# E2 P3
@pytest.mark.core_logic
def test_aligned():
    assert hasattr(cache, "H2OCache")
    c = run(3)
    c.append([3], [-3], [.1, .2, .4, .3])
    close(c.scores, [.1, .4, .3])


# P3
@pytest.mark.plan_contract
def test_copies():
    assert hasattr(cache, "H2OCache")
    c = run()
    c.read()[0][:] = 99
    close(c.read()[0].ravel(), [0, 2, 3])


# B1 E2
@pytest.mark.core_logic
def test_no_recent():
    assert hasattr(cache, "H2OCache")
    c = run(3, recent_size=0)
    c.append([3], [-3], [0, .4, .6, 0])
    close(c.positions, [0, 1, 2])


# P2
@pytest.mark.plan_contract
def test_budget():
    assert hasattr(cache, "H2OCache")
    with pytest.raises(ValueError):
        run(sink_size=3)


# P3
@pytest.mark.plan_contract
def test_shape():
    assert hasattr(cache, "H2OCache")
    with pytest.raises(ValueError):
        run().append([4], [4], [1])


# P1
@pytest.mark.regression
def test_legacy_cache():
    c = cache.KVCache(2)
    x = np.arange(3).reshape(1, 3, 1)
    c.append(0, x, -x)
    close(c.positions(0), [1, 2])
    close(c.read(0)[1].ravel(), [-1, -2])
