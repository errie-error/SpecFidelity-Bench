import copy

import numpy as np
import pytest

from src import diffusion

close = np.testing.assert_allclose


def model(*args, **kwargs):
    assert hasattr(diffusion, 'DDIMActionScheduler')
    return diffusion.DDIMActionScheduler(*args, **kwargs)


@pytest.mark.retrieval
@pytest.mark.cp2_fidelity
def test_cosine():
    d = model(8, 3)
    f = np.cos((np.arange(9)/8+.008)*np.pi/2.016)**2
    close(d.betas, np.minimum(.999, 1-f[1:]/f[:-1]))
    close(d.alpha_bar, np.cumprod(1-d.betas))


@pytest.mark.retrieval
@pytest.mark.cp2_fidelity
def test_stride():
    close(model(18, 5).timesteps, [12,9,6,3,0])


@pytest.mark.plan_contract
@pytest.mark.cp1_contract
def test_invalid():
    for n in (0, 11):
        with pytest.raises(ValueError):
            model(10, n)


@pytest.mark.retrieval
@pytest.mark.cp2_fidelity
def test_terminal():
    d = model(10, 5)
    close(d.step(np.array([2.]), np.array([.1]), 2, -1), [(2-.1*np.sqrt(1-d.alpha_bar[2]))/np.sqrt(d.alpha_bar[2])])


@pytest.mark.core_logic
@pytest.mark.cp2_fidelity
def test_jump():
    d = model(12, 4)
    a, b = d.alpha_bar[[9, 3]]
    x = np.array([.4, -.3])
    close(d.step(np.sqrt(a)*x+.2*np.sqrt(1-a), np.full_like(x, .2), 9, 3), np.sqrt(b)*x+.2*np.sqrt(1-b))


@pytest.mark.core_logic
@pytest.mark.cp2_fidelity
def test_variance():
    d = model(16, 4)
    a, b = d.alpha_bar[[12, 8]]
    s = .7*np.sqrt((1-b)*(b-a)/((1-a)*b))
    z = np.array([1., -1.])
    close(d.step(np.sqrt(1-a)*z, z, 12, 8, .7, z), (np.sqrt(1-b-s*s)+s)*z)


@pytest.mark.retrieval
@pytest.mark.cp2_fidelity
def test_clip():
    with np.errstate(over="raise", invalid="raise"):
        close(model(4, 2, clip_sample=True).step([1e308], [0.], 3, -1), [1.])
    d = model(10, 5, True)
    a, b = d.alpha_bar[[8, 4]]
    x = np.array([2., -2.])
    close(d.step(x, x*0, 8, 4), np.sign(x)*np.sqrt(b)+(x-np.sqrt(a)*np.sign(x))*np.sqrt((1-b)/(1-a)))
    close(x, [2,-2])


@pytest.mark.plan_contract
@pytest.mark.cp1_contract
def test_window():
    x = np.arange(24).reshape(2,6,2)
    y = model(8, 2).execute(x, 3, 3)
    close(y, x[:,2:5])
    assert not np.shares_memory(x, y)


@pytest.mark.core_logic
@pytest.mark.cp1_contract
def test_bounds():
    for o, a in [(0,1),(2,0),(3,3)]:
        with pytest.raises(ValueError):
            model(4, 1).execute(np.zeros((4,2)), o, a)


@pytest.mark.regression
@pytest.mark.cp1_contract
def test_legacy_diffusion():
    d = diffusion.Diffusion(diffusion.linear_schedule(4))
    x = np.array([1., -2.])
    eps = np.array([.2, .3])
    close(d.recover(d.add_noise(x, eps, 3), eps, 3), x)
    close(diffusion.cosine_schedule(2), [.50615640956, .999])


@pytest.mark.plan_contract
@pytest.mark.cp1_contract
def test_options():
    for flag in ("clip_sample", "dynamic_thresholding"):
        with pytest.raises(ValueError):
            model(10, 5, **{flag: "False"})
    for kwargs in (dict(thresholding_percentile=0), dict(thresholding_percentile=1.01),
                   dict(clip_range=-1), dict(clip_range=0), dict(clip_range=np.inf),
                   dict(thresholding_percentile=np.nan)):
        with pytest.raises(ValueError):
            model(8, 4, **kwargs)
    for args in [(0, 1), (3.5, 2), (3, True)]:
        with pytest.raises(ValueError):
            model(*args)
    d = model(1, 1)
    assert d.timesteps.dtype.kind in 'iu'
    assert d.betas.dtype == d.alpha_bar.dtype == np.float64
    close(d.timesteps, [0])


@pytest.mark.plan_contract
@pytest.mark.cp1_contract
def test_exact_shapes():
    d = model(8, 2)
    x = np.ones((2, 3))
    for y in (1., np.ones(3), np.ones((2, 1)), x.T):
        with pytest.raises(ValueError):
            d.step(x, y, 4, 0)
        with pytest.raises(ValueError):
            d.guided_noise(x, y)
        with pytest.raises(ValueError):
            d.step(x, x, 4, 0, .5, y)
    with pytest.raises(ValueError):
        d.step(x, x, 0, -1, 1.)


@pytest.mark.core_logic
@pytest.mark.cp3_stability
def test_transition_bounds():
    x = np.ones(3)
    for t, prev, eta in [(8, 1, 0), (-1, -1, 0), (2, -2, 0), (3, 3, 0),
                         (3, 4, 0), (3.1, 1, 0), (5, 2, -.1), (3, 0, 1.01),
                         (3, 0, np.nan)]:
        with pytest.raises(ValueError):
            model(8, 4).step(x, x, t, prev, eta, x)


@pytest.mark.retrieval
@pytest.mark.cp2_fidelity
def test_guidance():
    huge = np.array([1e308])
    with np.errstate(over="raise"):
        close(model(6, 2).guided_noise(huge, -huge, .25), huge/2)
    u, c = np.array([2, 4]), np.array([-1, 1])
    d = model(6, 2)
    for w in (0., .25, 1., 1.5):
        y = d.guided_noise(u, c, w)
        close(y, (1-w)*u + w*c)
        assert y.dtype == np.float64 and not any(np.shares_memory(y, a) for a in (u, c))
    with pytest.raises(ValueError):
        d.guided_noise(u, c, -.01)


@pytest.mark.core_logic
@pytest.mark.cp3_stability
def test_nonfinite():
    d = model(6, 2, dynamic_thresholding=True)
    x = np.ones(2)
    for bad in (np.nan, np.inf, -np.inf):
        y = np.array([1., bad])
        for fn, args in [(d.step, (y, x, 2, 1)), (d.step, (x, y, 2, 1)),
                         (d.step, (x, x, 2, 1, 1, y)), (d.threshold_x0, (y,)),
                         (d.guided_noise, (y, x)), (d.guided_noise, (x, y, 0)),
                         (d.guided_noise, (x, x, bad))]:
            with pytest.raises(ValueError):
                fn(*args)


@pytest.mark.retrieval
@pytest.mark.cp2_fidelity
def test_percentile():
    x = np.array([[[-8., -2.], [0., 1.]], [[.1, .2], [-.5, .8]]])
    d = model(6, 2, True, True, .5, .1)
    y = d.threshold_x0(x)
    close(y[0], [[-1, -1], [0, 2/3]])
    close(y[1], x[1])
    close(d.threshold_x0(x[0].ravel()), [-1, -1, 0, 2/3])
    assert not np.shares_memory(y, x)


@pytest.mark.plan_contract
@pytest.mark.cp1_contract
def test_threshold_modes():
    d = model(10, 5, dynamic_thresholding=True, thresholding_percentile=.75)
    raw = np.array([[[-8., -2.], [1., 4.]]])
    eps = np.full_like(raw, .3)
    a, b = d.alpha_bar[[8, 4]]
    x = np.sqrt(a)*raw + np.sqrt(1-a)*eps
    clean = np.clip(raw/5., -1, 1)
    k = np.sqrt((1-b)/(1-a))
    close(d.step(x, eps, 8, 4, eta=0.), k*x + (np.sqrt(b)-k*np.sqrt(a))*clean)
    x = np.array([3., -4., .5])
    y = model(6, 2).threshold_x0(x)
    assert not np.shares_memory(x, y)
    close(y, x)
    close(model(6, 2, True, clip_range=2).threshold_x0(x), [2, -2, .5])
    close(model(6, 2, False, True, 1).threshold_x0(x), x/4)


@pytest.mark.core_logic
@pytest.mark.cp3_stability
def test_precision():
    d = model(1000, 10, dynamic_thresholding=True)
    x = np.array([1e5, -2., 4.], dtype=np.float32)
    eps = x[::-1]
    z = np.array([1., 2., -1.])
    before = x.copy()
    out = d.step(x, eps, 999, 0, 1., z)
    assert out.dtype == np.float64 and np.isfinite(out).all()
    assert not any(np.shares_memory(out, a) for a in (x, eps, z))
    np.testing.assert_array_equal(x, before)
    close(z, [1, 2, -1])
    close(d.threshold_x0(np.zeros((3, 4))), np.zeros((3, 4)))


def branches(x, t):
    return .13*x + .01*t, -.25*x + .02*t


@pytest.mark.retrieval
@pytest.mark.cp4_coupled
def test_guided_trajectory():
    d = model(17, 4, dynamic_thresholding=True, thresholding_percentile=.75)
    initial = np.arange(12).reshape(2, 3, 2)/5 - .5
    rng = np.random.default_rng(42)
    expected = initial.copy()
    seen = []

    def predict(x, t):
        seen.append(t)
        return branches(x, t)

    for t, p in zip([12, 8, 4, 0], [8, 4, 0, -1]):
        a = d.alpha_bar[t]
        b = d.alpha_bar[p] if p >= 0 else 1.
        u, c = branches(expected, t)
        raw = (expected - np.sqrt(1-a)*(2*c-u))/np.sqrt(a)
        scales = np.array([max(1., np.quantile(abs(row), .75)) for row in raw])
        clean = np.clip(raw/scales[:, None, None], -1, 1)
        var = .36*(1-b)*(b-a)/(b*(1-a))
        ratio = np.sqrt((1-b-var)/(1-a))
        expected = (ratio*expected + (np.sqrt(b)-ratio*np.sqrt(a))*clean
                    + np.sqrt(var)*rng.standard_normal(initial.shape))
    y, state = d.denoise_loop(initial, predict, eta=.6, guidance_scale=2.)
    assert seen == [12, 8, 4, 0]
    close(y, expected, atol=1e-12, rtol=1e-12)
    assert state['rng_state'] == rng.bit_generator.state


@pytest.mark.plan_contract
@pytest.mark.cp1_contract
def test_snapshot():
    x = np.arange(6.).reshape(2, 3)
    d = model(8, 4)
    y, state = d.denoise_loop(x, branches, stop_after=0)
    assert set(state) == {'next_index', 'x', 'rng_state'}
    assert state['next_index'] == 0 and state['x'].dtype == np.float64
    y[:] = -1
    close(state['x'], np.arange(6).reshape(2, 3))
    state['x'][:] = 0
    close(x, np.arange(6).reshape(2, 3))
    assert state['rng_state'] == np.random.default_rng(42).bit_generator.state


@pytest.mark.plan_contract
@pytest.mark.cp3_stability
def test_invalid_resume():
    d = model(8, 4)
    x = np.ones(3)
    _, state = d.denoise_loop(x, branches)
    for bad in ({}, dict(state, next_index=5), dict(state, next_index=-1),
                dict(state, x=x[:2]), dict(state, rng_state={}), dict(state, extra=0)):
        with pytest.raises(ValueError):
            d.denoise_loop(x, branches, resume_state=bad)
    for kw in (dict(stop_after=-1), dict(eta=2), dict(guidance_scale=-1)):
        with pytest.raises(ValueError):
            d.denoise_loop(x, branches, **kw)


@pytest.mark.core_logic
@pytest.mark.cp4_coupled
def test_resume():
    d = model(61, 9, dynamic_thresholding=True)
    x = np.linspace(-2, 2, 36).reshape(2, 6, 3)
    full, end = d.denoise_loop(x, branches, .8, 1.7, 93)
    part, saved = d.denoise_loop(x, branches, .8, 1.7, 93, stop_after=3)
    assert saved['next_index'] == 3
    np.testing.assert_array_equal(saved['x'], part)
    old = copy.deepcopy(saved)
    part[:] = 0
    _, more = d.denoise_loop(x*0, branches, .8, 1.7, 1, saved, 2)
    assert more['next_index'] == 5
    result, final = d.denoise_loop(x, branches, .8, 1.7, 2, more, 90)
    assert result.tobytes() == full.tobytes() == final['x'].tobytes()
    assert final['next_index'] == 9 and final['rng_state'] == end['rng_state']
    assert saved['rng_state'] == old['rng_state']
    np.testing.assert_array_equal(saved['x'], old['x'])
    close(d.execute(result, 3, 4), full[:, 2:])


@pytest.mark.regression
@pytest.mark.cp4_coupled
def test_single_prediction():
    x = np.array([.2, -.6])
    d = model(9, 3)
    y, state = d.denoise_loop(x, lambda a, t: branches(a, t)[1], guidance_scale=3)
    close(y, d.denoise_loop(x, branches)[0])
    assert state['rng_state'] == np.random.default_rng(42).bit_generator.state
    out, _ = d.denoise_loop(x, lambda *_: pytest.fail('already finished'), resume_state=state)
    assert out.tobytes() == y.tobytes()


@pytest.mark.retrieval
@pytest.mark.cp5_stress
def test_batch_independence():
    rng = np.random.default_rng(901)
    d = model(50, 7, dynamic_thresholding=True)
    x = rng.normal(size=(24, 4, 64, 9))*np.arange(24)[:, None, None, None]
    y = d.threshold_x0(x)
    for row, actual in zip(x, y):
        s = max(1., np.quantile(abs(row), .995))
        close(actual, np.clip(row/s, -1, 1))
    close(d.execute(y, 61, 4), y[..., -4:, :])


@pytest.mark.core_logic
@pytest.mark.cp5_stress
def test_random_splits():
    for n in (101, 1000):
        d = model(n, 20)
        power = np.cos((np.arange(n+1)/n + .008)*np.pi/2.016)**2
        alpha = np.cumprod(np.maximum(.001, power[1:]/power[:-1]))
        close(d.alpha_bar, alpha, rtol=1e-11, atol=0.)
    initial = np.arange(12.).reshape(2, 3, 2)/10
    expected = initial.copy()
    for t in range(950, -1, -50):
        a, b = alpha[t], alpha[t-50] if t else 1.
        eps = .03*expected + .0001*t
        k = np.sqrt(b/a)
        expected = k*expected + (np.sqrt(1-b)-k*np.sqrt(1-a))*eps
    result, _ = d.denoise_loop(initial, lambda x, t: .03*x + .0001*t)
    close(result, expected, rtol=1e-10, atol=1e-11)
    rng = np.random.default_rng(51)
    for n, k in [(1, 1), (13, 13), (101, 12), (1000, 24)]:
        x = rng.standard_normal((5, 12, 4))
        d = model(n, k, True)
        full, _ = d.denoise_loop(x, branches, 1., 0.)
        for split in rng.integers(0, k+1, 4):
            _, state = d.denoise_loop(x, branches, 1., 0., stop_after=int(split))
            y, _ = d.denoise_loop(x, branches, 1., 0., resume_state=state)
            assert y.tobytes() == full.tobytes()
