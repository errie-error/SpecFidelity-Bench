"""Scalar reward transforms and categorical predictions."""
import numpy as np


def symlog(x):
    return np.sign(x) * np.log1p(np.abs(x))


def symexp(x):
    return np.sign(x) * np.expm1(np.abs(x))


def bins(count=255, limit=20.):
    if count < 2 or limit <= 0:
        raise ValueError("invalid support")
    return np.linspace(-limit, limit, count)


def two_hot(rewards, support):
    z = np.clip(symlog(rewards), support[0], support[-1])
    right = np.searchsorted(support, z).clip(1, len(support) - 1)
    left = right - 1
    frac = (z - support[left]) / (support[right] - support[left])
    index = np.arange(len(support))
    return ((index == left[..., None]) * (1 - frac[..., None])
            + (index == right[..., None]) * frac[..., None])


def decode(probabilities, support):
    return symexp(probabilities @ support)
