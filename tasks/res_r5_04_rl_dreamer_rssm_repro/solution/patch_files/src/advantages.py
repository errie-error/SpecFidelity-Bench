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


def lambda_returns(rewards, values, continues, gamma=.99, lam=.95):
    rewards, values, continues = (np.asarray(x, float) for x in (rewards, values, continues))
    gamma, lam = float(gamma), float(lam)
    out = np.zeros_like(rewards, dtype=float)
    carry = values[-1]
    for t in reversed(range(len(out))):
        mixed = (1 - lam) * values[t+1] + lam * carry
        carry = rewards[t] + gamma * continues[t] * mixed
        out[t] = carry
    return out


def return_scale(returns, stats=None, decay=.99):
    current = np.percentile(returns, [5, 95])
    if stats is not None:
        current = decay * stats + (1 - decay) * current
    return current, max(1., current[1] - current[0])
