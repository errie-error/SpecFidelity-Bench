"""Action playback and online prediction fusion."""
from collections import deque

import numpy as np


class ReplayChunkQueue:
    def __init__(self):
        self.queue = deque()

    def push(self, chunk):
        self.queue.extend(np.array(chunk, copy=True))

    def pop(self):
        return self.queue.popleft()

    def reset(self):
        self.queue.clear()


class ActionChunkEnsembler:
    def __init__(self, K, action_dim, q=1, m=0.01):
        self.K, self.action_dim = K, action_dim
        self.q, self.m = q, m
        self.reset()

    def reset(self):
        self.time = 0
        self.history = deque()

    def step(self, chunk=None):
        t = self.time
        self.time += 1
        while self.history and t - self.history[0][0] >= self.K:
            self.history.popleft()
        if chunk is not None:
            self.history.append((t, np.array(chunk, dtype=float, copy=True)))
        if not self.history:
            return None
        rows = [block[t-start] for start, block in self.history]
        weights = np.exp(-self.m * np.arange(len(rows)))
        return np.average(rows, axis=0, weights=weights)
