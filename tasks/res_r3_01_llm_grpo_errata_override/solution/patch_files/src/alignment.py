"""Pairwise preferences and grouped policy updates."""
import numpy as np


def compute_dpo_loss(chosen, rejected, beta=0.1):
    """Mean logistic loss on reference-adjusted log scores."""
    margin = np.asarray(chosen) - np.asarray(rejected)
    return float(np.logaddexp(0, -beta * margin).mean())


def group_advantages(rewards, group_size):
    r = np.asarray(rewards, float)
    if (r.ndim != 1 or not np.isfinite(r).all()
            or isinstance(group_size, bool) or not isinstance(group_size, (int, np.integer))
            or group_size <= 0 or r.size % group_size):
        raise ValueError("invalid reward groups")
    groups = r.reshape(-1, group_size)
    centered = groups - groups.mean(1, keepdims=True)
    centered[np.ptp(groups, axis=1) == 0] = 0.
    return centered.ravel()


def compute_grpo_loss(logp, old_logp, ref_logp, rewards, response_mask,
                      group_size, eps_low=0.2, eps_high=0.28, beta=0.04):
    adv = group_advantages(rewards, group_size)
    mask = np.asarray(response_mask)
    arrays = [np.asarray(x, float) for x in (logp, old_logp, ref_logp)]
    if (mask.ndim != 2 or mask.dtype != bool or len(mask) != len(adv)
            or any(x.shape != mask.shape or not np.isfinite(x[mask]).all() for x in arrays)
            or any(not np.isfinite(c) or c < 0 for c in (beta, eps_low, eps_high))):
        raise ValueError("invalid token batch")
    if not mask.any():
        return 0.
    p, old, ref = [x[mask] for x in arrays]
    a = adv[np.nonzero(mask)[0]]
    objective = np.zeros_like(a)
    nz = a != 0
    ratio = np.exp(p[nz] - old[nz])
    clipped = np.clip(ratio, 1 - eps_low, 1 + eps_high)
    objective[nz] = np.minimum(ratio * a[nz], clipped * a[nz])
    return float(np.mean(beta * (p - ref) - objective))
