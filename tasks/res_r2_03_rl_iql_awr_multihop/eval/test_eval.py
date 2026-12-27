import numpy as np
import pytest

from src import advantages as a, buffers as b, losses as l, trainer as t, world_model as w
from src.envs import Grid

close = np.testing.assert_allclose


x = np.array([2., -1.])
z = np.zeros(2)


def step(**kw):
    assert hasattr(l, "iql_step_losses")
    return l.iql_step_losses(x, z, -x, x, x, np.array([False, True]), -np.ones(2), **kw)


# P3 I1 A1
@pytest.mark.retrieval
def test_sign():
    close(l.expectile_loss(diff=x), 1.55)


# I1
@pytest.mark.core_logic
def test_symmetric():
    close(l.expectile_loss(x, .5), 1.25)


# A1 W1 C1
@pytest.mark.retrieval
def test_temperature():
    assert hasattr(l, "awr_actor_weights")
    close(l.awr_actor_weights(x, x/2), [np.exp(3), np.exp(-1.5)])


# C1
@pytest.mark.plan_contract
def test_overflow():
    assert hasattr(l, "awr_actor_weights")
    with np.errstate(over="raise"):
        close(l.awr_actor_weights(1000*x, z, max_weight=7), [7, 0])


# P1 I1 A1
@pytest.mark.retrieval
def test_snapshot():
    close(step(rate=1, tau=.9)[0], 1.85)


# I2 P1
@pytest.mark.core_logic
def test_bellman():
    close(step(gamma=.5)[1], 14.5)


# W1 A1 C1 P1
@pytest.mark.retrieval
def test_actor():
    close(step(beta=1, max_weight=4)[2], (4+np.exp(-1))/2)


# P2 P1
@pytest.mark.plan_contract
def test_polyak():
    assert hasattr(l, "polyak_update")
    close(step(rate=.25)[3], x/2)
    close(l.polyak_update(x, z), .995*x)


# P1 C1 I2
@pytest.mark.core_logic
def test_defaults():
    close(step()[1:3], [(5.98**2+4)/2, (100+np.exp(-3))/2])


# P1 W1
@pytest.mark.plan_contract
def test_log_density():
    close(l.iql_step_losses(x, x, z, z, z, z, x)[2], -.5)


# P9
@pytest.mark.regression
def test_keyword():
    close(l.expectile_loss(residual=x), 1.55)


# P1 A1 C1 W1
@pytest.mark.core_logic
def test_heterogeneous():
    loss = l.iql_step_losses(x, z, -x, z, z, z, np.array([-2., -.5]), beta=1)
    close(loss[2], np.exp(2)+.25*np.exp(-1))


# P9
@pytest.mark.regression
def test_old_value():
    close(l.value_loss(x, z), 1.25)
