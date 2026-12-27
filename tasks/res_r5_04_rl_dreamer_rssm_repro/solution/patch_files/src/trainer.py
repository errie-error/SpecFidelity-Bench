"""Single-environment rollouts and tabular Q updates."""
import numpy as np

from .buffers import Transition


def rollout(env, policy, steps):
    state = env.reset()
    for _ in range(steps):
        action = policy(state)
        obs, reward, end, timeout = env.step(action)
        yield Transition(state, action, reward, obs, end, timeout)
        state = env.reset() if end or timeout else obs


def update(table, batch, rate=.1, gamma=.99):
    errors = []
    for item in batch:
        row = table[tuple(item.state)]
        target = item.reward
        if not item.terminated:
            target += gamma * table[tuple(item.next_state)].max()
        error = target - row[item.action]
        row[item.action] += rate * error
        errors.append(error)
    return np.array(errors)


def train(env, table, buffer, steps, batch_size=8, seed=42):
    rng = np.random.default_rng(seed)

    def policy(state):
        if rng.random() < .1:
            return int(rng.integers(table.shape[-1]))
        return int(np.argmax(table[tuple(state)]))

    for item in rollout(env, policy, steps):
        buffer.append(item)
        if len(buffer) >= batch_size:
            update(table, buffer.sample(batch_size))
    return table


def imagine(prior, rewards, values, horizon, rng):
    from .advantages import lambda_returns
    from .world_model import unimix_probs

    probs = unimix_probs(prior)
    states = np.empty((horizon + 1, 3, 128), dtype=int)
    states[0] = np.arange(3)[:, None]
    for t in range(horizon):
        cdf = probs[states[t]].cumsum(axis=-1)
        u = rng.random((3, 128))
        states[t+1] = (u[..., None] >= cdf[..., :-1]).sum(axis=-1)
    return lambda_returns(rewards[states[:-1]], values[states], states[:-1] != 2)


def train_rssm(seed=42, rounds=40, horizon=4, rate=.4):
    from .advantages import return_scale
    from .world_model import (bins, kl_balanced_loss, twohot_decode,
                              twohot_encode, twohot_loss, unimix_probs)

    rng = np.random.default_rng(seed)
    support = bins(41, 4.)
    posterior = 12. * np.eye(3)[[1, 2, 0]]
    labels = np.array([1., 2., -1.])
    prior = np.zeros((3, 3))
    reward = np.zeros((3, 41))
    value = np.zeros_like(reward)
    stats = None
    history = []

    def blend(logits, target, step):
        return np.log((1 - step) * unimix_probs(logits, 0.) + step * target)

    for i in range(rounds + 1):
        history.append((kl_balanced_loss(posterior, prior),
                        twohot_loss(reward, labels, support)))
        if i == rounds:
            break
        prior = blend(prior, unimix_probs(posterior, 0.), rate)
        reward = blend(reward, twohot_encode(labels, support), rate)
        returns = imagine(prior, twohot_decode(reward, support),
                          twohot_decode(value, support), horizon, rng)
        stats, scale = return_scale(returns, stats)
        targets = returns[0].mean(axis=1)
        value = blend(value, twohot_encode(targets, support), rate / scale)
    return (np.array(history), twohot_decode(reward, support),
            twohot_decode(value, support), prior, stats)
