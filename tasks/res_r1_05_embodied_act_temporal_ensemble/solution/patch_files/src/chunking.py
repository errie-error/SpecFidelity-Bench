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
        for value in (K, action_dim, q):
            if isinstance(value, bool) or not isinstance(value, (int, np.integer)) or value < 1:
                raise ValueError("expected positive dimensions and stride")
        if not np.isfinite(m) or m < 0:
            raise ValueError("invalid decay")
        self.K = K
        self.action_dim = action_dim
        self.q = q
        self.m = float(m)
        self.reset()

    def reset(self):
        self.history = deque()
        self.time = 0

    def step(self, chunk=None):
        t = self.time
        if (chunk is not None) != (t % self.q == 0):
            raise ValueError("unexpected query schedule")
        if chunk is not None:
            raw = np.asarray(chunk)
            if np.iscomplexobj(raw) or (
                raw.dtype == object
                and any(isinstance(v, (complex, np.complexfloating)) for v in raw.flat)
            ):
                raise ValueError("invalid action chunk")
            try:
                data = np.array(raw, dtype=float, copy=True)
            except (TypeError, ValueError, OverflowError) as exc:
                raise ValueError("invalid action chunk") from exc
            if data.shape != (self.K, self.action_dim) or not np.isfinite(data).all():
                raise ValueError("invalid action chunk")
            self.history.append((t, data))
        while self.history and t - self.history[0][0] >= self.K:
            self.history.popleft()
        self.time += 1
        if not self.history:
            return None
        actions = [data[t - start] for start, data in self.history]
        weights = np.exp(-self.m * np.arange(len(actions)))
        return np.average(actions, axis=0, weights=weights)
