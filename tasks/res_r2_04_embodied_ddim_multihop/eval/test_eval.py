import numpy as np
import pytest

from src import diffusion

close = np.testing.assert_allclose

def model(*args):
    assert hasattr(diffusion, 'DDIMActionScheduler')
    return diffusion.DDIMActionScheduler(*args)


# I1 P1
@pytest.mark.retrieval
def test_cosine():
    d = model(8, 3)
    f = np.cos((np.arange(9)/8+.008)*np.pi/2.016)**2
    close(d.betas, np.minimum(.999, 1-f[1:]/f[:-1]))
    close(d.alpha_bar, np.cumprod(1-d.betas))


# S1 P1
@pytest.mark.retrieval
def test_stride():
    close(model(18, 5).timesteps, [12,9,6,3,0])


# S1
@pytest.mark.plan_contract
def test_invalid():
    for n in (0, 11):
        with pytest.raises(ValueError):
            model(10, n)


# I1 S1 D1 D2
@pytest.mark.retrieval
def test_terminal():
    d = model(10, 5)
    close(d.step(np.array([2.]), .1, 2, -1), [(2-.1*np.sqrt(1-d.alpha_bar[2]))/np.sqrt(d.alpha_bar[2])])


# D1 D2 P2
@pytest.mark.core_logic
def test_jump():
    d = model(12, 4)
    a, b = d.alpha_bar[[9, 3]]
    x = np.array([.4, -.3])
    close(d.step(np.sqrt(a)*x+.2*np.sqrt(1-a), .2, 9, 3), np.sqrt(b)*x+.2*np.sqrt(1-b))


# D1 D2 P2
@pytest.mark.core_logic
def test_variance():
    d = model(16, 4)
    a, b = d.alpha_bar[[12, 8]]
    s = .7*np.sqrt((1-b)*(b-a)/((1-a)*b))
    z = np.array([1., -1.])
    close(d.step(np.sqrt(1-a)*z, z, 12, 8, .7, z), (np.sqrt(1-b-s*s)+s)*z)


# D1 S2 D2
@pytest.mark.retrieval
def test_clip():
    d = model(10, 5, True)
    a, b = d.alpha_bar[[8, 4]]
    x = np.array([2., -2.])
    close(d.step(x, x*0, 8, 4), np.sign(x)*np.sqrt(b)+(x-np.sqrt(a)*np.sign(x))*np.sqrt((1-b)/(1-a)))
    close(x, [2,-2])


# A1 P2
@pytest.mark.plan_contract
def test_window():
    x = np.arange(24).reshape(2,6,2)
    y = model(8, 2).execute(x, 3, 3)
    close(y, x[:,2:5])
    assert not np.shares_memory(x, y)


# A1
@pytest.mark.core_logic
def test_bounds():
    for o, a in [(0,1),(2,0),(3,3)]:
        with pytest.raises(ValueError):
            model(4, 1).execute(np.zeros((4,2)), o, a)


# P9
@pytest.mark.regression
def test_legacy_diffusion():
    d = diffusion.Diffusion(diffusion.linear_schedule(4))
    x = np.array([1., -2.])
    eps = np.array([.2, .3])
    close(d.recover(d.add_noise(x, eps, 3), eps, 3), x)
    close(diffusion.cosine_schedule(2), [.50615640956, .999])
