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


def conservative_loss(q, actions):
    return behavior_cloning(q, actions)


def expectile_loss(diff=None, tau=.7, *, residual=None):
    if diff is None:
        diff = residual
    return np.mean(np.abs(tau - (diff < 0).astype(float)) * diff**2)


def awr_actor_weights(q_vals, v_vals, beta=3., max_weight=100.):
    exponent = beta * (q_vals - v_vals)
    return np.minimum(np.exp(np.minimum(exponent, np.log(max_weight))), max_weight)


def polyak_update(target, online, rate=.005):
    return target + rate * (online - target)


def iql_step_losses(q_target, v, q_pred, rewards, next_v, dones, log_probs,
                    gamma=.99, tau=.7, beta=3., max_weight=100., rate=.005):
    weights = awr_actor_weights(q_target, v, beta, max_weight)
    bellman = rewards + gamma * (1 - dones) * next_v
    return (expectile_loss(q_target - v, tau),
            np.mean((q_pred - bellman)**2),
            -np.mean(weights * log_probs),
            polyak_update(q_target, q_pred, rate))
