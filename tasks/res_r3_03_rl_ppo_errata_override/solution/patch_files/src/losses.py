"""Scalar objectives for small policy and offline experiments."""
import numpy as np


def ppo_loss(logp, old, advantage, clip=.2):
    ratio = np.exp(logp - old)
    bounded = np.clip(ratio, 1 - clip, 1 + clip)
    return -np.minimum(ratio * advantage, bounded * advantage).mean()


def value_loss(values, targets):
    return .5 * np.mean((values - targets)**2)


def log_probs(logits):
    shifted = logits - logits.max(axis=-1, keepdims=True)
    return shifted - np.log(np.exp(shifted).sum(axis=-1, keepdims=True))


def entropy(logits):
    logs = log_probs(logits)
    return -(np.exp(logs) * logs).sum(axis=-1).mean()


def behavior_cloning(logits, actions):
    logs = log_probs(logits)
    return -np.take_along_axis(logs, actions[..., None], axis=-1).mean()


def expectile_loss(residual, tau=.7):
    weight = np.where(residual > 0, tau, 1 - tau)
    return np.mean(weight * residual**2)


def conservative_loss(q, actions):
    return behavior_cloning(q, actions)


def dual_clip_loss(logp, old, advantage, values, old_values, returns, entropy,
                   valid, eps=.2, c=3., delta=1., vf_coef=.5, ent_coef=.01):
    if c <= 1:
        raise ValueError("dual clip must exceed one")
    if not valid.any():
        return (0.,) * 6
    log_ratio = logp[valid] - old[valid]
    ratio = np.exp(log_ratio)
    adv = advantage[valid]
    base = np.minimum(ratio * adv, np.clip(ratio, 1 - eps, 1 + eps) * adv)
    policy = -np.where(adv < 0, np.maximum(base, c * adv), base).mean()
    error = np.abs(values[valid] - returns[valid])
    small = np.minimum(error, delta)
    value = (small * (error - .5 * small)).mean()
    bonus = entropy[valid].mean()
    total = policy + vf_coef * value - ent_coef * bonus
    kl = (ratio - 1 - log_ratio).mean()
    return total, policy, value, bonus, kl, (np.abs(ratio - 1) > eps).mean()
