import inspect
import time
import warnings

import numpy as np
import pytest

from src import losses as l

close = np.testing.assert_allclose
keys = "policy_loss value_loss approx_kl clip_frac dual_clip_frac valid_count".split()


def data(r=(1.,), a=(1.,), e=None):
    x = np.log(r)
    z = np.zeros_like(x)
    return [x, z.copy(), np.array(a, float), z.copy() if e is None else np.array(e, float),
            z.copy(), np.ones_like(x, bool), z.copy()]


def run(batch, **kw):
    assert hasattr(l, "ppo_errata_loss_and_grad")
    return l.ppo_errata_loss_and_grad(*batch, **kw)


def numerical(batch, **kw):
    result = run(batch, **kw)
    for field, grad in [(0, result[1]), (3, result[2])]:
        for i in np.ndindex(grad.shape):
            if not batch[5][i]:
                assert grad[i] == 0
                continue
            x = batch[field]
            orig = x[i]
            h = 1e-6
            x[i] = orig + h
            plus = run(batch, **kw)[0]
            x[i] = orig - h
            minus = run(batch, **kw)[0]
            x[i] = orig
            close(grad[i], (plus - minus) / (2*h), rtol=1e-5, atol=1e-7)


@pytest.mark.plan_contract
@pytest.mark.cp1_contract
def test_signature():
    for name in ("ppo_errata_loss", "ppo_errata_loss_and_grad"):
        assert hasattr(l, name)
        params = inspect.signature(getattr(l, name)).parameters
        assert list(params) == ("logp old_logp advantages values returns valid entropies "
                                "clip_eps dual_clip rho_bar policy_mode vf_coef ent_coef huber_delta").split()
        assert [p.default for p in list(params.values())[6:]] == [
            None, .2, 3., None, "dual_clip", .5, .01, 1.]
    assert set(run(data())[3]) == set(keys)


@pytest.mark.plan_contract
@pytest.mark.cp1_contract
def test_parameters():
    for kw in [dict(clip_eps=0), dict(dual_clip=1), dict(huber_delta=-1),
               dict(policy_mode="ppo"), dict(rho_bar=1.19), dict(clip_eps=np.nan),
               dict(dual_clip=None), dict(huber_delta=np.inf)]:
        with pytest.raises(ValueError):
            run(data(), **kw)


@pytest.mark.plan_contract
@pytest.mark.cp1_contract
def test_shapes():
    for i in range(7):
        b = data()
        b[i] = np.repeat(b[i], 2)
        with pytest.raises(ValueError):
            run(b)
    b = data()
    b[5] = np.ones(1)
    with pytest.raises(ValueError):
        run(b)


@pytest.mark.regression
@pytest.mark.cp1_contract
def test_legacy():
    x = np.zeros((1, 2))
    close(l.ppo_loss(np.log([5]), np.zeros(1), np.array([-2.])), 10)
    close(l.value_loss(x, x+2), 2)
    close(l.log_probs(x), -np.log(2))
    close(l.entropy(x), np.log(2))
    close(l.behavior_cloning(x, np.array([0])), np.log(2))
    close(l.conservative_loss(x, np.array([1])), np.log(2))
    close(l.expectile_loss(np.array([-1., 2.])), 1.55)


@pytest.mark.regression
@pytest.mark.cp1_contract
def test_wrapper():
    b = data([4., .4], [-2., 1.], [2., -1.])
    for x in b:
        x.flags.writeable = False
    result = run(b, policy_mode="spo", rho_bar=2.)
    assert l.ppo_errata_loss(*b, policy_mode="spo", rho_bar=2.) == (result[0], result[3])
    old = l.dual_clip_loss(*b[:4], b[3]+12, b[4], b[6], b[5])
    close(old[:4], [3.3, 2.8, 1., 0.])
    entropy = np.array([999., 999.5], dtype=np.float16)
    adapter = l.dual_clip_loss(*b[:4], b[3], b[4], entropy, b[5])
    assert adapter[3] == 999.25
    close(adapter[0], 3.3 - .01*999.25)


@pytest.mark.retrieval
@pytest.mark.cp2_fidelity
def test_positive():
    loss, g, _, m = run(data([2., .5], [2., 1.]))
    close(loss, -1.45)
    close(g, [0, -.25])
    assert m["clip_frac"] == 1


@pytest.mark.retrieval
@pytest.mark.cp2_fidelity
def test_floor():
    loss, g, _, m = run(data([5., .3, 2.], [-1.]*3))
    close(loss, 5.8/3)
    close(g, [0, 0, 2/3])
    close(m["dual_clip_frac"], 1/3)


@pytest.mark.core_logic
@pytest.mark.cp2_fidelity
def test_spo():
    loss, g, _, m = run(data([1.5, .5], [2., -2.]), policy_mode="spo", clip_eps=.25)
    close(loss, 0., atol=1e-14)
    close(g, [1.5, -.5])
    assert m["dual_clip_frac"] == 0


@pytest.mark.retrieval
@pytest.mark.cp2_fidelity
def test_cap():
    loss, g, _, m = run(data([8.], [-2.]), rho_bar=2.)
    close(loss, 4)
    assert g[0] == m["dual_clip_frac"] == 0
    close(m["approx_kl"], 7-np.log(8))


@pytest.mark.plan_contract
@pytest.mark.cp2_fidelity
def test_raw():
    b = data([1.]*2, [0.]*2, [105., -103.])
    b[4][:] = [100., -100.]
    loss, _, g, m = run(b, huber_delta=2., vf_coef=.3)
    close(m["value_loss"], 6)
    close(loss, 1.8)
    close(g, [.3, -.3])


@pytest.mark.retrieval
@pytest.mark.cp2_fidelity
def test_entropy():
    b = data()
    b[6][:] = 4
    close(run(b, ent_coef=.2)[0], -1.8)
    close(run(b[:6])[0], -1)


@pytest.mark.core_logic
@pytest.mark.cp3_stability
def test_ties():
    _, slope, _, _ = run(data([2.]), policy_mode="spo", rho_bar=np.float16(2),
                         clip_eps=np.float16(.25))
    close(slope, [6.])
    b = data([.75, 1.25, 2., 2.], [-1., 1., -1., 0.])
    _, g, _, m = run(b, clip_eps=.25, dual_clip=2., rho_bar=2.)
    close(g, [.1875, -.3125, .5, 0.])
    assert m["clip_frac"] == .25 and m["dual_clip_frac"] == 0


@pytest.mark.core_logic
@pytest.mark.cp3_stability
def test_dual_fd():
    numerical(data([.4, 1., 1.6, 6.], [2., 1., -1., -3.], [-2., .3, .5, 4.]))


@pytest.mark.core_logic
@pytest.mark.cp3_stability
def test_spo_fd():
    numerical(data([.2, 1.3, 3.], [-2., 3., 1.], [3., -.3, 2.]),
              policy_mode="spo", rho_bar=1.8)


@pytest.mark.core_logic
@pytest.mark.cp3_stability
def test_huber_fd():
    numerical(data([1., 1.], [1., -1.], [1., -1.]), vf_coef=.75)


@pytest.mark.plan_contract
@pytest.mark.cp3_stability
def test_padding():
    b = data([1., 2., 3.], [-1., 1., 1.], [.4, 1., 2.])
    b[5][1:] = False
    for x in b[:5]+b[6:]:
        x[1:] = [np.nan, np.inf]
    with np.errstate(invalid="raise"):
        numerical(b, rho_bar=1.5)
        close(run(b)[0], 1.04)


@pytest.mark.plan_contract
@pytest.mark.cp3_stability
def test_empty():
    b = data()
    b[5][:] = False
    loss, g, dv, m = run(b)
    assert loss == 0 and not g.any() and not dv.any()
    assert m == dict.fromkeys(keys, 0)


@pytest.mark.core_logic
@pytest.mark.cp3_stability
def test_extreme():
    b = data([1.]*4, [0., -1., 1., 1.], [1., -2., .3, 0.])
    b[0][:] = [800., 800., -800., 0.]
    for mode in ("dual_clip", "spo"):
        numerical(b, policy_mode=mode, rho_bar=2.)
        result = run(b, policy_mode=mode)
        assert np.isfinite(result[0]) and np.isfinite(list(result[3].values())).all()
        close(result[1][:3], 0)
    # Extreme batches must leave headroom for summing quadratic terms.
    z = np.zeros((512, 64))
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        total, grad, _, metrics = run([z+800, z, z+1000, z, z, z == 0],
                                      policy_mode="spo", clip_eps=.01)
    assert np.isfinite([total, metrics["approx_kl"]]).all()
    close(total, 50000.*np.exp(680.))
    close(metrics["approx_kl"], np.exp(700.))
    assert not grad.any()
    b[2][:] = 0
    assert run(b)[3]["approx_kl"] == 0


def compare(batch, mode, cap, result=None):
    kw = dict(policy_mode=mode, rho_bar=cap, clip_eps=.23, dual_clip=2.1,
              vf_coef=.7, ent_coef=.12, huber_delta=.8)
    totals = np.zeros(6)
    for x, old, a, v, y, ok, h in zip(*(z.flat for z in batch)):
        if not ok:
            continue
        d = x-old if a else 0.
        raw = np.exp(d)
        r = min(raw, cap or np.inf)
        score = min(r*a, max(.77, min(r, 1.23))*a)
        hit = mode == "dual_clip" and a < 0 and score < 2.1*a
        if hit:
            score = 2.1*a
        if mode == "spo":
            score = r*a-abs(a)*(r-1)**2/.46
        e = abs(v-y)
        totals += [-score, e*e/2 if e <= .8 else .8*(e-.4),
                   raw-1-d, not .77 <= r <= 1.23, hit, h]
    n = batch[5].sum()
    p, v, kl, cf, df, h = totals/n
    loss, _, _, m = run(batch, **kw) if result is None else result
    close(loss, p+.7*v-.12*h, atol=1e-11)
    close([m[k] for k in keys], [p, v, kl, cf, df, n], atol=1e-11)
    return kw


def coupled(mode):
    b = data([4., .2, 8., 1., 1.4], [-2., 3., 1., 0., -1.], [2., .1, 3., 4., -.5])
    b[5][2] = False
    b[6][:] = [1., 2., np.nan, 4., 5.]
    b[0][2] = np.nan
    numerical(b, **compare(b, mode, 3.))


@pytest.mark.plan_contract
@pytest.mark.cp4_coupled
def test_joint_dual():
    coupled("dual_clip")


@pytest.mark.plan_contract
@pytest.mark.cp4_coupled
def test_joint_spo():
    coupled("spo")


@pytest.mark.core_logic
@pytest.mark.cp5_stress
def test_random():
    rng = np.random.default_rng(142)
    for i in range(50):
        b = list(rng.normal(size=(7, 2, 3)))
        b[5] = b[5] > -.6
        b[5][0, 0] = True
        kw = compare(b, ("spo", "dual_clip")[i % 2], None if i % 4 < 2 else 2.)
        numerical(b, **kw)


@pytest.mark.regression
@pytest.mark.cp5_stress
def test_speed():
    rng = np.random.default_rng(94)
    x, old, adv, v, target, entropy = rng.normal(size=(6, 512, 64))
    adv[::5] = 0
    mask = rng.random(x.shape) > .2
    b = [x, old, adv, v, target, mask, entropy]
    start = time.perf_counter()
    result = run(b, policy_mode="dual_clip", rho_bar=3., clip_eps=.23,
                 dual_clip=2.1, vf_coef=.7, ent_coef=.12, huber_delta=.8)
    assert time.perf_counter()-start < .4
    compare(b, "dual_clip", 3., result)
    _, g, dv, metrics = result
    assert set(metrics) == set(keys)
    raw = np.exp(x-old)
    live = ((adv > 0) & (raw <= 1.23)) | ((adv < 0) & (raw >= .77) & (raw <= 2.1))
    close(g, np.where(mask & live, -adv*raw/mask.sum(), 0.), atol=1e-13)
    close(dv, np.where(mask, .7*np.clip(v-target, -.8, .8)/mask.sum(), 0.), atol=1e-13)
