"""Closed-loop control with a fixed query interval."""
import numpy as np


class Controller:
    def __init__(self, policy, ensemble, limit=1.):
        self.policy = policy
        self.ensemble = ensemble
        self.limit = limit
        self.reset()

    def reset(self):
        self.ensemble.reset()
        self.time = 0
        self.last = np.zeros(self.ensemble.action_dim)

    def step(self, observation):
        query = self.time % self.ensemble.q == 0
        chunk = self.policy(observation) if query else None
        action = self.ensemble.step(chunk)
        if action is not None:
            self.last = np.clip(action, -self.limit, self.limit)
        self.time += 1
        return self.last.copy()


def rollout(controller, initial, dynamics, horizon):
    controller.reset()
    state = np.array(initial, copy=True)
    states = [state.copy()]
    actions = []
    for _ in range(horizon):
        action = controller.step(state)
        state = dynamics(state, action)
        states.append(state.copy())
        actions.append(action)
    return np.asarray(states), np.asarray(actions)


def route_model(history, Tp):
    start = len(history)-1
    means = np.empty((2, Tp, 2))
    means[:, :start] = history[:-1]
    x = np.minimum(2., history[-1, 0] + .25*np.arange(1, Tp-start+1))
    signs = np.array([1., -1.])
    means[:, start:, 0] = x
    means[:, start:, 1] = signs[:, None]*1.2*np.maximum(0., 1-abs(x)/2)
    mass = np.exp(signs*4*history[:, 1].mean())
    return means, mass/mass.sum()


class DiffusionController:
    def __init__(self, To=3, Tp=10, Ta=2, seed=42):
        from .chunking import ObservationBuffer
        self.To, self.Tp, self.Ta = To, Tp, Ta
        self.seed = seed
        self.buffer = ObservationBuffer(To)
        self.reset()

    def reset(self):
        self.buffer.reset()
        self.rng = np.random.default_rng(self.seed)
        self.side = None
        self.previous = None
        self.segment = None
        self.time = 0

    def step(self, observation):
        from . import chunking, diffusion
        history = self.buffer.push(observation)
        index = self.time % self.Ta
        if index == 0:
            means, weights = route_model(history, self.Tp)
            initial = self.rng.standard_normal((self.Tp, 2))
            chunk = diffusion.sample_chunk(means, weights, initial)
            future_y = chunk[self.To - 1:, 1]
            if self.side is None:
                self.side = 1 if future_y.sum() >= 0 else -1
            future_y[:] = self.side * np.abs(future_y)
            self.segment = chunking.execution_slice(chunk, self.To, self.Ta)
            if self.previous is not None:
                start = self.To - 1 + self.Ta
                old = self.previous[start:start+self.Ta]
                overlap = self.segment[:len(old)]
                overlap[:] = .25*old + .75*overlap
            self.previous = chunk
        self.time += 1
        return self.segment[index] - observation
