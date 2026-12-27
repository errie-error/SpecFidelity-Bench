"""Bounded per-layer storage for autoregressive decoding."""
import numpy as np


class KVCache:
    def __init__(self, capacity):
        if capacity < 1:
            raise ValueError("invalid capacity")
        self.capacity = capacity
        self.clear()

    def clear(self):
        self.layers = {}
        self.seen = {}

    def append(self, layer, keys, values):
        if keys.shape[:-1] != values.shape[:-1]:
            raise ValueError("unaligned keys and values")
        pair = keys, values
        if layer in self.layers:
            pair = tuple(np.concatenate((old, new), axis=-2)
                         for old, new in zip(self.layers[layer], pair))
        self.layers[layer] = tuple(x[..., -self.capacity:, :].copy() for x in pair)
        self.seen[layer] = self.seen.get(layer, 0) + keys.shape[-2]
        return self.read(layer)

    def read(self, layer):
        return tuple(x.copy() for x in self.layers[layer])

    def reorder(self, beams):
        """Gather batch entries after beam selection, including repeated parents."""
        self.layers = {layer: tuple(x[beams].copy() for x in pair)
                       for layer, pair in self.layers.items()}


    def truncate(self, length):
        if length < 0 or any(length > n for n in self.seen.values()):
            raise ValueError("invalid prefix")
        for layer, pair in self.layers.items():
            start = self.seen[layer] - pair[0].shape[-2]
            keep = max(0, length - start)
            self.layers[layer] = tuple(x[..., :keep, :].copy() for x in pair)
            self.seen[layer] = length

    def positions(self, layer):
        if layer not in self.layers:
            return np.empty(0, int)
        end = self.seen[layer]
        return np.arange(end - self.layers[layer][0].shape[-2], end)
