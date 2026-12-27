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
