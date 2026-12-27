import numpy as np
import pytest

from src import advantages as a, buffers as b, losses as l, trainer as t, world_model as w
from src.envs import Grid

close = np.testing.assert_allclose


def run(r=(5., 2.), adv=(-2., 1.), mask=(True, True), **kw):
    assert hasattr(l, "dual_clip_loss")
    z = np.zeros(2)
    return l.dual_clip_loss(np.log(r), z, np.array(adv), np.array([4., .5]),
                            z + 50, z, np.array([2., 4.]), np.array(mask), **kw)


# P1 B1 E1
@pytest.mark.plan_contract
def test_negative():
    close(run()[1], 2.4)


# B1 E1
@pytest.mark.plan_contract
def test_positive():
    close(run(adv=(2., 1.))[1], -1.8)


# B1 E1
@pytest.mark.retrieval
def test_lower():
    close(run((.1, .3))[1], .65)


# P2 E1
@pytest.mark.plan_contract
def test_custom():
    close(run(c=2, eps=.5)[1], 1.25)


# E1
@pytest.mark.plan_contract
def test_invalid():
    with pytest.raises(ValueError):
        run(c=1)


# P1 B2 E2
@pytest.mark.plan_contract
def test_huber():
    close(run()[2], 1.8125)


# E2
@pytest.mark.core_logic
def test_delta():
    close(run(delta=2)[2], 3.0625)


# B3
@pytest.mark.retrieval
def test_diagnostics():
    close(run((1., 2.))[4:], [(1-np.log(2))/2, .5])


# E3 B3 P2
@pytest.mark.plan_contract
def test_padding():
    close(run((1., np.nan), (-2., np.nan), (True, False)), [3.73, 2, 3.5, 2, 0, 0])


# P1 E3 P2
@pytest.mark.plan_contract
def test_nan_slots():
    x = np.array([[0., np.nan], [np.nan, 0.]])
    with np.errstate(invalid="raise"):
        result = l.dual_clip_loss(x, x, x+1, x+2, x, x, x+3, np.isfinite(x))
    close(result, [-.28, -1, 1.5, 3, 0, 0])


# E3
@pytest.mark.plan_contract
def test_empty():
    close(run(mask=(False, False)), np.zeros(6))


# P2
@pytest.mark.core_logic
def test_total():
    close(run(vf_coef=2, ent_coef=.2)[0], 2.4 + 3.625 - .6)


# P9 B1
@pytest.mark.regression
def test_legacy():
    close(l.ppo_loss(np.log([5]), np.zeros(1), np.array([-2.])), 10)
