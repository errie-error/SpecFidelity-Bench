import numpy as np
import pytest

from src import attention


def close(actual, expected):
    np.testing.assert_allclose(actual, expected, atol=1e-8, rtol=1e-6)


def phases(**kwargs):
    x = np.tile([1., 0], (1, 8))
    y = attention.yarn_rope(x, [1], 4, mscale=1, **kwargs)
    return np.arctan2(y[0, 1::2], y[0, ::2])


def expected(low, high):
    return np.array([10**(-i/2) * (1 - .75 * min(1, max(0, (i-low)/(high-low))))
                     for i in range(8)])


# A1 B1
@pytest.mark.retrieval
def test_bounds():
    assert hasattr(attention, "yarn_rope")
    close(phases(), expected(2, 6))


# A1 B1
@pytest.mark.retrieval
def test_clamp():
    assert hasattr(attention, "yarn_rope")
    close(phases(original_max_position=64), expected(0, 3))


# B1 A1
@pytest.mark.core_logic
def test_blend():
    assert hasattr(attention, "yarn_rope")
    close(phases(beta_fast=100, beta_slow=10), expected(1, 4))


# T1
@pytest.mark.retrieval
def test_gain():
    assert hasattr(attention, "yarn_mscale")
    close(attention.yarn_mscale(4, .3), 1 + .3*np.log(4))
    assert attention.yarn_mscale(.5) == 1


# T1 B1
@pytest.mark.core_logic
def test_temperature():
    assert hasattr(attention, "yarn_rope")
    close(attention.yarn_rope(np.ones((1, 4)), [0], 3), np.ones((1, 4))*(1+.1*np.log(3)))


# P2 T1
@pytest.mark.plan_contract
def test_override():
    assert hasattr(attention, "yarn_rope")
    close(attention.yarn_rope(np.ones((1, 4)), [0], 3, mscale=0), np.zeros((1, 4)))


# P2 B1
@pytest.mark.plan_contract
def test_readonly():
    assert hasattr(attention, "yarn_rope")
    x = np.arange(24.).reshape(2, 3, 4)
    x.flags.writeable = False
    close(attention.yarn_rope(x, [0, 2, 4], 1), attention.rope(x, [0, 2, 4]))


# P2
@pytest.mark.plan_contract
def test_odd():
    assert hasattr(attention, "yarn_rope")
    with pytest.raises(ValueError):
        attention.yarn_rope(np.ones((1, 3)), [0], 2)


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
