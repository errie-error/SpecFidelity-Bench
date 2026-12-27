"""Deterministic environments with explicit time limits."""
import numpy as np


class Grid:
    moves = np.array([[1, 0], [0, 1], [-1, 0], [0, -1]])

    def __init__(self, size=4, horizon=16):
        self.size = size
        self.horizon = horizon
        self.reset()

    def reset(self):
        self.position = np.zeros(2, dtype=int)
        self.time = 0
        return self.position.copy()

    def step(self, action):
        self.time += 1
        self.position = np.clip(self.position + self.moves[action], 0, self.size - 1)
        goal = bool(np.all(self.position == self.size - 1))
        timeout = self.time >= self.horizon and not goal
        return self.position.copy(), float(goal), goal, timeout


class Linear:
    """Discrete actions select a control vector."""
    def __init__(self, dynamics, controls, initial, horizon=32):
        self.dynamics = np.asarray(dynamics)
        self.controls = np.asarray(controls)
        self.initial = np.asarray(initial, dtype=float)
        self.horizon = horizon
        self.reset()

    def reset(self):
        self.state = self.initial.copy()
        self.time = 0
        return self.state.copy()

    def step(self, action):
        self.time += 1
        self.state = self.dynamics @ self.state + self.controls[action]
        cost = float(self.state @ self.state)
        goal = cost < 1e-8
        return self.state.copy(), -cost, goal, self.time >= self.horizon and not goal
