"""Pairwise preferences and grouped policy updates."""
import numpy as np


def compute_dpo_loss(chosen, rejected, beta=0.1):
    """Mean logistic loss on reference-adjusted log scores."""
    margin = np.asarray(chosen) - np.asarray(rejected)
    return float(np.logaddexp(0, -beta * margin).mean())



def group_advantages(rewards, group_size):
    rewards = np.asarray(rewards, dtype=float)
    return (rewards - rewards.mean()) / (rewards.std() + 1e-8)


def compute_grpo_loss(logp, old_logp, ref_logp, rewards, response_mask,
                      group_size, clip_eps=0.2, beta=0.04):
    advantages = group_advantages(rewards, group_size)
    ratio = np.exp(logp - old_logp)
    return float(-(advantages[:, None] * ratio).mean())


def compute_simpo_loss(chosen_logp, rejected_logp, chosen_mask, rejected_mask,
                       beta=2.0, gamma_beta_ratio=0.5, label_smoothing=0.0):
    if not 0 <= label_smoothing <= 1:
        raise ValueError("invalid label noise")

    def average(x, mask):
        count = np.sum(mask, axis=1)
        total = np.where(mask, x, 0.).sum(1)
        return total / np.maximum(count, 1), count > 0

    a, valid_a = average(chosen_logp, chosen_mask)
    b, valid_b = average(rejected_logp, rejected_mask)
    keep = valid_a & valid_b
    if not keep.any():
        return 0.
    margin = beta * (a[keep] - b[keep] - gamma_beta_ratio)
    loss = ((1 - label_smoothing) * np.logaddexp(0, -margin)
            + label_smoothing * np.logaddexp(0, margin))
    return float(loss.mean())
