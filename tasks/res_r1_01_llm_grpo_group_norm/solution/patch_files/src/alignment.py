"""Pairwise preferences and grouped policy updates."""
import numpy as np


def compute_dpo_loss(chosen, rejected, beta=0.1):
    """Mean logistic loss on reference-adjusted log scores."""
    margin = np.asarray(chosen) - np.asarray(rejected)
    return float(np.logaddexp(0, -beta * margin).mean())



def group_advantages(rewards, group_size):
    rewards = np.asarray(rewards, dtype=float)
    if rewards.ndim != 1 or group_size <= 0 or rewards.size % group_size:
        raise ValueError("expected complete groups")
    groups = rewards.reshape(-1, group_size)
    centered = groups - groups.mean(axis=1, keepdims=True)
    scale = groups.std(axis=1, ddof=0, keepdims=True)
    centered[np.ptp(groups, axis=1) == 0] = 0
    return (centered / (scale + 1e-4)).ravel()


def compute_grpo_loss(logp, old_logp, ref_logp, rewards, response_mask,
                      group_size, clip_eps=0.2, beta=0.04):
    advantages = group_advantages(rewards, group_size)
    mask = np.asarray(response_mask, dtype=bool)
    rows, cols = np.nonzero(mask)
    if not rows.size:
        return 0.0
    pi, old, ref = (np.asarray(x, dtype=float)[rows, cols]
                    for x in (logp, old_logp, ref_logp))
    adv = advantages[rows]
    objective = np.zeros_like(adv)
    nz = adv != 0
    ratio = np.exp(pi[nz] - old[nz])
    clipped = np.clip(ratio, 1 - clip_eps, 1 + clip_eps)
    objective[nz] = np.minimum(ratio * adv[nz], clipped * adv[nz])
    delta = ref - pi
    kl = np.expm1(np.clip(delta, -20, 20)) - delta
    totals = np.bincount(rows, weights=beta * kl - objective)
    counts = np.bincount(rows)
    valid = counts > 0
    return float((totals[valid] / counts[valid]).mean())
