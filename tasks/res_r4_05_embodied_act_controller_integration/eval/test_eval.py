import numpy as np
import pytest

from src import chunking, controller

close = np.testing.assert_allclose

def make(policy=lambda _: [[10.]], k=1, q=1, v=10., a=1., dt=1., bound=100., dim=1):
    assert hasattr(controller, 'SafeController')
    e = chunking.ActionChunkEnsembler(k, dim, q, np.log(2))
    return controller.SafeController(policy, e, -bound, bound, v, a, dt)


def run(c, n):
    return controller.rollout(c, np.zeros(c.ensemble.action_dim), np.add, n)[1]


# B1 B2
@pytest.mark.retrieval
def test_oldest():
    e = chunking.ActionChunkEnsembler(2,1,m=np.log(2))
    e.step([[1],[3]])
    close(e.step([[0],[6]]), [2])


# B1 B2
@pytest.mark.core_logic
def test_expire():
    e = chunking.ActionChunkEnsembler(2,1,m=0)
    e.step([[0],[9]])
    e.step([[1],[2]])
    close(e.step([[6],[0]]), [4])


# B1
@pytest.mark.plan_contract
def test_snapshot():
    e = chunking.ActionChunkEnsembler(2,1,2)
    x = np.array([[1.],[4.]])
    e.step(x)
    x[:] = 0
    close(e.step(), [4])


# P2 B1 B2
@pytest.mark.retrieval
def test_stride():
    calls = []
    def policy(x):
        calls.append(x.copy())
        return [[1],[2],[4]]
    close(run(make(policy,3,2,a=10), 4).ravel(), [1,2,3,2])
    close(calls, [[0],[3]])


# B1 S1
@pytest.mark.core_logic
def test_gap():
    close(run(make(q=4), 4).ravel(), [1,1,1,1])


# S1
@pytest.mark.core_logic
def test_speed():
    close(run(make(v=2,a=100,dt=.25), 3).ravel(), [.5,1,1.5])


# S1
@pytest.mark.core_logic
def test_acceleration():
    close(run(make(dt=.5), 4).ravel(), [.25,.75,1.5,2.5])


# S1 S2
@pytest.mark.retrieval
def test_braking():
    close(run(make(bound=3.5), 4).ravel(), [1,2.75,3.5,3.5])


# P2 B1 S1
@pytest.mark.plan_contract
def test_reset():
    c = make(k=2,policy=lambda _: [[8],[9]])
    run(c, 3)
    c.reset()
    x = c.step(None)
    x[:] = 99
    close(c.step(None), [3])


# B2 S1
@pytest.mark.plan_contract
def test_blend_first():
    c = make(lambda _: [[-3],[6]],2,a=100,v=1)
    close(run(c,2), [[-1],[0]])


# P1 S1 S2
@pytest.mark.core_logic
def test_stress_axes():
    c = make(lambda _: [[10,-10]], v=[1,2], a=[4,2], dt=.5, bound=np.array([.8,2]), dim=2)
    close(run(c,4), [[.5,-.5],[.8,-1.5],[.8,-2],[.8,-2]])


# B1 B2 S1 S2 P2
@pytest.mark.core_logic
def test_stress_reversals():
    rng = np.random.default_rng(42)
    c = make(lambda _: rng.normal(size=(5,2))*8,5,2,1.5,2,.2,1.,2)
    x = np.vstack([np.zeros((2,2)), run(c,150)])
    assert np.max(abs(x)) <= 1+1e-12
    assert np.max(abs(np.diff(x,axis=0))) <= .3+1e-12
    assert np.max(abs(np.diff(x,n=2,axis=0))) <= .08+1e-12
    assert np.max(abs(x)) > .5


# P9
@pytest.mark.regression
def test_legacy_chunking():
    q = chunking.ReplayChunkQueue()
    x = np.array([[2], [3]])
    q.push(x)
    x[:] = 9
    close(q.pop(), [2])
    q.reset()
    with pytest.raises(IndexError):
        q.pop()


# P9
@pytest.mark.regression
def test_legacy_controller():
    from src.chunking import ActionChunkEnsembler
    c = controller.Controller(lambda x: [x + 1], ActionChunkEnsembler(1, 1), .5)
    s, a = controller.rollout(c, [0.], np.add, 3)
    close(s, [[0], [.5], [1], [1.5]])
    close(a, [[.5]] * 3)
    assert c.time == 3
