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


def grid_return(policy):
    from .envs import Grid
    from .losses import log_probs

    probs = np.exp(log_probs(policy))
    positions = np.indices((2, 2)).reshape(2, -1).T
    dest = np.clip(positions[:, None] + Grid.moves, 0, 1) @ np.array([2, 1])
    success = np.array([0., 0., 0., 1.])
    for _ in range(3):
        success = (probs * success[dest]).sum(axis=1)
        success[-1] = 1.
    return success[0]


def train_grid(seed=42, rounds=5, steps=96, epochs=4, batch_size=16,
               rate=.6, max_norm=.1, target_kl=.03):
    from .advantages import compute_gae
    from .envs import Grid
    from .losses import log_probs, ppo_gradients

    rng = np.random.default_rng(seed)
    policy = np.zeros((4, 4))
    value = np.zeros(4)
    history, counts, diagnostics = [grid_return(policy)], [], []
    for _ in range(rounds):
        logs = log_probs(policy)

        def choose(obs):
            return rng.choice(4, p=np.exp(logs[2*obs[0] + obs[1]]))

        batch = list(rollout(Grid(2, 3), choose, steps))
        states = np.array([2*x.state[0] + x.state[1] for x in batch])
        dest = np.array([2*x.next_state[0] + x.next_state[1] for x in batch])
        actions = np.array([x.action for x in batch])
        old = logs[states, actions]
        adv = compute_gae(np.array([x.reward for x in batch]),
                          value[np.r_[states, dest[-1]]],
                          np.array([x.terminated for x in batch]),
                          np.array([x.truncated for x in batch]),
                          value[dest], np.ones(steps, bool))
        returns = value[states] + adv
        kls = []
        count = 0
        for epoch in range(epochs):
            order = rng.permutation(steps)
            for start in range(0, steps, batch_size):
                idx = order[start:start+batch_size]
                s = states[idx]
                gp, gv, kl = ppo_gradients(policy[s], actions[idx], old[idx], adv[idx],
                                            value[s], returns[idx], max_norm=max_norm)
                kls.append(kl)
                if kl > target_kl:
                    break
                np.add.at(policy, s, -rate * gp)
                np.add.at(value, s, -rate * gv)
                count += 1
            else:
                continue
            break
        counts.append(count)
        diagnostics.append(np.array(kls))
        history.append(grid_return(policy))
    return policy, value, np.array(history), np.array(counts), diagnostics
