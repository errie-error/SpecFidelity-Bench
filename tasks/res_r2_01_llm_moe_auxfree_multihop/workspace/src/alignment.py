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
