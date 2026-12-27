import numpy as np
import pytest

from src.advantages import compute_gae, discounted_returns, normalize_advantages


def run(end=False, timeout=False, **params):
    flags = np.array([[True], [False]])
    return compute_gae(np.array([[1], [4]]), np.array([[2], [8], [3]]),
                       flags & end, flags & timeout, np.array([[6], [0]]),
                       np.ones_like(flags), **params)[:, 0]


# B1 T1
@pytest.mark.retrieval
def test_tail():
    np.testing.assert_allclose(run(), [6.92-.99*.95*1.03, -1.03])


# A1 A2
@pytest.mark.core_logic
def test_end():
    assert run(end=True)[0] == -1
    assert run(True, True)[0] == -1


# A1 B1
@pytest.mark.retrieval
def test_timeout():
    assert run(timeout=True, gamma=.5, lam=0)[0] == 2


# A2 B1
@pytest.mark.retrieval
def test_cut():
    assert run(timeout=True, gamma=.5, lam=1)[0] == 2


# C1 B1 A1 A2
@pytest.mark.core_logic
def test_columns():
    r = np.array([[1, 2], [3, 4], [5, 6]])
    v = np.zeros((4, 2))
    got = compute_gae(r, v, r == 3, r == 2, r, r > 0, gamma=1, lam=.5)
    np.testing.assert_allclose(got, [[2.5, 4], [3, 7], [5, 6]])


# C2 B1
@pytest.mark.retrieval
def test_padding():
    r = np.array([[1], [100], [3]])
    v = np.arange(4)[:, None]
    got = compute_gae(r, v, r < 0, r < 0, r, r < 10, 1, 1)
    np.testing.assert_allclose(got, [[2], [0], [4]])


# T1 C2
@pytest.mark.retrieval
def test_global():
    x = np.array([[0., 100], [2e-8, 2e-8], [0., 99]])
    np.testing.assert_allclose(normalize_advantages(x, x < 1), [[-.5, 0], [.5, .5], [-.5, 0]])


# T1
@pytest.mark.core_logic
def test_constant():
    x = np.full((3, 1), .1)
    for mask in (x > 0, x < 0):
        np.testing.assert_array_equal(normalize_advantages(x, mask), np.zeros_like(x))


# P1
@pytest.mark.plan_contract
def test_inputs():
    x = np.arange(4.).reshape(2, 2)
    v = np.ones((3, 2))
    mask = x >= 0
    for a in (x, v, mask):
        a.setflags(write=False)
    got = compute_gae(x, v, mask, mask, x, mask)
    assert not np.shares_memory(got, x)
    assert not np.shares_memory(normalize_advantages(x, mask), x)


# P1
@pytest.mark.regression
def test_bootstrap():
    np.testing.assert_allclose(discounted_returns([2, 3], .5, 4), [4.5, 5])
