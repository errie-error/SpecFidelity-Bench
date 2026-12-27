import numpy as np
import pytest

from src import advantages as a, buffers as b, losses as l, trainer as t, world_model as w
from src.envs import Grid

close = np.testing.assert_allclose


support = np.arange(-2., 3.)


def encode(z):
    assert hasattr(w, "twohot_encode")
    return w.twohot_encode(w.symexp(np.asarray(z)), support)


# B1
@pytest.mark.retrieval
def test_interpolation():
    close(encode(-.75), [0, .75, .25, 0, 0])


# B1
@pytest.mark.core_logic
def test_hits():
    close(encode(support), np.eye(5))


# B1 B2
@pytest.mark.core_logic
def test_support_hits():
    support = w.bins()
    np.testing.assert_array_equal(w.twohot_encode(w.symexp(support)), np.eye(255))


# B1
@pytest.mark.core_logic
def test_tails():
    close(encode([-4, 5]), np.eye(5)[[0, 4]])


# B2
@pytest.mark.retrieval
def test_defaults():
    assert hasattr(w, "twohot_decode")
    y = w.twohot_encode(np.zeros((2, 3)))
    assert y.shape == (2, 3, 255)
    close(y[..., 127], 1)
    close(w.twohot_decode(np.eye(255)[-1] * 1000), np.expm1(20))


# B2 P1
@pytest.mark.plan_contract
def test_decode():
    assert hasattr(w, "twohot_decode")
    close(w.twohot_decode(np.log([1, 3]) + 1000, np.array([-2, 2])), np.expm1(1))


# A1
@pytest.mark.retrieval
def test_mix():
    assert hasattr(w, "unimix_probs")
    close(w.unimix_probs(np.array([[900, -900], [2, 2]])), [[.995, .005], [.5, .5]])


# A1
@pytest.mark.core_logic
def test_uniform():
    assert hasattr(w, "unimix_probs")
    close(w.unimix_probs(np.arange(3), 1), np.ones(3)/3)


# A2
@pytest.mark.retrieval
def test_floor():
    assert hasattr(w, "kl_balanced_loss")
    x = np.array([[0, 0], [1000, 0]])
    close(w.kl_balanced_loss(x, x[:, ::-1]), .3 * (1 + .99*np.log(199)))


# P1 A2
@pytest.mark.plan_contract
def test_weights():
    assert hasattr(w, "kl_balanced_loss")
    close(w.kl_balanced_loss(np.array([0, 0]), np.array([0, 0]), 2, .2, .7), 1.8)


# P1 A2
@pytest.mark.plan_contract
def test_extreme():
    assert hasattr(w, "kl_balanced_loss")
    close(w.kl_balanced_loss(np.array([900, 0]), np.array([0, 900]), unimix=0), 540)


# B1 P9
@pytest.mark.regression
def test_inverse():
    x = np.array([-1e5, -1e-12, 0, 1e-12, 5])
    close(w.symexp(w.symlog(x)), x)


# P9
@pytest.mark.regression
def test_legacy():
    close(w.decode(w.two_hot(np.array([1.]), support), support), [1])
