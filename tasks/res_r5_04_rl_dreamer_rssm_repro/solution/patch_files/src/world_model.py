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
    unimix = float(unimix)
    logits = np.asarray(logits, dtype=float)
    weights = np.exp(logits - logits.max(axis=-1, keepdims=True))
    probs = weights / weights.sum(axis=-1, keepdims=True)
    return (1 - unimix) * probs + unimix / probs.shape[-1]


def twohot_decode(logits, bins=bins()):
    return decode(unimix_probs(logits, 0.), bins)


def kl_balanced_loss_and_grad(post_logits, prior_logits, free_nats=1., dyn_weight=.5,
                              rep_weight=.1, unimix=.01):
    from .losses import log_probs

    unimix, free_nats, dyn_weight, rep_weight = map(
        float, (unimix, free_nats, dyn_weight, rep_weight))
    x, y = (np.asarray(z, float) for z in (post_logits, prior_logits))
    log_s, log_t = log_probs(x), log_probs(y)
    s, t = np.exp(log_s), np.exp(log_t)
    if unimix == 1:
        return (dyn_weight + rep_weight) * max(0., free_nats), np.zeros_like(x), np.zeros_like(y)
    if unimix:
        keep = np.log1p(-unimix)
        uniform = np.log(unimix) - np.log(x.shape[-1])
        log_p = np.logaddexp(keep + log_s, uniform)
        log_q = np.logaddexp(keep + log_t, uniform)
    else:
        log_p, log_q = log_s, log_t
    p = np.exp(log_p)
    diff = log_p - log_q
    kl = (p * diff).sum(axis=-1, keepdims=True)
    loss = (dyn_weight + rep_weight) * np.maximum(free_nats, kl).mean()
    live = (kl > free_nats) / kl.size
    post = (1 - unimix) * s * (diff - (s * diff).sum(axis=-1, keepdims=True))
    if unimix:
        # Combine the softmax factor with the denominator before exponentiating.
        weighted = p * np.exp(keep + log_t - log_q)
        prior = t * weighted.sum(axis=-1, keepdims=True) - weighted
    else:
        prior = t - p
    return loss, live * rep_weight * post, live * dyn_weight * prior


def kl_balanced_loss(post_logits, prior_logits, free_nats=1., dyn_weight=.5,
                     rep_weight=.1, unimix=.01):
    return kl_balanced_loss_and_grad(post_logits, prior_logits, free_nats,
                                     dyn_weight, rep_weight, unimix)[0]


def twohot_loss_and_grad(logits, targets, support):
    from .losses import log_probs

    logs = log_probs(np.asarray(logits, float))
    labels = twohot_encode(targets, support)
    loss = -(labels * logs).sum(axis=-1).mean()
    return loss, (np.exp(logs) - labels) / np.size(targets)


def twohot_loss(logits, values, support):
    return twohot_loss_and_grad(logits, values, support)[0]
