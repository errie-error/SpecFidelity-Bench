import numpy as np
import pytest

from src import advantages as a, buffers as b, losses as l, trainer as t, world_model as w
from src.envs import Grid

close = np.testing.assert_allclose


def terms(temp=1.):
    assert hasattr(l, "cql_terms")
    return l.cql_terms(np.array([1.]), np.zeros((1, 1)), np.zeros((1, 1)),
                       np.log([[.25]]), .5, temp)


def step(q, **kw):
    return t.cql_step(q, np.array([0]), np.array([0]), np.array([1.]),
                      np.array([[1, 1]]), np.array([[2]]), np.zeros((1, 1)), 1., **kw)


# B1
@pytest.mark.retrieval
def test_density():
    d, p = terms()
    close(d, np.log(6)-1)
    close(p, [[1/3, 2/3]])


# B1
@pytest.mark.core_logic
def test_temperature():
    close(terms(2)[0], 2*np.log(np.sqrt(2)+2)-1)


# B1
@pytest.mark.core_logic
def test_stable():
    x = np.array([[1000.], [-1000.]])
    close(l.cql_terms(x[:, 0], x, x, x*0, 1.)[0], np.log(2))


# B2
@pytest.mark.retrieval
def test_dual():
    assert hasattr(l, "cql_dual")
    close(l.cql_dual(np.log(2), 4, 1), [-6, np.log(2)+.06])


# B2
@pytest.mark.plan_contract
def test_bounds():
    assert hasattr(l, "cql_dual")
    close(l.cql_dual(0., 10, 0, 1, -2, 3)[1], 3)
    close(l.cql_dual(0., -10, 0, 1, -2, 3)[1], -2)


# P1
@pytest.mark.plan_contract
def test_disabled():
    assert step(np.zeros((1, 3)))[1:] == (0., None)


# C1 P2
@pytest.mark.core_logic
def test_duplicates():
    q = np.zeros((1, 3))
    step(q, rate=.3, min_q_weight=2)
    close(q, [[.9, -.4, -.2]])


# P2
@pytest.mark.core_logic
def test_bellman():
    q = np.array([[3., 0., 0.]])
    step(q, min_q_weight=0)
    close(q, [[2.8, 0, 0]])


# P1 P2 B1 B2
@pytest.mark.plan_contract
def test_stress_dual():
    q = np.zeros((1, 3))
    d = 2*np.log(3)
    close(step(q, temp=2, log_alpha=np.log(2), target_action_gap=1, max_log_alpha=.7), [d, -2*(d-1), .7])
    close(q, [[.3, -2/15, -1/15]])


# C1 P2 B1
@pytest.mark.core_logic
def test_stress_batch():
    assert hasattr(t, "cql_step")
    q = np.zeros((2, 2))
    i = np.zeros(2, int)
    t.cql_step(q, i, i, np.array([1., 3.]), i[:, None], i[:, None]+1, np.log([[.5], [.5]]), 1., rate=.3)
    close(q, [[.8, -.2], [0, 0]])


# P2 C1
@pytest.mark.core_logic
def test_stress_fit():
    q = np.zeros((1, 3))
    for _ in range(100):
        step(q, min_q_weight=.02)
    assert abs(q[0, 0]-1)<.021 and np.all(q[0, 1:] < -.05)


# C1 B1 P2
@pytest.mark.core_logic
def test_stress_candidates():
    assert hasattr(t, "cql_step")
    q = np.array([[1., 3., 2.]])
    i = np.array([0])
    d, _, _ = t.cql_step(q, i, i, np.array([1.]), np.array([[1]]), np.array([[2]]), np.log([[.4]]), .5, rate=.4, temp=2)
    mass = np.exp((np.array([3., 2.])-np.log([.5, .4]))/2)
    close(d, 2*np.log(mass.sum())-1)
    close(q[0, 1:], [3., 2.]-.4*mass/mass.sum())


# P9
@pytest.mark.regression
def test_legacy_update():
    q = np.array([[0., 2.]])
    x = b.Transition(np.array([0]), 0, 1, np.array([0]), False, True)
    close(t.update(q, [x], gamma=.5), [2])
    close(q, [[.2, 2]])


# P9
@pytest.mark.regression
def test_legacy_train():
    q = np.zeros((2, 2, 4))
    buf = b.ReplayBuffer(3)
    assert t.train(Grid(2), q, buf, 6, 2) is q
    assert len(buf) == 3


# P9
@pytest.mark.regression
def test_legacy_loss():
    close(l.conservative_loss(np.zeros((2, 3)), np.array([1, 2])), np.log(3))
