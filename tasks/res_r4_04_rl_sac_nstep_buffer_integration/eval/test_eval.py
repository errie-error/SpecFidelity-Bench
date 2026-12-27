import numpy as np
import pytest

from src import advantages as a, buffers as b, losses as l, trainer as t, world_model as w
from src.envs import Grid

close = np.testing.assert_allclose


def make(end=False, cut=True, **kw):
    assert hasattr(b, "PrioritizedNStepBuffer")
    buf = b.PrioritizedNStepBuffer(4, gamma=.5, **kw)
    for i in range(2):
        buf.append(b.Transition(np.array([i]), i, i+1., np.array([i+1]), end and i==1, cut and i==1))
    return buf


def sac(batch):
    x = np.array([1., 2.])
    return l.sac_losses(batch, x/2, x, x*0, x, x[::-1], -x, -x*2, np.log(2), -1)


# N1 P1
@pytest.mark.retrieval
def test_timeout():
    x, y = make().ordered()
    close([x.reward, x.discount, x.mask, y.discount, y.mask], [2, .25, 1, .5, 1])
    assert x.truncated and x.next_state[0] == 2


# N1
@pytest.mark.core_logic
def test_terminal():
    assert all(x.mask == 0 for x in make(True).ordered())


# N1
@pytest.mark.core_logic
def test_pending():
    buf = make(cut=False)
    assert len(buf) == 0
    buf.append(b.Transition(None, 1, 4, None, False, False))
    assert len(buf) == 1
    close(buf.items[0].reward, 3)


# P1
@pytest.mark.plan_contract
def test_clear():
    buf = make(cut=False)
    buf.clear()
    buf.append(b.Transition(None, 0, 1, None, True, False))
    assert len(buf) == 1


# P1
@pytest.mark.plan_contract
def test_invalid():
    for n in (0, -1, True, 1.5):
        with pytest.raises(ValueError):
            make(n=n)


# R1
@pytest.mark.retrieval
def test_floor():
    buf = make(eps=.2)
    buf.update_priorities([0, 1], [-4, 0])
    close(buf.priorities[:2], [4, .2])


# R2
@pytest.mark.core_logic
def test_sampling():
    buf = make(alpha=.5)
    buf.update_priorities([0, 1], [1, 9])
    _, i, weights = buf.sample(12, beta=1)
    close(i, np.random.default_rng(42).choice(2, 12, p=[.25, .75]))
    close(weights, np.where(i, 1/3, 1))


# R2 P1
@pytest.mark.plan_contract
def test_global():
    buf = make(alpha=1)
    buf.update_priorities([0, 1], [1, 4])
    close(buf.sample(1, beta=.5)[2], [.5])


# P1 N1 R1
@pytest.mark.core_logic
def test_stress_ring():
    buf = make()
    priorities = buf.priorities
    assert priorities.shape == (4,) and priorities.dtype.kind == "f"
    buf.update_priorities([0], [5])
    for i in range(3):
        buf.append(b.Transition(None, 0, 10+i, None, True, False))
    close([x.reward for x in buf.ordered()], [2, 10, 11, 12])
    close(buf.priorities, [5, 1, 5, 5])


# S1 N1
@pytest.mark.retrieval
def test_target():
    close(sac(make().ordered())[0], [2.75, 4.5])


# S1 P2
@pytest.mark.core_logic
def test_weighted():
    close(sac(make().ordered())[1], (.5*(1.75**2+2.75**2)+2.5**2+4.5**2)/2)


# S2 P2
@pytest.mark.plan_contract
def test_entropy():
    close(sac(make().ordered())[2], 4*np.log(2))


# N1 S1 P2
@pytest.mark.core_logic
def test_stress_terminal():
    batch, idx, weights = make(True).sample(2)
    close(sac(batch)[0], [2, 2])
    close(weights, [1, 1])


# P2 R1 R2 N1 S1
@pytest.mark.core_logic
def test_stress_sampled_loss():
    assert hasattr(l, "sac_losses")
    buf = make(alpha=1)
    buf.update_priorities([0, 1], [1, 3])
    batch, idx, weights = buf.sample(12, beta=1)
    x = np.ones(12)
    target, mse, _ = l.sac_losses(batch, weights, x, x, x, 2*x, -x, -x, 0., -1.)
    expected = np.where(idx, 3., 2.5)
    close(target, expected)
    close(mse, np.mean(2*np.where(idx, 1/3, 1)*(expected-1)**2))


# P9
@pytest.mark.regression
def test_legacy_buffer():
    buf = b.ReplayBuffer(2)
    for i in range(3):
        buf.append(i)
    assert buf.ordered() == [1, 2] and sorted(buf.sample(2, False)) == [1, 2]


# P9
@pytest.mark.regression
def test_legacy_loss():
    close(l.entropy(np.zeros((2, 4))), np.log(4))
