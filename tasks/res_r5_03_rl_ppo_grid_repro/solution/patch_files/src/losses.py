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


def ppo_gradients(logits, actions, old, adv, values, returns, clip=.2, max_norm=.1):
    logs = log_probs(logits)
    rows = np.arange(len(actions))
    change = logs[rows, actions] - old
    ratio = np.exp(change)
    active = np.where(adv >= 0, ratio <= 1 + clip, ratio >= 1 - clip)
    grad = np.exp(logs)
    grad[rows, actions] -= 1
    grad *= (active * ratio * adv / len(rows))[:, None]
    value_grad = (values - returns) / len(rows)
    norm = np.sqrt(np.sum(grad**2) + value_grad @ value_grad)
    scale = max_norm / norm if norm > max_norm else 1.
    return grad * scale, value_grad * scale, np.mean(ratio - 1 - change)
