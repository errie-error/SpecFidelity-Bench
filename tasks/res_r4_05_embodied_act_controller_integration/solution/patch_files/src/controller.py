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


def _braking_limit(distance, acceleration):
    # Invert n*u - A*n*(n-1)/2 on each triangular interval.
    distance = np.maximum(distance, 0.)
    n = np.maximum(1, np.ceil((np.sqrt(1 + 8*distance/acceleration) - 1)/2))
    return distance/n + acceleration*(n-1)/2


class SafeController(Controller):
    def __init__(self, policy, ensemble, low, high, v_max, a_max, dt):
        self.low, self.high = np.asarray(low), np.asarray(high)
        self.speed = np.asarray(v_max)*dt
        self.accel = np.asarray(a_max)*dt**2
        super().__init__(policy, ensemble)

    def reset(self):
        super().reset()
        self.delta = np.zeros_like(self.last)

    def step(self, observation):
        chunk = self.policy(observation) if self.time % self.ensemble.q == 0 else None
        target = self.ensemble.step(chunk)
        desired = 0. if target is None else target - self.last
        down = _braking_limit(self.last - self.low, self.accel)
        up = _braking_limit(self.high - self.last, self.accel)
        lo = np.maximum(self.delta - self.accel, -np.minimum(self.speed, down))
        hi = np.minimum(self.delta + self.accel, np.minimum(self.speed, up))
        self.delta = np.clip(desired, lo, hi)
        self.last += self.delta
        self.time += 1
        return self.last.copy()
