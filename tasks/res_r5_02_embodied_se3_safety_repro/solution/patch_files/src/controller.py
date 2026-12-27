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


def _limit_vector(x, bound):
    size = np.linalg.norm(x)
    return x if size <= bound else x*(bound/size)


class CartesianTracker:
    def __init__(self, low, high, radius, v_max, w_max, dt):
        self.low, self.high, self.radius = low, high, radius
        self.linear = v_max*dt
        self.angular = w_max*dt

    def project(self, point):
        p = np.clip(np.asarray(point, dtype=float), self.low, self.high)
        p[:2] = _limit_vector(p[:2], self.radius)
        return p

    def _errors(self, current, target):
        from .se3 import so3_log
        delta = self.project(target[:3, 3]) - current[:3, 3]
        return delta, so3_log(current[:3, :3].T @ target[:3, :3])

    def step(self, current, target):
        from .se3 import so3_exp
        delta, w = self._errors(current, target)
        result = np.array(current, dtype=float, copy=True)
        result[:3, 3] += _limit_vector(delta, self.linear)
        result[:3, :3] = current[:3, :3] @ so3_exp(_limit_vector(w, self.angular))
        return result

    def track(self, initial, waypoints, max_steps=1000):
        poses, ends = [initial.copy()], []
        for goal in waypoints:
            start = len(poses)
            while max(map(np.linalg.norm, self._errors(poses[-1], goal))) > 1e-9:
                if len(poses) - start >= max_steps:
                    raise RuntimeError("waypoint budget exhausted")
                poses.append(self.step(poses[-1], goal))
            ends.append(len(poses)-1)
        return np.asarray(poses), ends
