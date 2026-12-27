"""Time-major rollout reductions."""
import numpy as np


def discounted_returns(rewards, gamma=0.99, bootstrap=0.):
    out = np.zeros_like(rewards, dtype=float)
    carry = bootstrap
    for t in reversed(range(len(out))):
        carry = rewards[t] + gamma * carry
        out[t] = carry
    return out


def normalize_advantages(advantages, valid):
    return (advantages - advantages.mean()) / (advantages.std() + 1e-5)


def compute_gae(rewards, values, terminated, truncated, terminal_values,
                valid, gamma=.99, lam=.95):
    result = np.zeros_like(rewards, dtype=float)
    carry = 0.
    for t in reversed(range(len(result))):
        end, cut = terminated[t], truncated[t]
        boot = np.where(end, 0., np.where(cut, terminal_values[t], values[t+1]))
        delta = rewards[t] + gamma * boot - values[t]
        carry = np.where(valid[t], delta + gamma * lam * np.where(end | cut, 0., carry), 0.)
        result[t] = carry
    return result
