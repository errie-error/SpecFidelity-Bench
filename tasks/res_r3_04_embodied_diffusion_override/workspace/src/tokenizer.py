"""Per-axis action discretization with inclusive endpoints."""
import numpy as np


class LinearQuantizer:
    def __init__(self, low, high, bins=256):
        self.low = np.asarray(low, dtype=float)
        self.high = np.asarray(high, dtype=float)
        if np.any(self.high <= self.low) or bins < 2:
            raise ValueError("invalid quantizer range")
        self.bins = bins
        self.width = (self.high - self.low) / (bins - 1)

    def encode(self, actions):
        clipped = np.clip(actions, self.low, self.high)
        return np.rint((clipped - self.low) / self.width).astype(int)

    def decode(self, tokens):
        tokens = np.asarray(tokens)
        if np.any((tokens < 0) | (tokens >= self.bins)):
            raise ValueError("invalid action token")
        return self.low + tokens * self.width

    @classmethod
    def fit(cls, actions, bins=256):
        actions = np.asarray(actions)
        low = actions.min(axis=0)
        high = actions.max(axis=0)
        return cls(low, high, bins)
