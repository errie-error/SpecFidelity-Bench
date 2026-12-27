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


class VLAActionTokenizer:
    edges = np.linspace(-1, 1, 256)
    centers = (edges[:-1] + edges[1:]) / 2

    def __init__(self, q1, q99, vocab_size, gripper=None, threshold=0.5):
        if vocab_size < 256:
            raise ValueError("insufficient vocabulary")
        self.low = np.array(q1, dtype=float)
        self.span = np.asarray(q99) - self.low
        self.vocab_size = vocab_size
        self.gripper = gripper
        self.threshold = threshold

    @classmethod
    def fit(cls, actions, vocab_size, gripper=None, threshold=0.5):
        x = np.asarray(actions)
        bounds = np.percentile(x.reshape(-1, x.shape[-1]), [1, 99], axis=0)
        return cls(*bounds, vocab_size, gripper, threshold)

    def normalize(self, actions):
        x = np.asarray(actions)
        ratio = (x - self.low) / np.where(self.span == 0, 1, self.span)
        y = np.where(self.span == 0, 0., np.clip(2*ratio - 1, -1, 1))
        if self.gripper is not None:
            g = self.gripper
            y[..., g] = np.where(x[..., g] >= self.threshold, 1., -1.)
        return y

    def encode(self, actions):
        idx = np.digitize(self.normalize(actions), self.edges) - 1
        return self.vocab_size - 1 - idx

    def decode(self, tokens):
        idx = self.vocab_size - 1 - np.asarray(tokens, dtype=int)
        if np.any((idx < 0) | (idx > 255)):
            raise ValueError("outside action vocabulary")
        center = self.centers[np.minimum(idx, 254)]
        x = self.low + (center + 1)*self.span/2
        if self.gripper is not None:
            g = self.gripper
            x[..., g] = (center[..., g] >= 0)
        return x
