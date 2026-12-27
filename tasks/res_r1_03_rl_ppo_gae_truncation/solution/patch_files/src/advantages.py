"""Time-major rollout reductions."""
import numpy as np


def discounted_returns(rewards, gamma=0.99, bootstrap=0.):
    out = np.zeros_like(rewards, dtype=float)
    carry = bootstrap
    for t in reversed(range(len(out))):
        carry = rewards[t] + gamma * carry
        out[t] = carry
    return out



def compute_gae(rewards, values, terminated, truncated, terminal_values,
                valid, gamma=0.99, lam=0.95):
    out = np.zeros_like(rewards, dtype=float)
    carry = np.zeros(out.shape[1])
    for t in reversed(range(len(out))):
        end = terminated[t]
        timeout = truncated[t]
        bootstrap = np.where(timeout, terminal_values[t], values[t + 1])
        bootstrap = np.where(end, 0., bootstrap)
        delta = rewards[t] + gamma * bootstrap - values[t]
        tail = np.where(end | timeout, 0., carry)
        carry = np.where(valid[t], delta + gamma * lam * tail, 0.)
        out[t] = carry
    return out


def normalize_advantages(advantages, valid):
    out = np.zeros_like(advantages, dtype=float)
    x = np.asarray(advantages, dtype=float)[valid]
    if x.size and np.ptp(x):
        out[valid] = (x - x.mean()) / (x.std(ddof=0) + 1e-8)
    return out
