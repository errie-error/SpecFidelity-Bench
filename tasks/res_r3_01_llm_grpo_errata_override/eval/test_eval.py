import numpy as np
import pytest

from src import alignment


def close(actual, expected):
    np.testing.assert_allclose(actual, expected, atol=1e-8, rtol=1e-6)


def loss(x, **kw):
    p = np.log(np.array(x, float).reshape(2, -1))
    return alignment.compute_grpo_loss(p, np.zeros_like(p), p, [0, 2], np.isfinite(p), 2, **kw)


# P2 E1 B1
@pytest.mark.plan_contract
def test_center():
    assert hasattr(alignment, "group_advantages")
    close(alignment.group_advantages([0, 6, 9, 9], 2), [-3, 3, 0, 0])


# P2 E2 B1
@pytest.mark.plan_contract
def test_higher():
    assert hasattr(alignment, "compute_grpo_loss")
    close(loss([1, 2]), -.14)


# E2 B1
@pytest.mark.retrieval
def test_lower():
    assert hasattr(alignment, "compute_grpo_loss")
    close(loss([.1, 1], eps_low=.4), -.2)


# B1 E2
@pytest.mark.core_logic
def test_unfavorable():
    assert hasattr(alignment, "compute_grpo_loss")
    close(loss([2, .5]), .75)


# P2 E2 P3
@pytest.mark.plan_contract
def test_global_mean():
    assert hasattr(alignment, "compute_grpo_loss")
    close(loss([1, np.nan, 1, 1]), -1/3)


# E1 E2
@pytest.mark.retrieval
def test_empty_row():
    assert hasattr(alignment, "compute_grpo_loss")
    close(loss([np.nan, 1]), -1)


# E3 P2
@pytest.mark.plan_contract
def test_kone():
    assert hasattr(alignment, "compute_grpo_loss")
    close(alignment.compute_grpo_loss([[0]], [[0]], [[2]], [1], [[True]], 1), -.08)


# P2
@pytest.mark.core_logic
def test_empty():
    assert hasattr(alignment, "compute_grpo_loss")
    assert loss([np.nan, np.nan]) == 0


# P3
@pytest.mark.plan_contract
def test_invalid_groups():
    assert hasattr(alignment, "group_advantages")
    for g in [0, True, 1.5, 3]:
        with pytest.raises(ValueError):
            alignment.group_advantages([1, 2], g)


# P3
@pytest.mark.plan_contract
def test_invalid_mask():
    assert hasattr(alignment, "compute_grpo_loss")
    for m in [[[1]], [True], [[True, False]]]:
        with pytest.raises(ValueError):
            alignment.compute_grpo_loss([[0]], [[0]], [[0]], [1], m, 1)


# P3
@pytest.mark.plan_contract
def test_finite():
    assert hasattr(alignment, "compute_grpo_loss")
    with np.errstate(over="raise", invalid="raise"):
        assert alignment.compute_grpo_loss([[0.]], [[-800.]], [[0.]], [1.], [[True]], 1) == 0.
        np.testing.assert_array_equal(alignment.group_advantages([0.1]*3, 3), np.zeros(3))
        assert alignment.compute_grpo_loss(
            [[0.]]*3, [[-800.]]*3, [[0.]]*3, [0.1]*3, [[True]]*3, 3
        ) == 0.
    with pytest.raises(ValueError):
        alignment.compute_grpo_loss([[np.nan]], [[0]], [[0]], [1], [[True]], 1)


# P1
@pytest.mark.regression
def test_dpo():
    close(alignment.compute_dpo_loss([1, 0], [0, 2], 1), np.logaddexp(0, [-1, 2]).mean())
