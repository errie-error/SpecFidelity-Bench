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


def ppo_errata_loss_and_grad(logp, old_logp, advantages, values, returns, valid,
                             entropies=None, clip_eps=.2, dual_clip=3., rho_bar=None,
                             policy_mode="dual_clip", vf_coef=.5, ent_coef=.01,
                             huber_delta=1.):
    mask = np.asarray(valid)
    inputs = [logp, old_logp, advantages, values, returns]
    if entropies is not None:
        inputs.append(entropies)
    if mask.dtype != bool or any(np.shape(x) != mask.shape for x in inputs):
        raise ValueError("expected equal shapes and boolean mask")
    params = [clip_eps, dual_clip, vf_coef, ent_coef, huber_delta]
    if rho_bar is not None:
        params.append(rho_bar)
    if any(not isinstance(v, (int, float, np.integer, np.floating)) for v in params):
        raise ValueError("expected real scalar settings")
    clip_eps, dual_clip, vf_coef, ent_coef, huber_delta = map(float, params[:5])
    if rho_bar is not None:
        rho_bar = float(rho_bar)
    if (not np.isfinite(params).all() or clip_eps <= 0 or dual_clip <= 1
            or huber_delta <= 0 or policy_mode not in ("dual_clip", "spo")
            or (rho_bar is not None and rho_bar < 1 + clip_eps)):
        raise ValueError("invalid loss settings")

    dx, dv = np.zeros(mask.shape), np.zeros(mask.shape)
    n = int(mask.sum())
    if not n:
        return 0., dx, dv, dict(policy_loss=0., value_loss=0., approx_kl=0.,
                                clip_frac=0., dual_clip_frac=0., valid_count=0)

    x, old, adv, v, target, *bonus = [np.asarray(y, dtype=float)[mask] for y in inputs]
    active = adv != 0
    gap = x[active] - old[active]
    raw = np.exp(np.minimum(gap, 700.))
    cap = np.inf if rho_bar is None else rho_bar
    # Leave room for the quadratic penalty and batch reduction.
    limit = 340. if policy_mode == "spo" and rho_bar is None else 700.
    r = np.minimum(raw, min(cap, np.exp(limit)))
    a = adv[active]
    lo, hi = 1 - clip_eps, 1 + clip_eps
    if policy_mode == "dual_clip":
        base = np.minimum(r * a, np.clip(r, lo, hi) * a)
        dual = (a < 0) & (r > dual_clip)
        score = np.where(dual, dual_clip * a, base)
        live = np.where(a > 0, r <= hi, (r >= lo) & (r <= dual_clip))
        slope = np.where(live, a, 0.)
    else:
        dual = np.zeros_like(a, dtype=bool)
        score = r * a - np.abs(a) / (2 * clip_eps) * (r - 1)**2
        slope = a - np.abs(a) / clip_eps * (r - 1)
    grad = np.zeros(n)
    grad[active] = np.where((raw <= cap) & (gap <= limit), -r * slope / n, 0.)
    dx[mask] = grad

    error = v - target
    bounded = np.clip(error, -huber_delta, huber_delta)
    dv[mask] = vf_coef * bounded / n
    value = np.sum(bounded * (error - .5 * bounded) / n)
    policy = -np.sum(score / n)
    entropy_mean = np.sum(bonus[0] / n) if bonus else 0.
    total = policy + vf_coef * value - ent_coef * entropy_mean
    metrics = dict(policy_loss=policy, value_loss=value,
                   approx_kl=float(np.sum((raw - 1.0 - gap) / n)),
                   clip_frac=((r < lo) | (r > hi)).sum() / n,
                   dual_clip_frac=dual.sum() / n, valid_count=n)
    return total, dx, dv, metrics


def ppo_errata_loss(logp, old_logp, advantages, values, returns, valid,
                    entropies=None, clip_eps=.2, dual_clip=3., rho_bar=None,
                    policy_mode="dual_clip", vf_coef=.5, ent_coef=.01,
                    huber_delta=1.):
    total, _, _, metrics = ppo_errata_loss_and_grad(
        logp, old_logp, advantages, values, returns, valid, entropies,
        clip_eps, dual_clip, rho_bar, policy_mode, vf_coef, ent_coef, huber_delta)
    return total, metrics


def dual_clip_loss(logp, old, advantage, values, old_values, returns, entropy,
                   valid, eps=.2, c=3., delta=1., vf_coef=.5, ent_coef=.01):
    total, m = ppo_errata_loss(logp, old, advantage, values, returns, valid,
                               entropy, eps, c, vf_coef=vf_coef, ent_coef=ent_coef,
                               huber_delta=delta)
    bonus = np.sum(np.asarray(entropy, float)[valid] / valid.sum()) if valid.any() else 0.
    return total, m["policy_loss"], m["value_loss"], bonus, m["approx_kl"], m["clip_frac"]
