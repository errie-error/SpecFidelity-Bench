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
