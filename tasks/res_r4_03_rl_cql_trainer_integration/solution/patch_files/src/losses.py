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


def cql_terms(q_data, q_random, q_policy, log_pi, uniform_density, temp=1.):
    scores = np.concatenate((q_random - np.log(uniform_density),
                             q_policy - log_pi), axis=1) / temp
    logs = log_probs(scores)
    partition = np.logaddexp.reduce(scores, axis=1)
    return (temp * partition - q_data).mean(), np.exp(logs)


def cql_dual(log_alpha, diff, target_action_gap, dual_lr=.01,
             min_log_alpha=-5., max_log_alpha=5.):
    alpha_loss = -np.exp(log_alpha) * (diff - target_action_gap)
    updated = np.clip(log_alpha - dual_lr * alpha_loss, min_log_alpha, max_log_alpha)
    return alpha_loss, updated
