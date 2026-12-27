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


def twohot_encode(values, bins=bins()):
    labels = two_hot(np.asarray(values, dtype=float), bins)
    # Remove roundoff from symlog(symexp(bin)) at support points.
    nearest = labels.argmax(axis=-1)
    hit = np.asarray(values) == symexp(bins[nearest])
    return np.where(hit[..., None], nearest[..., None] == np.arange(len(bins)), labels)


def unimix_probs(logits, unimix=0.01):
    logits = np.asarray(logits, dtype=float)
    weights = np.exp(logits - logits.max(axis=-1, keepdims=True))
    probs = weights / weights.sum(axis=-1, keepdims=True)
    return (1 - unimix) * probs + unimix / probs.shape[-1]


def twohot_decode(logits, bins=bins()):
    return decode(unimix_probs(logits, 0.), bins)


def kl_balanced_loss(post_logits, prior_logits, free_nats=1., dyn_weight=.5,
                     rep_weight=.1, unimix=.01):
    post = unimix_probs(post_logits, unimix)
    prior = unimix_probs(prior_logits, unimix)
    # Stop-gradient changes derivatives only. Both branches share this value.
    if unimix == 0:
        from .losses import log_probs
        ratio = log_probs(np.asarray(post_logits, float)) - log_probs(np.asarray(prior_logits, float))
    else:
        ratio = np.log(post) - np.log(prior)
    kl = (post * ratio).sum(axis=-1)
    return (dyn_weight + rep_weight) * np.maximum(free_nats, kl).mean()


def twohot_loss(logits, values, support):
    from .losses import log_probs
    labels = twohot_encode(values, support)
    return -(labels * log_probs(logits)).sum(axis=-1).mean()
