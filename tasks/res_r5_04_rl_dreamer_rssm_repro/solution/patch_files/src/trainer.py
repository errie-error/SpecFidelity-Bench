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


def checkpoint_state(state):
    from copy import deepcopy
    return deepcopy(state)


def train_rssm(seed=42, rounds=40, horizon=4, rate=.4, slow_tau=.05,
               actor_lr=.1, ent_coef=.01, resume_state=None):
    from .losses import log_probs
    from .advantages import lambda_returns, return_scale
    from .world_model import (bins, kl_balanced_loss_and_grad, twohot_decode,
                              twohot_loss_and_grad, unimix_probs)

    rng = np.random.default_rng(seed)
    support = bins(41, 4.)
    posterior = 12. * np.eye(3)[[1, 2, 0]]
    labels = np.array([1., 2., -1.])
    if resume_state is None:
        prior = np.zeros((3, 3))
        reward, fast, slow = (np.zeros((3, 41)) for _ in range(3))
        actor = np.zeros((3, 2))
        stats, history, start = None, [], 0
    else:
        state = checkpoint_state(resume_state)
        rng.bit_generator.state = state["rng_state"]
        prior, reward = state["prior"], state["reward_logits"]
        fast, slow = state["value_logits"], state["slow_value_logits"]
        actor, stats = state["policy_logits"], state["stats"]
        history, start = list(state["history"]), state["round"]

    for i in range(rounds):
        _, _, dp = kl_balanced_loss_and_grad(posterior, prior, free_nats=0.)
        _, dr = twohot_loss_and_grad(reward, labels, support)
        prior -= rate * dp
        reward -= rate * dr
        base = twohot_decode(reward, support)
        baseline = twohot_decode(slow, support)
        pi = unimix_probs(actor, 0.)
        transitions = unimix_probs(prior)
        # Enumerate both first actions, sharing each sampled suffix.
        states = np.empty((horizon + 1, 3, 32), int)
        states[0] = np.arange(3)[:, None]
        rewards = np.empty((horizon, 3, 32, 2))
        for step in range(horizon):
            s = states[step]
            cdf = transitions[s].cumsum(axis=-1)
            u = rng.random(s.shape)
            states[step + 1] = (u[..., None] >= cdf[..., :-1]).sum(axis=-1)
            action = (rng.random(s.shape) >= pi[s, 0])[..., None] if step else np.arange(2)
            rewards[step] = base[s, None] + 2. * action
        returns = lambda_returns(rewards, baseline[states][..., None], np.ones_like(rewards))
        stats, scale = return_scale(returns, stats)
        q = returns[0].mean(axis=1)
        targets = (pi * q).sum(axis=-1)
        _, dv = twohot_loss_and_grad(fast, targets, support)
        fast -= rate * dv
        slow = (1 - slow_tau) * slow + slow_tau * fast
        advantage = (q - baseline[:, None]) / scale
        signal = advantage - ent_coef * log_probs(actor)
        actor += actor_lr * pi * (signal - (pi * signal).sum(axis=1, keepdims=True)) / 3
        history.append((kl_balanced_loss_and_grad(posterior, prior, free_nats=0.)[0],
                        twohot_loss_and_grad(reward, labels, support)[0],
                        2 * unimix_probs(actor, 0.)[:, 1].mean()))

    return dict(round=int(start + rounds), history=np.asarray(history).reshape(-1, 3),
                prior=prior, reward_logits=reward, value_logits=fast, slow_value_logits=slow,
                policy_logits=actor, stats=stats, rng_state=rng.bit_generator.state)
