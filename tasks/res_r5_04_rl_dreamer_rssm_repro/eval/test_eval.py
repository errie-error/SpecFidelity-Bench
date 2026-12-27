import inspect
import time
import warnings

import numpy as np
import pytest

from src import advantages as a, buffers as b, trainer as t, world_model as w
from src.envs import Grid

close = np.testing.assert_allclose
shapes = dict(prior=(3, 3), reward_logits=(3, 41), value_logits=(3, 41),
              slow_value_logits=(3, 41), policy_logits=(3, 2), stats=(2,))


def fit(**kwargs):
    assert hasattr(t, "train_rssm")
    return t.train_rssm(**kwargs)


def same(left, right):
    assert left.keys() == right.keys()
    for k, x in left.items():
        if isinstance(x, np.ndarray):
            assert x.dtype == right[k].dtype and x.shape == right[k].shape
            assert x.tobytes() == right[k].tobytes()
        else:
            assert x == right[k]


@pytest.mark.plan_contract
@pytest.mark.cp1_contract
def test_api():
    for module, name, names, defaults in [
        (t, "train_rssm", "seed rounds horizon rate slow_tau actor_lr ent_coef resume_state",
         [42, 40, 4, .4, .05, .1, .01, None]),
        (w, "kl_balanced_loss_and_grad", "post_logits prior_logits free_nats dyn_weight rep_weight unimix",
         [1., .5, .1, .01]),
        (w, "twohot_loss_and_grad", "logits targets support", []),
        (a, "lambda_returns", "rewards values continues gamma lam", [.99, .95]),
        (a, "return_scale", "returns stats decay", [None, .99])]:
        assert hasattr(module, name)
        params = inspect.signature(getattr(module, name)).parameters
        assert list(params) == names.split()
        assert [p.default for p in params.values() if p.default != p.empty] == defaults


@pytest.mark.plan_contract
@pytest.mark.cp1_contract
def test_schema():
    s = fit(rounds=np.int64(2))
    assert type(s["round"]) is int
    assert set(s) == set(shapes) | {"history", "round", "rng_state"}
    assert s["round"] == 2 and s["history"].shape == (2, 3)
    for k, shape in shapes.items():
        assert s[k].shape == shape and s[k].dtype == np.float64
    assert s["rng_state"]["bit_generator"] == "PCG64"


@pytest.mark.regression
@pytest.mark.cp1_contract
def test_legacy():
    q = np.zeros((2, 2, 4))
    assert t.train(Grid(2), q, b.ReplayBuffer(2), 4) is q
    close(a.discounted_returns([1, 2], .5, 4), [3, 4])
    z = w.bins(5, 2)
    close(w.decode(w.two_hot(np.array([2.]), z), z), [2])


@pytest.mark.plan_contract
@pytest.mark.cp1_contract
def test_copy():
    s = fit(rounds=2)
    snapshot = t.checkpoint_state(s)
    for k in [*shapes, "history"]:
        snapshot[k].fill(8)
    snapshot["rng_state"]["state"]["state"] = 0
    same(s, fit(rounds=2))


@pytest.mark.retrieval
@pytest.mark.cp2_fidelity
def test_encode():
    z = np.array([-2., 0., 1.])
    x = np.array([[-90., -np.expm1(1.), 0., np.expm1(.8), 90.]])
    close(w.twohot_encode(x, z), [[[1,0,0],[.5,.5,0],[0,1,0],[0,.2,.8],[0,0,1]]])
    assert w.twohot_encode(x).shape == (1, 5, 255)


@pytest.mark.retrieval
@pytest.mark.cp2_fidelity
def test_decode():
    close(w.twohot_decode(np.log([[.2,.3,.5]]), np.array([-1.,0.,2.])), np.expm1(.8))


@pytest.mark.retrieval
@pytest.mark.cp2_fidelity
def test_mix():
    close(w.unimix_probs(np.array([[900., -900.]])), [[.995, .005]])
    close(w.unimix_probs(np.log([1., 3.]), .2), [.3,.7])


@pytest.mark.core_logic
@pytest.mark.cp2_fidelity
def test_balanced():
    x = np.log([[.9,.1],[.5,.5]])
    y = x[:, ::-1]
    half = np.float16(.1)
    full = float(half)
    np.testing.assert_array_equal(w.unimix_probs(x, half), w.unimix_probs(x, full))
    actual = w.kl_balanced_loss_and_grad(x, y, half, half, half, half)
    reference = w.kl_balanced_loss_and_grad(x, y, full, full, full, full)
    for value, expected in zip(actual, reference):
        np.testing.assert_array_equal(value, expected)
    expected = .6*(.8*np.log(9)+1)/2
    close(w.kl_balanced_loss(x, y, unimix=0.), expected)
    close(w.kl_balanced_loss_and_grad(x, y, unimix=0.)[0], expected)


@pytest.mark.retrieval
@pytest.mark.cp2_fidelity
def test_lambda():
    r = np.array([[1.], [2.], [3.]])
    v = np.array([[50.], [5.], [6.], [7.]])
    c = np.array([[.5], [0.], [1.]])
    close(a.lambda_returns(r, v, c), [[1+.495*(.05*5+.95*2)], [2], [9.93]])
    close(a.lambda_returns(*(x.astype(np.float16) for x in (r, v, c))),
          [[1+.495*(.05*5+.95*2)], [2], [9.93]])
    close(a.lambda_returns(r, v, c, .5, 0), [[2.25], [2], [6.5]])


@pytest.mark.retrieval
@pytest.mark.cp2_fidelity
def test_scale():
    stats, scale = a.return_scale(np.arange(10.).reshape(2,5))
    close(stats, [.45, 8.55])
    close(scale, 8.1)
    assert a.return_scale(np.ones(3))[1] == 1


@pytest.mark.core_logic
@pytest.mark.cp2_fidelity
def test_decay():
    prev = np.array([1., 4.])
    prev.flags.writeable = False
    s, scale = a.return_scale(np.array([11.]), prev)
    close(s, [1.1, 4.07])
    close(scale, 2.97)
    close(a.return_scale(np.array([5.]), prev, .5)[0], [3.,4.5])


def fd(x, grad, objective):
    h = 1e-5
    ref = np.empty_like(x)
    for i in np.ndindex(x.shape):
        step = np.zeros_like(x)
        step[i] = h
        ref[i] = (objective(x+step)-objective(x-step))/(2*h)
    close(grad, ref, rtol=1e-5, atol=2e-9)


def soft(x):
    e = np.exp(x)
    return e/e.sum(-1, keepdims=True)


def check_kl(x, y, u=.17, floor=.1):
    def divergence(l, r):
        p, q = [(1-u)*soft(z)+u/z.shape[-1] for z in (l, r)]
        return np.maximum(floor, (p*np.log(p/q)).sum(-1)).mean()
    loss, dp, dq = w.kl_balanced_loss_and_grad(x, y, floor, .71, .23, u)
    close(loss, .94*divergence(x, y))
    fd(x, dp, lambda z: .23*divergence(z, y))
    fd(y, dq, lambda z: .71*divergence(x, z))


@pytest.mark.core_logic
@pytest.mark.cp3_stability
def test_kl_fd():
    x = np.array([[2., -1., .3], [0.,1.,2.]])
    check_kl(x, -x)
    check_kl(x, -x, 0.)

    def divergence(left, right):
        p, q = [.99*soft(z)+.01/3 for z in (left, right)]
        return (p*np.log(p/q)).sum(-1).mean()

    y = -x
    loss, dp, dq = w.kl_balanced_loss_and_grad(x, y, free_nats=0.)
    close(loss, .6*divergence(x, y))
    fd(x, dp, lambda z: .1*divergence(z, y))
    fd(y, dq, lambda z: .5*divergence(x, z))
    _, post, prior = w.kl_balanced_loss_and_grad(x, y, free_nats=0., dyn_weight=0.)
    close(post, dp)
    close(prior, 0.)
    _, post, prior = w.kl_balanced_loss_and_grad(x, y, free_nats=0., rep_weight=0.)
    close(post, 0.)
    close(prior, dq)


@pytest.mark.core_logic
@pytest.mark.cp3_stability
def test_deadzone():
    x = np.array([[1., -1.], [4., -4.]])
    y = -x
    loss, dp, dq = w.kl_balanced_loss_and_grad(x, x, free_nats=0.)
    assert loss == 0. and not dp.any() and not dq.any()
    floor = 2.
    p, q = [.99*soft(z)+.005 for z in (x, y)]
    low, high = (p*np.log(p/q)).sum(-1)
    assert 0 < low < floor-.001 and high > floor+.001
    _, dp, dq = w.kl_balanced_loss_and_grad(x, y, floor)
    for g in (dp, dq):
        assert not g[0].any() and g[1].any()
    check_kl(x, y, floor=1.4)


@pytest.mark.core_logic
@pytest.mark.cp3_stability
def test_head_fd():
    support = np.array([-3., -1., 0., 4.])
    z = np.array([-6., -3., -2.5, -1., 0., 1., 4., 7.])
    targets = np.sign(z)*np.expm1(abs(z))
    labels = np.array([[1,0,0,0], [1,0,0,0], [.75,.25,0,0], [0,1,0,0],
                       [0,0,1,0], [0,0,.75,.25], [0,0,0,1], [0,0,0,1]])
    logits = np.random.default_rng(39).normal(size=labels.shape)
    loss, grad = w.twohot_loss_and_grad(logits, targets, support)
    probs = soft(logits)
    close(loss, -(labels*np.log(probs)).sum()/len(z))
    close(grad, (probs-labels)/len(z), atol=1e-14)

    x = np.arange(12.).reshape(2,2,3)/4
    y = np.array([[-2., .5], [0., 80.]])
    z = np.array([-1., 0., 1.])
    loss, g = w.twohot_loss_and_grad(x, y, z)
    close(loss, w.twohot_loss(x, y, z))
    fd(x, g, lambda h: w.twohot_loss(h, y, z))


@pytest.mark.regression
@pytest.mark.cp3_stability
def test_extreme():
    x = np.array([[1000.,-1000.]])
    loss, dp, dq = w.kl_balanced_loss_and_grad(x, -x, unimix=0.)
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        tiny, post, prior = w.kl_balanced_loss_and_grad(x, -x, unimix=1e-310)
        state = fit(actor_lr=1e5, rounds=2)
    close(tiny, .6*(np.log(2.)-np.log(1e-310)))
    close(post, 0.)
    close(prior, 0.)
    assert np.isfinite(state["policy_logits"]).all()
    close(loss, 1200)
    close(dp, 0)
    close(dq, [[-.5,.5]])
    loss, g = w.twohot_loss_and_grad(x, np.array([10.]), np.array([-1.,1.]))
    close(loss, 2000)
    close(g, [[1.,-1.]])


@pytest.mark.plan_contract
@pytest.mark.cp4_coupled
def test_resume():
    s = fit(rounds=20)
    snap = t.checkpoint_state(s)
    end = fit(seed=123, rounds=20, resume_state=snap)
    same(snap, s)
    same(end, fit())


@pytest.mark.core_logic
@pytest.mark.cp4_coupled
def test_slow():
    first = fit(rounds=1, slow_tau=.23)
    second = fit(rounds=2, slow_tau=.23)
    close(second["slow_value_logits"], .77*first["slow_value_logits"]+.23*second["value_logits"])
    assert np.linalg.norm(second["slow_value_logits"]-second["value_logits"]) > .01


@pytest.mark.core_logic
@pytest.mark.cp4_coupled
def test_actor():
    s = fit()
    h = s["history"]
    assert np.all(np.diff(h[:, 2]) > 0) and h[0, 2] > 1
    close(h[-1, 2], 2*soft(s["policy_logits"])[:,1].mean())
    assert np.all(h[-1,:2] < h[0,:2])


@pytest.mark.plan_contract
@pytest.mark.cp4_coupled
def test_stream():
    rng = np.random.default_rng(12)
    rng.random((7, 9, 3, 32))
    assert fit(seed=12, rounds=7, horizon=5)["rng_state"] == rng.bit_generator.state


def reference(seed, rounds, horizon):
    # Independent probability-space calculations and explicit action scores.
    rng = np.random.default_rng(seed)
    z = np.linspace(-4,4,41)
    post = .99*soft(12*np.eye(3)[[1,2,0]])+.01/3
    prior, actor = np.zeros((3,3)), np.zeros((3,2))
    reward, fast, slow = np.zeros((3,3,41))
    stats = None
    history = []

    def label(y):
        v = np.sign(y)*np.log1p(abs(y))
        return np.maximum(0, 1-5*abs(z-v.clip(-4,4)[:,None]))

    def decode(x):
        v = soft(x) @ z
        return np.sign(v)*np.expm1(abs(v))

    truth = label(np.array([1.,2.,-1.]))
    for i in range(rounds):
        s = soft(prior)
        f = post/(.99*s+.01/3)
        prior += .6*.5*.99/3*s*(f-(s*f).sum(1,keepdims=True))
        reward += .6/3*(truth-soft(reward))
        trans = .99*soft(prior)+.01/3
        pi = soft(actor)
        v = decode(slow)
        state = np.repeat(np.arange(3), 32)
        path = []
        for j in range(horizon):
            u = rng.random(96)
            nxt = (u >= trans[state,0]).astype(int)+(u >= trans[state,:2].sum(1))
            act = np.arange(2) if j == 0 else (rng.random(96) >= pi[state,0])[:,None]
            path.append((decode(reward)[state,None]+2*act, v[nxt,None]))
            state = nxt
        carry = path[-1][1]
        all_returns = []
        for r, boot in reversed(path):
            carry = r + .99*(.05*boot+.95*carry)
            all_returns.append(np.broadcast_to(carry, (96,2)))
        pct = np.quantile(all_returns, [.05,.95])
        stats = pct if stats is None else stats*.99+.01*pct
        scale = max(1, stats[1]-stats[0])
        q = carry.reshape(3,32,2).mean(1)
        fast += .6/3*(label((pi*q).sum(1))-soft(fast))
        slow = .8*slow+.2*fast
        for k in range(2):
            score = np.eye(2)[k]-pi
            gain = (q[:,k]-v)/scale-.3*np.log(pi[:,k])
            actor += .5/3*score*(pi[:,k]*gain)[:,None]
        history.append([.6*(post*np.log(post/trans)).sum()/3,
                        -(truth*np.log(soft(reward))).sum()/3, 2*soft(actor)[:,1].mean()])
    out = fit(seed=seed, rounds=rounds, horizon=horizon, rate=.6, slow_tau=.2,
              actor_lr=.5, ent_coef=.3)
    for key, expected in zip([*shapes, "history"], [prior,reward,fast,slow,actor,stats,history]):
        close(out[key], expected, atol=1e-11, rtol=1e-9)


@pytest.mark.core_logic
@pytest.mark.cp4_coupled
def test_trajectory():
    reference(33, 9, 3)


@pytest.mark.core_logic
@pytest.mark.cp5_stress
def test_seeds():
    for seed in (0, 67, 105):
        reference(seed, 6, 1+seed%4)
        s = fit(seed=seed, rounds=3)
        same(fit(seed=seed, rounds=11), fit(rounds=8, resume_state=s))


@pytest.mark.core_logic
@pytest.mark.cp5_stress
def test_fuzz():
    rng = np.random.default_rng(14)
    for i in range(18):
        x, y = rng.normal(size=(2, 3, 5))
        check_kl(x, y, rng.uniform(0,.4), .02)
        targets = rng.normal(size=3)
        z = np.arange(-2.,3.)
        _, g = w.twohot_loss_and_grad(x, targets, z)
        fd(x, g, lambda h: w.twohot_loss(h, targets, z))


@pytest.mark.regression
@pytest.mark.cp5_stress
def test_speed():
    x = np.random.default_rng(7).normal(size=(8192,41))
    start = time.perf_counter()
    loss, dp, dq = w.kl_balanced_loss_and_grad(x, -x)
    ce, g = w.twohot_loss_and_grad(x, x[:,0], np.linspace(-4., 4., 41))
    s = fit()
    assert time.perf_counter()-start < 1.
    assert dp.shape == dq.shape == g.shape == x.shape
    assert s["round"] == 40
    n, k = x.shape
    left, right = soft(x), soft(-x)
    p, q = .99*left+.01/k, .99*right+.01/k
    diff = np.log(p/q)
    kl = (p*diff).sum(-1)
    close(loss, .6*np.maximum(kl, 1.).mean())
    rows = [0, n//2, n-1, kl.argmin(), kl.argmax()]
    assert kl.min() < 1 < kl.max()
    for i in rows:
        active = float(kl[i] > 1)/n
        for grad, probs, slope, weight in ((dp, left[i], diff[i]+1, .1),
                                            (dq, right[i], -p[i]/q[i], .5)):
            jac = np.diag(probs) - np.outer(probs, probs)
            close(grad[i], active*weight*.99*(jac @ slope), atol=1e-14)

    z = np.sign(x[:, 0])*np.log1p(abs(x[:, 0]))
    labels = np.maximum(0., 1-abs((z[:, None]+4)*5-np.arange(k)))
    close(ce, -(labels*np.log(left)).sum()/n)
    close(g[rows], (left[rows]-labels[rows])/n, atol=1e-14)


@pytest.mark.regression
@pytest.mark.cp1_contract
def test_legacy_imagine():
    assert hasattr(t, "imagine")
    rewards = np.array([1., 2., -1.])
    v = np.array([3., 4., 5.])
    result = t.imagine(1000*np.eye(3), rewards, v, 3, np.random.default_rng(9))
    states = np.repeat(np.arange(3), 128)
    cdf = (.99*np.eye(3)+.01/3).cumsum(axis=1)
    for draws in np.random.default_rng(9).random((3, 384)):
        last = states
        states = np.array([np.searchsorted(cdf[s], u, side="right") for s, u in zip(last, draws)])
    assert result.shape == (3, 3, 128)
    close(result[-1].ravel(), rewards[last]+.99*(last != 2)*v[states])
