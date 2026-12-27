"""Pairwise preferences and grouped policy updates."""
import numpy as np


def compute_dpo_loss(chosen, rejected, beta=0.1):
    """Mean logistic loss on reference-adjusted log scores."""
    margin = np.asarray(chosen) - np.asarray(rejected)
    return float(np.logaddexp(0, -beta * margin).mean())


def group_advantages(rewards, group_size, mode="grpo", eps=1e-4):
    r = np.asarray(rewards, dtype=float)
    if (r.ndim != 1 or not np.isfinite(r).all()
            or isinstance(group_size, bool) or not isinstance(group_size, (int, np.integer))
            or group_size < 1 or r.size % group_size
            or mode not in ("grpo", "reinforce_pp")
            or not np.isfinite(eps) or eps <= 0):
        raise ValueError("invalid reward groups or whitening parameters")
    eps = float(eps)
    if not r.size:
        return r.copy()
    groups = r.reshape(-1, int(group_size) if mode == "grpo" else r.size)
    centered = groups - groups.mean(axis=1, keepdims=True)
    centered[np.ptp(groups, axis=1) == 0] = 0.
    scale = groups.std(axis=1, keepdims=True, ddof=0)
    return (centered / (scale + eps)).ravel()


def compute_grpo_loss_and_grad(logp, old_logp, ref_logp, rewards, response_mask,
                               group_size, clip_eps=0.2, beta=0.04, kl_type="k3",
                               advantage_mode="grpo", reduction="seq_mean"):
    adv = group_advantages(rewards, group_size, advantage_mode)
    mask = np.asarray(response_mask)
    scores = [np.asarray(x, dtype=float) for x in (logp, old_logp, ref_logp)]
    if (mask.ndim != 2 or mask.dtype != bool or len(mask) != adv.size
            or any(x.shape != mask.shape for x in scores)
            or kl_type not in ("k1", "k2", "k3")
            or reduction not in ("seq_mean", "token_mean")
            or not 0 <= clip_eps < 1 or not np.isfinite(beta) or beta < 0):
        raise ValueError("invalid objective or batch layout")
    clip_eps, beta = float(clip_eps), float(beta)
    pi, old, ref = (x[mask] for x in scores)
    if not all(np.isfinite(x).all() for x in (pi, old, ref)):
        raise ValueError("nonfinite active score")
    lengths = mask.sum(axis=1)
    active = int(np.count_nonzero(lengths))
    grad = np.zeros(mask.shape, float)
    stats = dict(clip_frac=0., mean_kl=0., valid_tokens=pi.size, active_seqs=active)
    if not pi.size:
        return 0., grad, stats

    rows = np.repeat(np.arange(len(adv)), lengths)
    a = adv[rows]
    ratio = np.ones_like(pi)
    nz = a != 0
    ratio[nz] = np.exp(pi[nz] - old[nz])
    lo, hi = 1 - clip_eps, 1 + clip_eps
    blocked = ((a > 0) & (ratio > hi)) | ((a < 0) & (ratio < lo))
    surrogate = -a * np.where(blocked, np.clip(ratio, lo, hi), ratio)
    slope = np.where(blocked, 0., surrogate)

    d = ref - pi
    if kl_type == "k1":
        kl, dk = -d, 1.
    elif kl_type == "k2":
        kl, dk = .5 * d**2, -d
    else:
        bounded = np.clip(d, -20, 20)
        kl = np.expm1(bounded) - d
        dk = np.where(np.abs(d) < 20, -np.expm1(bounded), 1.)
    weight = 1 / (active * lengths[rows]) if reduction == "seq_mean" else 1 / pi.size
    grad[mask] = (slope + beta * dk) * weight
    stats.update(clip_frac=float(blocked.mean()), mean_kl=float(kl.mean()))
    return float(((surrogate + beta * kl) * weight).sum()), grad, stats


def compute_grpo_loss(logp, old_logp, ref_logp, rewards, response_mask,
                      group_size, clip_eps=0.2, beta=0.04):
    return compute_grpo_loss_and_grad(logp, old_logp, ref_logp, rewards,
                                      response_mask, group_size, clip_eps, beta)[0]
