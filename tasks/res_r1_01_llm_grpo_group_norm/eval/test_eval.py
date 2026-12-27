import math
from time import perf_counter
import numpy as np
import pytest

from src import alignment
from src.alignment import compute_dpo_loss, compute_grpo_loss, group_advantages


def loss(ratios, rewards=(0, 2), **kwargs):
    pi = np.log(np.array(ratios, float).reshape(len(rewards), -1))
    return compute_grpo_loss(pi, np.zeros_like(pi), pi, rewards,
                             np.ones_like(pi, bool), 2, **kwargs)


@pytest.mark.retrieval
@pytest.mark.cp2_fidelity
def test_groups():
    got = group_advantages([0, 2, 9, 5], 2)
    np.testing.assert_allclose(got, [-1/1.0001, 1/1.0001, 2/2.0001, -2/2.0001])


@pytest.mark.retrieval
@pytest.mark.cp2_fidelity
def test_epsilon():
    np.testing.assert_allclose(group_advantages([0, .0002], 2), [-.5, .5])


@pytest.mark.core_logic
@pytest.mark.cp3_stability
def test_constant():
    with np.errstate(over="raise", invalid="raise"):
        assert compute_grpo_loss([[0.]], [[-800.]], [[0.]], [1.], [[True]], 1) == 0.
    for g in (1, 3):
        np.testing.assert_array_equal(group_advantages([.1]*3, g), np.zeros(3))


@pytest.mark.plan_contract
@pytest.mark.cp1_contract
def test_shape():
    for x, g in [([1], 2), ([1], 0), ([[1]], 1)]:
        with pytest.raises(ValueError):
            group_advantages(x, g)


@pytest.mark.retrieval
@pytest.mark.cp2_fidelity
def test_clip():
    assert loss([.2, 2]) == pytest.approx(-.2/1.0001)


@pytest.mark.core_logic
@pytest.mark.cp2_fidelity
def test_unfavorable():
    assert loss([2, .5], clip_eps=.1) == pytest.approx(.75/1.0001)
    assert loss([.1, 3], clip_eps=.1) == pytest.approx(-.1/1.0001)


@pytest.mark.retrieval
@pytest.mark.cp2_fidelity
def test_kl():
    x = np.zeros((2, 1))
    got = compute_grpo_loss(x, x, np.array([[1], [-1]]), [2, 2], x == 0, 2)
    assert got == pytest.approx(.04*(np.cosh(1)-1))


@pytest.mark.core_logic
@pytest.mark.cp3_stability
def test_clamp():
    for d in (-900., 900.):
        x = np.zeros((1, 1))
        got = compute_grpo_loss(x, x, x+d, [0], x == 0, 1, beta=1)
        assert got == pytest.approx(np.exp(np.sign(d)*20)-1-d, rel=1e-12)


@pytest.mark.retrieval
@pytest.mark.cp2_fidelity
def test_mask():
    pi = np.log([[np.nan, 1], [1, 1.2], [np.nan, np.nan], [1, 1]])
    got = compute_grpo_loss(pi, np.zeros_like(pi), pi, [0, 2, 0, 2], np.isfinite(pi), 2)
    assert got == pytest.approx(-1.1/3/1.0001)


@pytest.mark.core_logic
@pytest.mark.cp3_stability
def test_empty():
    for shape in ((0, 5), (4, 0)):
        z = np.zeros(shape)
        check((z, z, z, np.arange(shape[0]), z == 0, 2))
    x = np.full((2, 3), np.nan)
    assert compute_grpo_loss(x, x, x, [1, 2], np.isfinite(x), 2) == 0


@pytest.mark.plan_contract
@pytest.mark.cp1_contract
def test_readonly():
    args = [np.full((2, 1), v) for v in (-1., -2., -3.)] + [np.arange(2.), np.ones((2, 1), bool)]
    for x in args:
        x.setflags(write=False)
    assert np.isfinite(compute_grpo_loss(*args, 2))


@pytest.mark.regression
@pytest.mark.cp1_contract
def test_dpo():
    got = compute_dpo_loss([2, 1], [0, 2], .5)
    assert got == pytest.approx(np.log1p(np.exp([-1, .5])).mean())


def run(*args, **kw):
    assert hasattr(alignment, "compute_grpo_loss_and_grad")
    res = alignment.compute_grpo_loss_and_grad(*args, **kw)
    assert isinstance(res, tuple) and len(res) == 3
    return res


def batch():
    x = np.array([[.3, -.4, .11], [-.5, .45, .08], [0., .7, -.2], [-.4, .03, .4]])
    mask = np.array([[1, 1, 0], [1, 1, 1], [0, 0, 0], [0, 1, 0]], bool)
    x[~mask] = np.nan
    return x, np.where(mask, 0., np.inf), np.where(mask, -.2, -np.inf), [0, 5, 4, 4], mask, 2


def reference(x, old, ref, rewards, mask, g, kl_type="k3",
              advantage_mode="grpo", reduction="seq_mean", beta=.04, clip_eps=.2):
    beta, clip_eps = float(beta), float(clip_eps)
    grad = np.zeros_like(x, float)
    active = int(mask.any(1).sum())
    n = int(mask.sum())
    value = divergences = hits = 0
    for i, j in zip(*mask.nonzero()):
        start = i // g * g
        pool = rewards if advantage_mode == "reinforce_pp" else rewards[start:start+g]
        mu = math.fsum(pool) / len(pool)
        sd = math.sqrt(sum((v-mu)**2 for v in pool) / len(pool))
        a = (rewards[i]-mu)/(sd+.0001) if max(pool) != min(pool) else 0.
        p = math.exp(x[i, j]-old[i, j]) if a else 1.
        bound = 1 + math.copysign(clip_eps, a)
        hit = p*a > bound*a
        hits += int(hit)
        u = x[i, j]-ref[i, j]
        if kl_type == "k1":
            k, slope = u, 1.
        elif kl_type == "k2":
            k, slope = u*u/2, u
        else:
            k = math.expm1(max(-20, min(20, -u))) + u
            slope = 1-math.exp(-u) if abs(u) < 20 else 1.
        divergences += k
        denom = n if reduction == "token_mean" else active * mask[i].sum()
        value += (beta*k - min(p*a, bound*a))/denom
        grad[i, j] = (beta*slope - (0 if hit else p*a))/denom
    return value, grad, dict(valid_tokens=n, active_seqs=active,
                             mean_kl=divergences/max(n, 1), clip_frac=hits/max(n, 1))


def check(args, **kw):
    loss, grad, stats = run(*args, **kw)
    value, expected, metrics = reference(*args, **kw)
    assert type(loss) is float and loss == pytest.approx(value, rel=1e-11, abs=1e-12)
    assert grad.shape == args[0].shape and grad.dtype == np.float64
    np.testing.assert_allclose(grad, expected, rtol=1e-10, atol=1e-12)
    assert (grad[~args[4]] == 0).all()
    assert isinstance(stats, dict) and stats.keys() == metrics.keys()
    assert stats == pytest.approx(metrics, rel=1e-11, abs=1e-12)
    for name in metrics:
        assert type(stats[name]) is (int if name in ("active_seqs", "valid_tokens") else float)
    return grad


def difference(args, h=1e-5, **kw):
    grad = check(args, **kw)
    for idx in zip(*args[4].nonzero()):
        plus, minus = args[0].copy(), args[0].copy()
        plus[idx] += h
        minus[idx] -= h
        numeric = (run(plus, *args[1:], **kw)[0] - run(minus, *args[1:], **kw)[0])/(2*h)
        np.testing.assert_allclose(grad[idx], numeric, rtol=1e-5, atol=1e-8)


@pytest.mark.plan_contract
@pytest.mark.cp1_contract
def test_invalid_groups():
    for r, g, mode, eps in [([1], True, "grpo", 1), ([1], 1., "grpo", 1),
                            ([1], 2, "reinforce_pp", 1), ([np.inf], 1, "grpo", 1),
                            ([np.nan], 1, "grpo", 1), ([1], 1, "batch", 1),
                            ([1], 1, "grpo", 0), ([1], 1, "grpo", -1)]:
        with pytest.raises(ValueError):
            group_advantages(r, g, mode, eps)


@pytest.mark.plan_contract
@pytest.mark.cp1_contract
def test_invalid_loss():
    for kw in [dict(kl_type="kl"), dict(advantage_mode="none"), dict(reduction="sum"),
               dict(beta=-1), dict(clip_eps=1)]:
        with pytest.raises(ValueError):
            run(*batch(), **kw)
    for i, bad in [(0, np.ones(4)), (1, np.zeros((4, 1))), (2, np.full((4, 3), np.nan)),
                   (3, [1, 2]), (4, np.ones((4, 3)))]:
        args = list(batch())
        args[i] = bad
        with pytest.raises(ValueError):
            run(*args)


@pytest.mark.plan_contract
@pytest.mark.cp1_contract
def test_detached():
    args = list(batch())
    args[3] = np.array(args[3], float)
    for x in args[:-1]:
        x.setflags(write=False)
    grad = check(args)
    assert not any(np.shares_memory(x, grad) for x in args[:-1])
    assert not np.shares_memory(args[3], group_advantages(args[3], 2))


@pytest.mark.regression
@pytest.mark.cp1_contract
def test_wrapper():
    args = batch()
    assert compute_grpo_loss(*args, .3, .2) == pytest.approx(reference(*args, clip_eps=.3, beta=.2)[0])


@pytest.mark.retrieval
@pytest.mark.cp2_fidelity
def test_global():
    r = np.array([1., 1., 2., 9.])
    np.testing.assert_allclose(group_advantages(r, 2, "reinforce_pp", .1),
                               (r-r.mean())/(r.std()+.1))
    assert (group_advantages([.1]*3, 3, "reinforce_pp") == 0).all()


@pytest.mark.core_logic
@pytest.mark.cp2_fidelity
def test_estimators():
    for k in ("k1", "k2", "k3"):
        check(batch(), kl_type=k, beta=.7)


@pytest.mark.retrieval
@pytest.mark.cp2_fidelity
def test_reductions():
    for mode in ("seq_mean", "token_mean"):
        check(batch(), reduction=mode)


@pytest.mark.core_logic
@pytest.mark.cp2_fidelity
def test_ties():
    x = np.log([[.8], [1.2]])
    check((x, np.zeros_like(x), x, [0, 1], x == x, 2))


@pytest.mark.retrieval
@pytest.mark.cp2_fidelity
def test_statistics():
    check(batch(), beta=0.)


@pytest.mark.core_logic
@pytest.mark.cp3_stability
def test_extreme():
    x = np.zeros((3, 2))
    with np.errstate(over="raise", invalid="raise"):
        check((x, x+[800, -800], x+[-800, 800], [.1]*3, x == 0, 3))
    check((x, x, x+[-20, 20], [1]*3, x == 0, 3))
    check((x, x, x, [1]*3, x != 0, 3))


@pytest.mark.core_logic
@pytest.mark.cp3_stability
def test_derivative():
    difference(batch(), clip_eps=.15)
    check(batch(), clip_eps=np.float16(.2), beta=np.float16(.04))
    for k in ("k1", "k2", "k3"):
        difference(batch(), kl_type=k)
    x = np.zeros((1, 1))
    for d in (-30., 30.):
        difference((x, x, x+d, [1], x == 0, 1), h=.125, beta=1.)


@pytest.mark.core_logic
@pytest.mark.cp4_coupled
def test_combined():
    args = batch()
    args[2][0, 0] = 33
    args[2][1, 1] = -31
    check(args, advantage_mode="reinforce_pp", reduction="token_mean", kl_type="k3")


@pytest.mark.core_logic
@pytest.mark.cp5_stress
def test_random():
    rng = np.random.default_rng(710)
    for i in range(40):
        x, old, ref = rng.normal(size=(3, 6, 4))
        mask = rng.random(x.shape) < .6
        x[~mask] = np.nan
        difference((x, old, ref, rng.normal(size=6), mask, 3),
                   advantage_mode=("grpo", "reinforce_pp")[i % 2],
                   reduction=("seq_mean", "token_mean")[i//2 % 2],
                   kl_type=("k1", "k2", "k3")[i % 3])


@pytest.mark.plan_contract
@pytest.mark.cp5_stress
def test_speed():
    rng = np.random.default_rng(302)
    mask = np.arange(256) < rng.integers(0, 257, (256, 1))
    args = (*rng.normal(size=(3, 256, 256)), rng.normal(size=256), mask, 8)
    start = perf_counter()
    loss, grad, stats = run(*args)
    assert perf_counter() - start < .5
    expected, slope, metrics = reference(*args)
    assert loss == pytest.approx(expected, rel=1e-10, abs=1e-12)
    np.testing.assert_allclose(grad, slope, rtol=1e-10, atol=1e-12)
    assert stats == pytest.approx(metrics)
