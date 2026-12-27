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


def mla_attention(q_nope, q_pe, c_kv, k_pe, w_uk, w_uv, cache, layer=0, absorbed=False):
    start = cache.seen.get(layer, 0)
    positions = start + np.arange(c_kv.shape[1])
    query = rope(q_pe, positions)
    rotated_key = rope(k_pe, positions).astype(k_pe.dtype, copy=False)
    latent, positional = cache.append(layer, c_kv, rotated_key)
    # Promote only the working arrays after storing the compressed inputs.
    q_nope, w_uk, w_uv, latent, positional = (
        np.asarray(x, dtype=np.float64) for x in (q_nope, w_uk, w_uv, latent, positional)
    )
    position_scores = query @ positional[:, None].swapaxes(-1, -2)
    scale = np.sqrt(q_nope.shape[-1] + q_pe.shape[-1])
    if absorbed:
        projected = q_nope @ w_uk.swapaxes(-1, -2)
        return absorbed_context(projected, latent, position_scores, scale) @ w_uv

    shared = latent[:, None]
    keys = shared @ w_uk
    scores = (q_nope @ keys.swapaxes(-1, -2) + position_scores) / scale
    weights = softmax(np.where(causal_mask(*scores.shape[-2:]), scores, -np.inf))
    return weights @ (shared @ w_uv)
