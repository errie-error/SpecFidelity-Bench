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


def cql_step(table, states, actions, targets, random_actions, policy_actions,
             log_pi, uniform_density, rate=.1, min_q_weight=1., temp=1.,
             log_alpha=None, target_action_gap=0., dual_lr=.01,
             min_log_alpha=-5., max_log_alpha=5.):
    from .losses import cql_terms, cql_dual

    data = table[states, actions]
    rows = states[:, None]
    diff, probs = cql_terms(data, table[rows, random_actions],
                            table[rows, policy_actions], log_pi, uniform_density, temp)
    alpha_loss, updated = 0., None
    scale = min_q_weight
    if log_alpha is not None:
        alpha_loss, updated = cql_dual(log_alpha, diff, target_action_gap,
                                       dual_lr, min_log_alpha, max_log_alpha)
        scale *= np.exp(log_alpha)
    candidates = np.concatenate((random_actions, policy_actions), axis=1)
    step = rate / len(states)
    np.add.at(table, (rows, candidates), -step * scale * probs)
    np.add.at(table, (states, actions), step * (targets - data + scale))
    return diff, alpha_loss, updated
