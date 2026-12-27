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

    def positions(self, layer):
        end = self.seen.get(layer, 0)
        return np.arange(max(0, end - self.capacity), end)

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


class SinkKVCache(KVCache):
    def __init__(self, sink_size, window_size):
        if sink_size < 0 or window_size < 1:
            raise ValueError("invalid window")
        self.sink_size = sink_size
        self.window_size = window_size
        super().__init__(sink_size + window_size)

    def _indices(self, n):
        if n <= self.capacity:
            return np.arange(n)
        return np.r_[0:self.sink_size, n-self.window_size:n]

    def positions(self, layer):
        return self._indices(self.seen.get(layer, 0))

    def relative_positions(self, layer):
        return np.arange(min(self.capacity, self.seen.get(layer, 0)))

    def append(self, layer, keys, values):
        if keys.shape[:-1] != values.shape[:-1]:
            raise ValueError("unaligned keys and values")
        pair = keys, values
        if layer in self.layers:
            pair = tuple(np.concatenate((old, x), axis=-2)
                         for old, x in zip(self.layers[layer], pair))
        ids = self._indices(pair[0].shape[-2])
        self.layers[layer] = tuple(np.take(x, ids, axis=-2) for x in pair)
        self.seen[layer] = self.seen.get(layer, 0) + keys.shape[-2]
        return self.read(layer)
