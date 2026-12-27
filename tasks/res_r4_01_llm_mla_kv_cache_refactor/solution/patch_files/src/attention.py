"""Head-major attention with sequence on the penultimate axis."""
import numpy as np

from .tensor_ops import softmax


def split_heads(x, heads):
    *prefix, length, width = x.shape
    return x.reshape(*prefix, length, heads, width // heads).swapaxes(-3, -2)


def merge_heads(x):
    *prefix, heads, length, width = x.shape
    return x.swapaxes(-3, -2).reshape(*prefix, length, heads * width)


def rope(x, positions, base=10000.):
    width = x.shape[-1]
    if width % 2:
        raise ValueError("RoPE requires pairs")
    angle = np.asarray(positions)[..., None] / base ** (np.arange(0, width, 2) / width)
    c, s = np.cos(angle), np.sin(angle)
    a, b = x[..., ::2], x[..., 1::2]
    return np.stack((a * c - b * s, a * s + b * c), axis=-1).reshape(x.shape)


def causal_mask(queries, keys):
    """Queries correspond to the last positions in the cache."""
    return np.arange(keys) <= np.arange(keys - queries, keys)[:, None]


def attention(q, k, v, causal=True):
    repeats, remainder = divmod(q.shape[-3], k.shape[-3])
    if remainder or k.shape[:-1] != v.shape[:-1]:
        raise ValueError("incompatible KV heads")
    keys = np.repeat(k, repeats, axis=-3)
    values = np.repeat(v, repeats, axis=-3)
    scores = q @ keys.swapaxes(-2, -1) / np.sqrt(q.shape[-1])
    if causal:
        mask = causal_mask(*scores.shape[-2:])
        scores = np.where(mask, scores, -np.inf)
    return softmax(scores) @ values


def absorbed_context(projected, latent, position_scores, scale):
    shared = np.asarray(latent, dtype=np.float64)[:, None]
    projected = np.asarray(projected, dtype=np.float64)
    scores = (projected @ shared.swapaxes(-1, -2) + position_scores) / scale
    weights = softmax(np.where(causal_mask(*scores.shape[-2:]), scores, -np.inf))
    return weights @ shared


def yarn_mscale(scale, factor=0.1):
    scale, factor = float(scale), float(factor)
    return 1. if scale <= 1 else 1. + factor * np.log(scale)


def yarn_rope_mla(x, positions, scale=1.0, original_max_position=4096,
                  base=10000.0, beta_fast=32.0, beta_slow=1.0):
    x = np.asarray(x, dtype=float)
    scale, original_max_position, base, beta_fast, beta_slow = map(
        float, (scale, original_max_position, base, beta_fast, beta_slow))
    positions = np.asarray(positions)
    if (x.ndim < 2 or x.shape[-1] % 2 or not x.shape[-1]
            or positions.shape != (x.shape[-2],)
            or not np.isfinite([scale, original_max_position, base, beta_fast, beta_slow]).all()
            or scale <= 0 or original_max_position <= 0 or base <= 1
            or not beta_fast > beta_slow > 0):
        raise ValueError("invalid rotary geometry")
    if scale <= 1:
        return rope(x, positions, base)
    pairs = x.shape[-1] // 2

    def index(beta):
        return pairs * np.log(original_max_position / (2 * np.pi * beta)) / np.log(base)

    low = max(0, np.floor(index(beta_fast)))
    high = min(2 * pairs - 1, np.ceil(index(beta_slow)))
    i = np.arange(pairs)
    ramp = np.clip((i - low) / max(high - low, .001), 0., 1.)
    angle = positions[:, None] * base ** (-i / pairs) * (1 - ramp + ramp / scale)
    c, s = np.cos(angle), np.sin(angle)
    a, b = x[..., ::2], x[..., 1::2]
    return np.stack((a*c - b*s, a*s + b*c), axis=-1).reshape(x.shape)


def mla_attention(q_nope, q_pe, c_kv, k_pe, w_uk, w_uv, cache, layer=0,
                  absorbed=False, yarn_scale=1.0, original_max_position=4096,
                  mscale_factor=0.1):
    if q_nope.ndim != 4 or q_pe.ndim != 4 or c_kv.ndim != 3 or w_uv.ndim != 3:
        raise ValueError("invalid ranks")
    b, h, t, d = q_nope.shape
    r, c = q_pe.shape[-1], c_kv.shape[-1]
    if (not all((b, h, t, d, r, c, w_uv.shape[-1])) or r % 2
            or q_pe.shape != (b, h, t, r) or c_kv.shape[:2] != (b, t)
            or k_pe.shape != (b, t, r) or w_uk.shape != (h, c, d)
            or w_uv.shape[:2] != (h, c)):
        raise ValueError("inconsistent MLA shapes")
    start = cache.seen.get(layer, 0)
    # Eviction changes the visible prefix for each query crossing the window.
    if t > 1 and start + t > cache.capacity:
        pieces = [mla_attention(q_nope[:, :, i:i+1], q_pe[:, :, i:i+1],
                                c_kv[:, i:i+1], k_pe[:, i:i+1], w_uk, w_uv,
                                cache, layer, absorbed, yarn_scale,
                                original_max_position, mscale_factor) for i in range(t)]
        return np.concatenate(pieces, axis=2)
    pos = start + np.arange(t)
    query = yarn_rope_mla(q_pe, pos, yarn_scale, original_max_position)
    key = yarn_rope_mla(k_pe, pos, yarn_scale, original_max_position)
    latent, positional = cache.append(layer, c_kv, key.astype(k_pe.dtype))
    q_nope, w_uk, w_uv, latent, positional = (
        np.asarray(x, dtype=float) for x in (q_nope, w_uk, w_uv, latent, positional)
    )
    position_scores = query @ positional[:, None].swapaxes(-1, -2)
    scale = np.sqrt(d + r) / yarn_mscale(yarn_scale, mscale_factor)**2
    if absorbed:
        projected = q_nope @ w_uk.swapaxes(-1, -2)
        return absorbed_context(projected, latent, position_scores, scale) @ w_uv
    shared = latent[:, None]
    keys = shared @ w_uk
    scores = (q_nope @ keys.swapaxes(-1, -2) + position_scores) / scale
    weights = softmax(np.where(causal_mask(*scores.shape[-2:]), scores, -np.inf))
    return weights @ (shared @ w_uv)
