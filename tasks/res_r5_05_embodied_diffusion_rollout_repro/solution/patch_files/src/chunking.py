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
        self.K = K
        self.action_dim = action_dim
        self.q = q
        self.m = m
        self.reset()

    def reset(self):
        self.queue = ReplayChunkQueue()

    def step(self, chunk=None):
        if chunk is not None:
            self.queue.reset()
            self.queue.push(chunk)
        return self.queue.pop()


class ObservationBuffer:
    def __init__(self, To):
        self.frames = deque(maxlen=To)

    def reset(self):
        self.frames.clear()

    def push(self, point):
        self.frames.append(np.array(point, copy=True))
        while len(self.frames) < self.frames.maxlen:
            self.frames.appendleft(self.frames[0])
        return np.stack(self.frames)


def execution_slice(chunk, To, Ta):
    start = To - 1
    return chunk[start:start+Ta].copy()
