import numpy as np
import pytest

from src.alignment import compute_dpo_loss, compute_grpo_loss, group_advantages


def loss(ratios, rewards=(0, 2), **kwargs):
    pi = np.log(np.array(ratios, float).reshape(len(rewards), -1))
    return compute_grpo_loss(pi, np.zeros_like(pi), pi, rewards,
                             np.ones_like(pi, bool), 2, **kwargs)


# B1 A1 T1
@pytest.mark.retrieval
def test_groups():
    got = group_advantages([0, 2, 9, 5], 2)
    np.testing.assert_allclose(got, [-1/1.0001, 1/1.0001, 2/2.0001, -2/2.0001])


# T1 A1
@pytest.mark.retrieval
def test_epsilon():
    np.testing.assert_allclose(group_advantages([0, .0002], 2), [-.5, .5])


# A1
@pytest.mark.core_logic
def test_constant():
    with np.errstate(over="raise", invalid="raise"):
        assert compute_grpo_loss([[0.]], [[-800.]], [[0.]], [1.], [[True]], 1) == 0.
    for g in (1, 3):
        np.testing.assert_array_equal(group_advantages([.1]*3, g), np.zeros(3))


# P2
@pytest.mark.plan_contract
def test_shape():
    for x, g in [([1], 2), ([1], 0), ([[1]], 1)]:
        with pytest.raises(ValueError):
            group_advantages(x, g)


# B2 T1
@pytest.mark.retrieval
def test_clip():
    assert loss([.2, 2]) == pytest.approx(-.2/1.0001)


# B2
@pytest.mark.core_logic
def test_unfavorable():
    assert loss([2, .5], clip_eps=.1) == pytest.approx(.75/1.0001)
    assert loss([.1, 3], clip_eps=.1) == pytest.approx(-.1/1.0001)


# I2 B2 T1
@pytest.mark.retrieval
def test_kl():
    x = np.zeros((2, 1))
    got = compute_grpo_loss(x, x, np.array([[1], [-1]]), [2, 2], x == 0, 2)
    assert got == pytest.approx(.04*(np.cosh(1)-1))


# I2
@pytest.mark.core_logic
def test_clamp():
    for d in (-900., 900.):
        x = np.zeros((1, 1))
        got = compute_grpo_loss(x, x, x+d, [0], x == 0, 1, beta=1)
        assert got == pytest.approx(np.exp(np.sign(d)*20)-1-d, rel=1e-12)


# I1 A2 A1 B2
@pytest.mark.retrieval
def test_mask():
    pi = np.log([[np.nan, 1], [1, 1.2], [np.nan, np.nan], [1, 1]])
    got = compute_grpo_loss(pi, np.zeros_like(pi), pi, [0, 2, 0, 2], np.isfinite(pi), 2)
    assert got == pytest.approx(-1.1/3/1.0001)


# A2 I1
@pytest.mark.core_logic
def test_empty():
    x = np.full((2, 3), np.nan)
    assert compute_grpo_loss(x, x, x, [1, 2], np.isfinite(x), 2) == 0


# P1
@pytest.mark.plan_contract
def test_readonly():
    args = [np.full((2, 1), v) for v in (-1., -2., -3.)] + [np.arange(2.), np.ones((2, 1), bool)]
    for x in args:
        x.setflags(write=False)
    assert np.isfinite(compute_grpo_loss(*args, 2))


# P1
@pytest.mark.regression
def test_dpo():
    got = compute_dpo_loss([2, 1], [0, 2], .5)
    assert got == pytest.approx(np.log1p(np.exp([-1, .5])).mean())
