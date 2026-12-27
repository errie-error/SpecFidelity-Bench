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
