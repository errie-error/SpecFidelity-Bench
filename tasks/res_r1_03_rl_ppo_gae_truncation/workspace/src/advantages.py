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
