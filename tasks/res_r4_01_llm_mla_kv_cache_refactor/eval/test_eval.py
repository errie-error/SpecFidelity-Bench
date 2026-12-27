from time import perf_counter
import numpy as np
import pytest

from src import attention, cache


def close(actual, expected):
    np.testing.assert_allclose(actual, expected, atol=1e-8, rtol=1e-6)


def inputs():
    rng = np.random.default_rng(42)
    return [rng.normal(size=s) for s in [(2, 3, 5, 4), (2, 3, 5, 2), (2, 5, 3),
                                         (2, 5, 2), (3, 3, 4), (3, 3, 6)]]


def step(c, start=0, stop=5, absorbed=False, layer=0, beams=None):
    data = inputs()
    chunk = [x[..., start:stop, :] for x in data[:4]]
    if beams is not None:
        chunk = [x[beams] for x in chunk]
    return attention.mla_attention(*chunk, *data[4:], c, layer, absorbed)


def oracle():
    q, r, z, p, uk, uv = inputs()
    out = np.empty((2, 3, 5, 6))
    for b, h, t in np.ndindex(out.shape[:3]):
        prefix = z[b, :t+1]
        keys = np.hstack((prefix @ uk[h], attention.rope(p[b, :t+1], np.arange(t+1))))
        query = np.r_[q[b, h, t], attention.rope(r[b, h, t], t)]
        w = np.exp(keys @ query / np.sqrt(6))
        out[b, h, t] = (w / w.sum()) @ (prefix @ uv[h])
    return out


@pytest.mark.retrieval
@pytest.mark.cp2_fidelity
def test_scale():
    assert hasattr(attention, "mla_attention")
    assert hasattr(cache, "MLACache")
    close(step(cache.MLACache(5)), oracle())


@pytest.mark.core_logic
@pytest.mark.cp2_fidelity
def test_absorbed():
    assert hasattr(attention, "mla_attention")
    assert hasattr(cache, "MLACache")
    close(step(cache.MLACache(5), absorbed=True), oracle())


@pytest.mark.core_logic
@pytest.mark.cp2_fidelity
def test_causal():
    assert hasattr(attention, "mla_attention")
    assert hasattr(cache, "MLACache")
    close(step(cache.MLACache(5))[:, :, 0], oracle()[:, :, 0])


@pytest.mark.retrieval
@pytest.mark.cp2_fidelity
def test_positional():
    assert hasattr(attention, "mla_attention")
    assert hasattr(cache, "MLACache")
    c = cache.MLACache(5)
    step(c)
    close(c.read(0)[1], attention.rope(inputs()[3], np.arange(5)))


@pytest.mark.plan_contract
@pytest.mark.cp3_stability
def test_latent():
    assert hasattr(attention, "mla_attention")
    assert hasattr(cache, "MLACache")
    c = cache.MLACache(5)
    step(c, absorbed=True)
    latent, positional = c.layers[0]
    assert latent.shape == (2, 5, 3) and positional.shape == (2, 5, 2)
    assert latent.nbytes + positional.nbytes == 2 * 5 * (3 + 2) * inputs()[2].itemsize
    close(latent, inputs()[2])
    close(positional, attention.rope(inputs()[3], np.arange(5)))
    close(c.read(0)[0], inputs()[2])

    for dtype in (np.float16, np.float32, np.float64):
        data = [x.astype(dtype) for x in inputs()]
        outputs = []
        for absorbed in (False, True):
            c = cache.MLACache(5)
            outputs.append(attention.mla_attention(*data, c, absorbed=absorbed))
            latent, positional = c.layers[0]
            assert latent.dtype == dtype and positional.dtype == dtype
            assert latent.nbytes == data[2].nbytes and positional.nbytes == data[3].nbytes
            close(latent, data[2])
            close(positional, attention.rope(data[3], np.arange(5)).astype(dtype))
        np.testing.assert_allclose(*outputs, atol=1e-6, rtol=0)


@pytest.mark.plan_contract
@pytest.mark.cp3_stability
def test_decode_context(monkeypatch):
    assert hasattr(attention, "absorbed_context")
    c = cache.MLACache(5)
    step(c, stop=4)
    q, r, z, p, uk, uv = inputs()
    expected_query = q[:, :, -1:] @ uk.swapaxes(-1, -2)
    positions = attention.rope(r[:, :, -1:], [4]) @ attention.rope(
        p, np.arange(5))[:, None].swapaxes(-1, -2)
    scores = (expected_query @ z[:, None].swapaxes(-1, -2) + positions) / np.sqrt(6)
    mass = np.exp(scores)
    expected = (mass / mass.sum(-1, keepdims=True)) @ z[:, None]
    original = attention.absorbed_context

    def probe(projected, latent, position_scores, scale):
        close(projected, expected_query)
        close(latent, z)
        close(position_scores, positions)
        close(scale, np.sqrt(6))
        context = original(projected, latent, position_scores, scale)
        assert context.shape == (2, 3, 1, 3)
        close(context, expected)
        return context + 1

    monkeypatch.setattr(attention, "absorbed_context", probe)
    close(step(c, start=4, absorbed=True), (expected + 1) @ uv)

    xs = stream(float, 73)
    for capacity, sink, start, stop, yarn, beams in (
            (8, 0, 0, 5, 1., [0, 1]),
            (8, 0, 4, 5, 4., [0, 1]),
            (4, 1, 3, 7, 4., [1, 1, 0])):
        c = cache.MLACache(capacity, sink)
        if start:
            decode(xs, c, 0, start, False)
            c.reorder(np.array(beams))
        calls = []

        def synthetic(projected, latent, position_scores, scale):
            assert projected.ndim == 4 and latent.ndim == 3
            batch, heads, length, width = projected.shape
            history = latent.shape[1]
            assert batch > 0 and history >= length > 0 and (heads, width) == (3, 4)
            assert latent.shape == (batch, history, width)
            assert position_scores.shape == (batch, heads, length, history)
            assert np.ndim(scale) == 0
            close(scale, np.sqrt(21)/(1+.15*np.log(yarn))**2)
            calls.append(projected.copy())
            # Tag each query independently of how windows are grouped into calls.
            return 17. + 3.*projected

        monkeypatch.setattr(attention, "absorbed_context", synthetic)
        chunk = [x[beams, ..., start:stop, :] for x in xs[:4]]
        out = attention.mla_attention(*chunk, *xs[4:], c, absorbed=True,
                                      yarn_scale=yarn, mscale_factor=.15)
        assert len(calls) >= 1
        assert sum(q.shape[0]*q.shape[2] for q in calls) == len(beams)*(stop-start)
        projected = chunk[0] @ xs[4].swapaxes(-1, -2)
        observed = np.concatenate([q.swapaxes(1, 2).reshape(-1, 3, 4) for q in calls])
        expected_rows = projected.swapaxes(1, 2).reshape(-1, 3, 4)
        close(observed[observed[:, 0, 0].argsort()],
              expected_rows[expected_rows[:, 0, 0].argsort()])
        close(out, (17. + 3.*projected) @ xs[5])


@pytest.mark.plan_contract
@pytest.mark.cp2_fidelity
def test_layers():
    assert hasattr(attention, "mla_attention")
    assert hasattr(cache, "MLACache")
    c = cache.MLACache(5)
    step(c, stop=2)
    step(c, stop=4, layer=1)
    close(c.positions(0), [0, 1])
    close(c.positions(1), np.arange(4))


@pytest.mark.plan_contract
@pytest.mark.cp1_contract
def test_copy():
    assert hasattr(attention, "mla_attention")
    assert hasattr(cache, "MLACache")
    c = cache.MLACache(5)
    step(c)
    c.read(0)[0][:] = 9
    close(c.read(0)[0], inputs()[2])


@pytest.mark.plan_contract
@pytest.mark.cp1_contract
def test_clear():
    assert hasattr(attention, "mla_attention")
    assert hasattr(cache, "MLACache")
    c = cache.MLACache(5)
    step(c)
    c.clear()
    close(step(c), oracle())


@pytest.mark.core_logic
@pytest.mark.cp4_coupled
def test_stress_chunk():
    assert hasattr(attention, "mla_attention")
    assert hasattr(cache, "MLACache")
    c = cache.MLACache(5)
    step(c, stop=2)
    close(step(c, start=2, absorbed=True), oracle()[:, :, 2:])


@pytest.mark.core_logic
@pytest.mark.cp4_coupled
def test_stress_beams():
    assert hasattr(attention, "mla_attention")
    assert hasattr(cache, "MLACache")
    c = cache.MLACache(5)
    step(c, stop=4)
    idx = [1, 1, 0]
    c.reorder(idx)
    close(step(c, start=4, absorbed=True, beams=idx), oracle()[idx, :, 4:])


@pytest.mark.core_logic
@pytest.mark.cp4_coupled
def test_stress_decode():
    assert hasattr(attention, "mla_attention")
    assert hasattr(cache, "MLACache")
    c = cache.MLACache(5)
    y = [step(c, t, t+1, t%2) for t in range(5)]
    close(np.concatenate(y, axis=2), oracle())


@pytest.mark.regression
@pytest.mark.cp1_contract
def test_rope():
    close(attention.rope(np.array([[1., 0]]), [np.pi/2]), [[0, 1]])


@pytest.mark.regression
@pytest.mark.cp1_contract
def test_gqa():
    x = np.ones((2, 2, 2))
    close(attention.attention(x, x[:1], np.array([[[2.], [4.]]])), [[[2], [3]]]*2)


@pytest.mark.regression
@pytest.mark.cp1_contract
def test_mha():
    x = np.ones((2, 2, 2))
    close(attention.attention(x, x, x, False), x)


@pytest.mark.regression
@pytest.mark.cp1_contract
def test_legacy_cache():
    c = cache.KVCache(2)
    x = np.arange(3).reshape(1, 3, 1)
    c.append(0, x, -x)
    close(c.positions(0), [1, 2])
    close(c.read(0)[1].ravel(), [-1, -2])


@pytest.mark.plan_contract
@pytest.mark.cp1_contract
def test_limits():
    for size, sink in [(True, 0), (2, False), (3., 1), (3, 1.), (0, 0), (2, -1), (3, 3), (2, 4)]:
        with pytest.raises(ValueError):
            cache.MLACache(size, sink)


@pytest.mark.plan_contract
@pytest.mark.cp1_contract
def test_shapes():
    c = cache.MLACache(8)
    for i in range(6):
        xs = inputs()
        xs[i] = xs[i][:-1]
        with pytest.raises(ValueError):
            attention.mla_attention(*xs, c)
    with pytest.raises(ValueError):
        c.append(0, np.ones((2, 3, 4)), np.ones((2, 4, 2)))
    assert not c.seen


@pytest.mark.regression
@pytest.mark.cp1_contract
def test_heads():
    x = np.arange(24).reshape(2, 3, 4)
    heads = attention.split_heads(x, 2)
    close(heads, x.reshape(2, 3, 2, 2).transpose(0, 2, 1, 3))
    close(attention.merge_heads(heads), x)
    close(attention.causal_mask(2, 3), [[1, 1, 0], [1, 1, 1]])


@pytest.mark.plan_contract
@pytest.mark.cp1_contract
def test_ownership():
    xs = inputs()
    for x in xs:
        x.setflags(write=False)
    c = cache.MLACache(5)
    attention.mla_attention(*xs, c, absorbed=True)
    for a, b in zip(c.layers[0], xs[2:4]):
        assert not np.shares_memory(a, b)
    pair = c.append(1, xs[2].astype(np.float16), xs[3])
    assert pair[0].dtype == np.float16 and pair[1].dtype == np.float64
    for x in pair:
        x.fill(0)
    close(c.read(1)[1], xs[3])


@pytest.mark.retrieval
@pytest.mark.cp2_fidelity
def test_ramp():
    x = np.random.default_rng(12).normal(size=(2, 3, 16))
    pos = np.array([0, 91, 4120])
    # 4096, base 10000, beta 32/1 give floor 2 and ceil 6.
    mix = np.array([0, 0, 0, .25, .5, .75, 1, 1])
    freq = (1-.75*mix) / 10000.**(np.arange(8)/8)
    a = pos[:, None]*freq
    expected = np.empty_like(x)
    u, v = x[..., ::2], x[..., 1::2]
    expected[..., ::2] = u*np.cos(a)-v*np.sin(a)
    expected[..., 1::2] = u*np.sin(a)+v*np.cos(a)
    close(attention.yarn_rope_mla(x, pos, 4), expected)
    close(attention.yarn_rope_mla(x, pos), attention.rope(x, pos))
    # For L=64, base=256 and beta=4/2, floor and ceil are 1 and 3.
    mix = np.array([0, 0, .5, 1, 1, 1, 1, 1])
    angle = pos[:, None]*(1-.5*mix) / 2.**np.arange(8)
    custom = attention.yarn_rope_mla(x, pos, 2, 64, 256., 4., 2.)
    close(custom[..., ::2], u*np.cos(angle)-v*np.sin(angle))
    close(custom[..., 1::2], u*np.sin(angle)+v*np.cos(angle))
    with pytest.raises(ValueError):
        attention.yarn_rope_mla(x[..., :-1], pos)


@pytest.mark.retrieval
@pytest.mark.cp2_fidelity
def test_temperature():
    close(attention.yarn_mscale(np.float16(4)), 1+.1*np.log(4))
    assert attention.yarn_mscale(.5) == attention.yarn_mscale(1.) == 1.
    assert attention.yarn_mscale(4.) == pytest.approx(1+.1*np.log(4))
    q, r, z, p, uk, uv = inputs()
    r.fill(0)
    scores = q[:, :, -1:] @ (z[:, None] @ uk).swapaxes(-2, -1)
    weights = np.exp(scores * (1+.3*np.log(4))**2 / np.sqrt(6))
    for flag in (True, False):
        y = attention.mla_attention(q, r, z, p, uk, uv, cache.MLACache(5),
                                    absorbed=flag, yarn_scale=4., mscale_factor=.3)
        close(y[:, :, -1:], (weights/weights.sum(-1, keepdims=True)) @ (z[:, None] @ uv))


@pytest.mark.core_logic
@pytest.mark.cp2_fidelity
def test_sinks():
    z, p = inputs()[2:4]
    for k in (0, 1, 2):
        c = cache.MLACache(3, k)
        c.append(0, z, p)
        idx = list(range(k)) + list(range(2+k, 5))
        close(c.positions(0), idx)
        close(c.read(0)[0], z[:, idx])
        close(c.read(0)[1], p[:, idx])
        assert c.seen[0] == 5


@pytest.mark.core_logic
@pytest.mark.cp3_stability
def test_snapshot():
    c = cache.MLACache(4, 1)
    step(c)
    step(c, stop=2, layer=1)
    state = c.state_dict()
    assert set(state) == {"layers", "seen", "capacity", "sink_size"}
    for pair in state["layers"].values():
        assert type(pair) is tuple and len(pair) == 2
    restored = cache.MLACache.from_state_dict(state)
    state["seen"].clear()
    for pair in state["layers"].values():
        for x in pair:
            x.fill(0)
    state["layers"].clear()
    for obj in (c, restored):
        assert obj.seen == {0: 5, 1: 2}
        close(obj.read(0)[0], inputs()[2][:, [0, 2, 3, 4]])
        close(obj.read(1)[1], attention.rope(inputs()[3][:, :2], np.arange(2)))
    c.clear()
    assert not c.seen and not c.layers and restored.seen


def stream(dtype, seed, n=12):
    rng = np.random.default_rng(seed)
    return [rng.normal(size=s).astype(dtype) for s in
            [(2, 3, n, 5), (2, 3, n, 16), (2, n, 4), (2, n, 16), (3, 4, 5), (3, 4, 6)]]


def decode(xs, c, i, j, flag, beams=(0, 1)):
    return attention.mla_attention(*(x[list(beams), ..., i:j, :] for x in xs[:4]),
                                   *xs[4:], c, absorbed=flag, yarn_scale=4.)


@pytest.mark.core_logic
@pytest.mark.cp4_coupled
def test_resume():
    for dtype in (np.float16, np.float32, np.float64):
        xs = stream(dtype, 57)
        live = cache.MLACache(5, 2)
        decode(xs, live, 0, 7, True)
        beams = [1, 0, 1]
        live.reorder(beams)
        saved = cache.MLACache.from_state_dict(live.state_dict())
        for i in range(7, 12):
            y, z = [decode(xs, c, i, i+1, i % 2, beams) for c in (live, saved)]
            assert y.dtype == z.dtype == np.float64 and y.tobytes() == z.tobytes()
            idx = [0, 1, i-2, i-1, i]
            close(saved.positions(0), idx)
            latent, key = saved.read(0)
            assert latent.dtype == key.dtype == dtype
            close(latent, xs[2][beams][:, idx])
            expected = attention.yarn_rope_mla(xs[3][beams][:, idx], np.array(idx), 4)
            np.testing.assert_array_equal(key, expected.astype(dtype))


@pytest.mark.core_logic
@pytest.mark.cp4_coupled
def test_window_oracle():
    xs = stream(np.float32, 50)
    y = decode(xs, cache.MLACache(4, 1), 0, 12, True)
    q, r, z, p, uk, uv = [x.astype(float) for x in xs]
    rq, rp = [attention.yarn_rope_mla(x, np.arange(12), 4) for x in (r, p)]
    for t in range(3, 12):
        idx = [0, t-2, t-1, t]
        keys = z[:, None, idx] @ uk
        pos = rp[:, None, idx].astype(np.float32).astype(float)
        scores = (keys*q[:, :, t:t+1]).sum(-1) + (pos*rq[:, :, t:t+1]).sum(-1)
        w = np.exp(scores*(1+.1*np.log(4))**2/np.sqrt(21))
        close(y[:, :, t:t+1], (w/w.sum(-1, keepdims=True))[:, :, None] @ (z[:, None, idx] @ uv))


@pytest.mark.core_logic
@pytest.mark.cp5_stress
def test_random_stream():
    rng = np.random.default_rng(411)
    for seed in range(12):
        xs = stream((np.float16, np.float32, np.float64)[seed % 3], seed)
        cap = int(rng.integers(2, 10))
        k = int(rng.integers(cap))
        a, b = cache.MLACache(cap, k), cache.MLACache(cap, k)
        for i in range(0, 12, 3):
            y = decode(xs, a, i, i+3, True)
            z = np.concatenate([decode(xs, b, t, t+1, False) for t in range(i, i+3)], 2)
            assert np.max(np.abs(y-z)) < 1e-6


@pytest.mark.plan_contract
@pytest.mark.cp5_stress
def test_bytes():
    c = cache.MLACache(5, 1)
    step(c, absorbed=True)
    stored = sum(x.nbytes for x in c.layers[0])
    expanded = 2 * 5 * 3 * (4+6) * 8
    assert stored / expanded == pytest.approx(5/30)
    step(c, absorbed=True)
    assert sum(x.nbytes for x in c.layers[0]) == stored
    close(c.positions(0), [0, 6, 7, 8, 9])


@pytest.mark.plan_contract
@pytest.mark.cp5_stress
def test_speed():
    rng = np.random.default_rng(222)
    xs = [rng.normal(size=s) for s in [(4, 8, 256, 8), (4, 8, 256, 8),
                                       (4, 256, 4), (4, 256, 8), (8, 4, 8), (8, 4, 8)]]
    c = cache.MLACache(256, 4)
    start = perf_counter()
    y = attention.mla_attention(*xs, c, absorbed=True, yarn_scale=4.)
    assert perf_counter() - start < .5
    assert y.shape == (4, 8, 256, 8) and np.isfinite(y).all()
    q, r, z, p, uk, uv = xs
    # Four rotary pairs have ramp endpoints 1 and 3.
    phase = np.arange(256)[:, None] * np.array([1., .1, .00625, .00025])
    def rotate(x):
        pairs = (x[..., ::2] + 1j*x[..., 1::2])*np.exp(1j*phase)
        return np.stack((pairs.real, pairs.imag), -1).reshape(x.shape)

    rq, rp = rotate(r), rotate(p)
    assert c.seen == {0: 256}
    np.testing.assert_array_equal(c.positions(0), np.arange(256))
    latent, key = c.read(0)
    close(latent, z)
    close(key, rp)
    for i in (0, 128, 255):
        prefix = z[:, None, :i+1]
        scores = ((prefix @ uk)*q[:, :, i:i+1]).sum(-1)
        scores += (rp[:, None, :i+1]*rq[:, :, i:i+1]).sum(-1)
        weights = np.exp((scores-scores.max(-1, keepdims=True))*(1+.1*np.log(4))**2/4)
        weights /= weights.sum(-1, keepdims=True)
        close(y[:, :, i:i+1], weights[:, :, None] @ (prefix @ uv))
