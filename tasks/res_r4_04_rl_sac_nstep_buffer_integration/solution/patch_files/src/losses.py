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


def sac_losses(batch, weights, q1, q2, next_q1, next_q2, next_log_pi,
               log_pi, log_alpha, target_entropy):
    rewards = np.array([x.reward for x in batch])
    discounts = np.array([x.discount * x.mask for x in batch])
    soft = np.minimum(next_q1, next_q2) - np.exp(log_alpha) * next_log_pi
    target = rewards + discounts * soft
    mse = np.mean(weights * ((q1 - target)**2 + (q2 - target)**2))
    temperature = -log_alpha * np.mean(log_pi + target_entropy)
    return target, mse, temperature
