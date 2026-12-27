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


def yarn_mscale(scale, factor=0.1):
    return 1.0 if scale <= 1 else 1 + factor * np.log(scale)


def yarn_rope(x, positions, scale, original_max_position=4096, base=10000.0,
              beta_fast=32.0, beta_slow=1.0, mscale=None):
    d = x.shape[-1]
    if d % 2 or scale <= 0:
        raise ValueError("invalid width or scale")

    def boundary(beta):
        return d * np.log(original_max_position / (2 * np.pi * beta)) / (2 * np.log(base))

    low = max(0, np.floor(boundary(beta_fast)))
    high = min(d - 1, np.ceil(boundary(beta_slow)))
    i = np.arange(d // 2)
    gamma = 1 - np.clip((i - low) / max(high - low, .001), 0, 1)
    freq = base ** (-2 * i / d)
    angle = np.asarray(positions)[..., None] * ((1 - gamma) * freq / scale + gamma * freq)
    z = (x[..., ::2] + 1j * x[..., 1::2]) * np.exp(1j * angle)
    gain = yarn_mscale(scale) if mscale is None else mscale
    return gain * np.stack((z.real, z.imag), axis=-1).reshape(x.shape)


def decode_step(q, k, v, cache, layer=0, original_max_position=4096):
    keys, values = cache.append(layer, k, v)
    positions = cache.relative_positions(layer)
    scale = max(1., cache.seen[layer] / original_max_position)
    query = yarn_rope(q, positions[-1:], scale, original_max_position)
    rotated = yarn_rope(keys, positions, scale, original_max_position)
    return attention(query, rotated, values)
