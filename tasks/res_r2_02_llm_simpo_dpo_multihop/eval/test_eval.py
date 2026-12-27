import numpy as np
import pytest

from src import alignment


def close(actual, expected):
    np.testing.assert_allclose(actual, expected, atol=1e-8, rtol=1e-6)


def loss(a, b, **kw):
    x, y = np.atleast_2d(a), np.atleast_2d(b)
    return alignment.compute_simpo_loss(x, y, ~np.isnan(x), ~np.isnan(y), **kw)


nan = np.nan


# S1 M1 D1
@pytest.mark.retrieval
def test_length():
    assert hasattr(alignment, "compute_simpo_loss")
    close(loss([-2, -2], [-3]), np.logaddexp(0, -1))


# S1 D1
@pytest.mark.retrieval
def test_gap():
    assert hasattr(alignment, "compute_simpo_loss")
    close(loss([-1], [-2], beta=4, gamma_beta_ratio=.25), np.logaddexp(0, -3))


# C1 D1
@pytest.mark.core_logic
def test_flip():
    assert hasattr(alignment, "compute_simpo_loss")
    close(loss([-2], [-1], label_smoothing=.3), np.logaddexp(0, 3)-.9)


# M1 S1
@pytest.mark.retrieval
def test_padding():
    assert hasattr(alignment, "compute_simpo_loss")
    close(loss([nan, -2, nan], [-2]), np.logaddexp(0, 1))


# M1 P2
@pytest.mark.plan_contract
def test_skip():
    assert hasattr(alignment, "compute_simpo_loss")
    close(loss([[nan], [-1], [-3]], [[-1], [-2], [nan]]), np.logaddexp(0, -1))


# M1
@pytest.mark.core_logic
def test_empty():
    assert hasattr(alignment, "compute_simpo_loss")
    assert loss([nan], [-1]) == 0


# D1 C1
@pytest.mark.core_logic
def test_stable():
    assert hasattr(alignment, "compute_simpo_loss")
    close(loss([-10001], [-1], label_smoothing=.25), 20001*.75)


# D1 S1
@pytest.mark.core_logic
def test_mean():
    assert hasattr(alignment, "compute_simpo_loss")
    close(loss([[-1], [-2]], [[-2], [-1]]), np.logaddexp(0, [-1, 3]).mean())


# P2
@pytest.mark.plan_contract
def test_noise():
    assert hasattr(alignment, "compute_simpo_loss")
    with pytest.raises(ValueError):
        loss([-1], [-2], label_smoothing=-.1)


# P1
@pytest.mark.regression
def test_dpo():
    close(alignment.compute_dpo_loss([1, 0], [0, 2], 1), np.logaddexp(0, [-1, 2]).mean())
