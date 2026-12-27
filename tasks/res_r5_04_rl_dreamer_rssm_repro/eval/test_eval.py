import numpy as np
import pytest

from src import advantages as a, buffers as b, losses as l, trainer as t, world_model as w
from src.envs import Grid

close = np.testing.assert_allclose


def returns(c, **kw):
    assert hasattr(a, "lambda_returns")
    return a.lambda_returns(np.array([1., 2.]), np.array([99., 4., 10.]), np.array(c), **kw)


def fit(**kw):
    return t.train_rssm(**kw)


# I1
@pytest.mark.retrieval
def test_lambda_mix():
    close(returns([.5, 1]), [5.32, 11])


# I1
@pytest.mark.core_logic
def test_cut():
    close(returns([1, 0], lam=1), [2.8, 2])


# I1
@pytest.mark.core_logic
def test_bootstrap():
    close(returns([1, 1], lam=0), [4.6, 11])


# I2
@pytest.mark.retrieval
def test_percentile():
    assert hasattr(a, "return_scale")
    p, s = a.return_scale(np.arange(101))
    close(p, [5, 95])
    close(s, 90)


# I2
@pytest.mark.core_logic
def test_ema():
    assert hasattr(a, "return_scale")
    p, s = a.return_scale(np.arange(101), np.array([0., 10.]))
    close(p, [.5, 18.5])
    close(s, 18)


# I2
@pytest.mark.plan_contract
def test_floor():
    assert hasattr(a, "return_scale")
    close(a.return_scale(np.zeros(5))[1], 1)


# A1
@pytest.mark.retrieval
def test_mix():
    assert hasattr(w, "unimix_probs")
    close(w.unimix_probs(np.array([[900., 0.]])), [[.995, .005]])


# A1 A2
@pytest.mark.core_logic
def test_balanced():
    assert hasattr(w, "kl_balanced_loss")
    x = np.array([[900., 0.], [0., 0.]])
    close(w.kl_balanced_loss(x, x[:, ::-1]), .3*(1+.99*np.log(199)))


# B1 B2 B3
@pytest.mark.retrieval
def test_head():
    assert hasattr(w, "twohot_loss")
    assert hasattr(w, "twohot_decode")
    z = np.array([-1., 0., 1.])
    x = np.log([[1., 2., 5.]])
    close(w.twohot_loss(x, np.array([np.expm1(.5)]), z), -.5*np.log(10/64))
    close(w.twohot_decode(x, z), np.expm1(.5))


# I1 I3 A1
@pytest.mark.core_logic
def test_stress_imagine():
    assert hasattr(t, "imagine")
    x = np.array([1., 2., 3.])
    y = t.imagine(np.zeros((3, 3)), x, x, 1, np.random.default_rng(42))
    assert y.shape == (1, 3, 128)
    close(y[0, 2], 3)
    close(y[0, 0, :4], [3.7, 2.8, 3.7, 3.7])


# P1 C1 C2
@pytest.mark.plan_contract
def test_prior():
    assert hasattr(w, "unimix_probs")
    prior = fit(rounds=1)[3]
    close(np.exp(prior), .2+.4*w.unimix_probs(12*np.eye(3)[[1, 2, 0]], 0))


# P1 C1 B3 A2
@pytest.mark.core_logic
def test_fit():
    h, r, v, _, _ = fit()
    h = np.asarray(h, dtype=float)
    assert h.shape == (41, 2) and np.all(h[-1] < h[0])
    close(h[-1, 0], .6)
    close(h[0, 1], np.log(41))
    close(r, [1, 2, -1], atol=1e-6)


# P2 I1 C2
@pytest.mark.core_logic
def test_calibration():
    close(fit()[2], [1.99, 1.1, -1], atol=.12)


# P1 P2 I3
@pytest.mark.core_logic
def test_stress_seed():
    x = fit(rounds=6)
    for first, second in zip(x, fit(rounds=6)):
        np.testing.assert_array_equal(first, second)
    assert not np.array_equal(x[2], fit(seed=7, rounds=6)[2])


# P2 C1 C2 I1 I2 I3 B2
@pytest.mark.plan_contract
def test_stress_scale():
    h, r, v, prior, stats = fit(rounds=5, horizon=3, rate=.3)
    close(h[-1], [.6, .8657490171])
    close(v, [.8302769321, .6290643949, -.4325431906])
    close(stats, [-.3696980386, 1.0599305007])


# I1 I3 A1
@pytest.mark.plan_contract
def test_stress_transition():
    assert hasattr(t, "imagine")
    x = np.array([1., 2., 3.])
    y = t.imagine(1000*np.eye(3), x, x, 10, np.random.default_rng(42))
    states = np.repeat(np.arange(3), 128)
    cdf = (.99*np.eye(3)+.01/3).cumsum(axis=1)
    for draws in np.random.default_rng(42).random((10, 384)):
        last = states
        states = np.array([np.searchsorted(cdf[s], u) for s, u in zip(last, draws)])
    close(y[-1].ravel(), x[last]+.9*(last!=2)*x[states])


# P9
@pytest.mark.regression
def test_legacy_heads():
    z = w.bins(5, 2)
    close(w.decode(w.two_hot(np.array([2.]), z), z), [2])


# P9
@pytest.mark.regression
def test_legacy_returns():
    close(a.discounted_returns([1, 2], .5, 4), [3, 4])


# P9
@pytest.mark.regression
def test_legacy_train():
    q = np.zeros((2, 2, 4))
    assert t.train(Grid(2), q, b.ReplayBuffer(2), 4) is q
