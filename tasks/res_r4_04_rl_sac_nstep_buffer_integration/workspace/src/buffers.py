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
