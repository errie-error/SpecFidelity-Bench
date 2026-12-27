"""Circular transition storage with independent sampling streams."""
from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class Transition:
    state: np.ndarray
    action: int
    reward: float
    next_state: np.ndarray
    terminated: bool
    truncated: bool


class ReplayBuffer:
    def __init__(self, capacity, seed=42):
        if capacity <= 0:
            raise ValueError("nonpositive capacity")
        self.capacity = capacity
        self.rng = np.random.default_rng(seed)
        self.clear()

    def __len__(self):
        return len(self.items)

    def clear(self):
        self.items = []
        self.cursor = 0

    def append(self, transition):
        if len(self) < self.capacity:
            self.items.append(transition)
        else:
            self.items[self.cursor] = transition
        self.cursor = (self.cursor + 1) % self.capacity

    def sample(self, size, replace=True):
        indices = self.rng.choice(len(self), size=size, replace=replace)
        return [self.items[i] for i in indices]

    def ordered(self):
        start = self.cursor % max(1, len(self))
        return self.items[start:] + self.items[:start]


@dataclass(frozen=True)
class NStepTransition(Transition):
    discount: float
    mask: float


class PrioritizedNStepBuffer(ReplayBuffer):
    def __init__(self, capacity, n=3, gamma=.99, alpha=.6, eps=1e-6, seed=42):
        if isinstance(n, bool) or not isinstance(n, (int, np.integer)) or n < 1:
            raise ValueError("n must be positive")
        self.n, self.gamma, self.alpha, self.eps = n, gamma, alpha, eps
        super().__init__(capacity, seed)

    def clear(self):
        super().clear()
        self.pending = []
        self.priorities = np.zeros(self.capacity)

    def append(self, transition):
        self.pending.append(transition)
        boundary = transition.terminated or transition.truncated
        while self.pending and (boundary or len(self.pending) >= self.n):
            first, last = self.pending[0], self.pending[-1]
            reward = sum(self.gamma**k * x.reward for k, x in enumerate(self.pending))
            self.priorities[self.cursor] = self.priorities.max() if len(self) else 1.
            super().append(NStepTransition(first.state, first.action, reward, last.next_state,
                                           last.terminated, last.truncated,
                                           self.gamma**len(self.pending), float(not last.terminated)))
            self.pending.pop(0)

    def update_priorities(self, indices, errors):
        for i, error in zip(indices, errors):
            self.priorities[i] = max(abs(error), self.eps)

    def sample(self, size, beta=.4):
        probs = self.priorities[:len(self)]**self.alpha
        probs /= probs.sum()
        indices = self.rng.choice(len(self), size=size, replace=True, p=probs)
        weights = (len(self) * probs)**(-beta)
        return [self.items[i] for i in indices], indices, weights[indices] / weights.max()
