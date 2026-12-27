import numpy as np
import pytest

from src import diffusion

close = np.testing.assert_allclose

def model(n=10, steps=4):
    assert hasattr(diffusion, 'ActionDDIM')
    return diffusion.ActionDDIM(np.full(n,.1), steps, [-1,-2], [.5,3])


# E1 B1 P1
@pytest.mark.retrieval
def test_rescale():
    assert hasattr(diffusion, 'enforce_zero_terminal_snr')
    x = np.array([.19, 1-4/9, .75])
    close(diffusion.enforce_zero_terminal_snr(x), [.19,.75,1])
    close(x, [.19,1-4/9,.75])


# E1 P2
@pytest.mark.plan_contract
def test_zero():
    d = model()
    assert d.alpha_bar[-1] == 0
    close(d.alpha_bar[0], .9)


# E2 P2
@pytest.mark.plan_contract
def test_trailing():
    close(model().timesteps, [9,7,4,1])


# E2
@pytest.mark.core_logic
def test_single():
    close(model(13,1).timesteps, [12])


# E2
@pytest.mark.core_logic
def test_invalid():
    with pytest.raises(ValueError):
        model(3,4)


# E3 E1 P2
@pytest.mark.plan_contract
def test_endpoint():
    close(model().predict(2., 5., 9), [-5,2])


# E3
@pytest.mark.core_logic
def test_velocity():
    close(model().predict(2., 3., 0), np.array([3,11])/np.sqrt(10))


# E4 B2 P2
@pytest.mark.plan_contract
def test_limits():
    close(model().step(np.zeros((2,2)), np.array([[5,-7],[-3,8]]), 9, -1), [[-1,3],[.5,-2]])


# B2 E3 E4
@pytest.mark.retrieval
def test_direction():
    close(model().step(np.array([2.,1.]), np.array([-4.,5.]), 9, 0), np.array([3.5,-5])/np.sqrt(10))


# P9
@pytest.mark.regression
def test_legacy_diffusion():
    d = diffusion.Diffusion(diffusion.linear_schedule(4))
    x = np.array([1., -2.])
    eps = np.array([.2, .3])
    close(d.recover(d.add_noise(x, eps, 3), eps, 3), x)
    close(diffusion.cosine_schedule(2), [.50615640956, .999])
