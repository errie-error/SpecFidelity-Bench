import numpy as np
import pytest

from src import advantages as a, buffers as b, losses as l, trainer as t, world_model as w
from src.envs import Grid

close = np.testing.assert_allclose


def grad(r=1., adv=1., limit=10.):
    assert hasattr(l, "ppo_gradients")
    return l.ppo_gradients(np.zeros((1, 2)), np.array([0]), np.log([.5/r]),
                           np.array([adv]), np.array([2.]), np.array([1.]), max_norm=limit)


def gae(end, cut, valid):
    return a.compute_gae(np.array([1., 2.]), np.array([2., 8., 3.]),
                         np.array(end, bool), np.array(cut, bool), np.array([6., 0.]),
                         np.array(valid, bool), .5, .5)


# B1
@pytest.mark.retrieval
def test_timeout():
    close(gae([0, 0], [1, 0], [1, 1]), [2, -4.5])


# B1
@pytest.mark.core_logic
def test_terminal():
    close(gae([1, 0], [1, 0], [1, 1]), [-1, -4.5])


# B1
@pytest.mark.core_logic
def test_padding():
    close(gae([0, 0], [0, 0], [1, 0]), [3, 0])


# B1
@pytest.mark.core_logic
def test_tail():
    close(gae([0, 0], [0, 0], [1, 1]), [1.875, -4.5])


# B1
@pytest.mark.core_logic
def test_columns():
    flags = np.eye(2, dtype=bool)
    out = a.compute_gae(np.ones((2, 2)), np.zeros((3, 2)), flags,
        np.zeros_like(flags), np.zeros((2, 2)), np.ones_like(flags), .5, 1.)
    close(out, [[1, 1.5], [1, 1]])


# B2
@pytest.mark.core_logic
def test_surrogate():
    close(grad(2)[0], [[0, 0]])
    close(grad(.5, -1)[0], [[0, 0]])
    close(grad(2, -1)[0], [[1, -1]])


# B2
@pytest.mark.retrieval
def test_kl():
    close(grad(2)[2], 1-np.log(2))


# B2 B3
@pytest.mark.plan_contract
def test_joint():
    p, v, _ = grad(limit=.2)
    close(np.r_[p[0], v], np.array([-.5, .5, 1])*.2/np.sqrt(1.5))


# C1
@pytest.mark.retrieval
def test_baseline():
    assert hasattr(t, "grid_return")
    close(t.grid_return(np.zeros((4, 4))), .25)


# C1 C2 P1
@pytest.mark.core_logic
def test_improvement():
    assert hasattr(t, "train_grid")
    h = t.train_grid()[2]
    assert len(h) == 6 and np.all(np.diff(h) > 0) and h[-1] > .4


# P1 P2 B2
@pytest.mark.plan_contract
def test_stop():
    assert hasattr(t, "train_grid")
    _, _, _, n, logs = t.train_grid(rounds=1, rate=0., target_kl=0.)
    close(n, [24])
    close(logs[0], np.zeros(24))


# C2 P1 P2
@pytest.mark.plan_contract
def test_stress_tail_batch():
    assert hasattr(t, "train_grid")
    out = t.train_grid(rounds=2, steps=33, epochs=3, target_kl=10)
    close(out[3], [9, 9])
    assert all(len(x)==9 for x in out[4])


# P1 C2
@pytest.mark.core_logic
def test_stress_replay():
    assert hasattr(t, "train_grid")
    x, y = t.train_grid(), t.train_grid()
    for left, right in zip(x[:4]+tuple(x[4]), y[:4]+tuple(y[4])):
        np.testing.assert_array_equal(left, right)
    assert not np.array_equal(x[0], t.train_grid(seed=7)[0])


# P1 C2 B1 B2 B3 P2
@pytest.mark.core_logic
def test_stress_snapshot():
    assert hasattr(t, "train_grid")
    p, v, h, n, k = t.train_grid(rounds=2, steps=41, epochs=3, batch_size=12, target_kl=.001)
    close(n, [9, 10])
    close(h, [.25, .27868016343, .30987509841])
    close(v, [.3163249452, .2351674104, .2810612203, 0])
    close(p[0], [.101552035, .040335606, -.096563664, -.045323977])
    close([x[-1] for x in k], [.001753979198, .001384681371])


# P9
@pytest.mark.regression
def test_returns():
    close(a.discounted_returns([1, 2], .5, 4), [3, 4])


# P9
@pytest.mark.regression
def test_rollout():
    assert [x.truncated for x in t.rollout(Grid(2, 2), lambda s: 0, 4)] == [False, True]*2


# P9
@pytest.mark.regression
def test_legacy_loss():
    close(l.ppo_loss(np.log([2.]), np.zeros(1), np.ones(1)), -1.2)
