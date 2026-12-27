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
    delta = rewards + gamma * values[1:] - values[:-1]
    return discounted_returns(delta, gamma * lam)


def normalize_advantages(advantages, valid):
    return (advantages - advantages.mean()) / (advantages.std() + 1e-5)


def lambda_returns(rewards, values, continuation, gamma=.9, lam=.8):
    out = np.zeros_like(rewards, dtype=float)
    carry = values[-1]
    for t in reversed(range(len(out))):
        mixed = (1 - lam) * values[t+1] + lam * carry
        carry = rewards[t] + gamma * continuation[t] * mixed
        out[t] = carry
    return out


def return_scale(returns, previous=None, decay=.9):
    stats = np.percentile(returns, [5, 95])
    if previous is not None:
        stats = decay * previous + (1 - decay) * stats
    return stats, max(1., stats[1] - stats[0])
