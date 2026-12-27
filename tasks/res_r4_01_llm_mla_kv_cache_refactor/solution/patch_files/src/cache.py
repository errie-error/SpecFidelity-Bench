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


class MLACache(KVCache):
    def append(self, layer, c_kv, k_pe):
        if c_kv.ndim != 3 or k_pe.ndim != 3:
            raise ValueError("expected shared latent and positional keys")
        return super().append(layer, c_kv, k_pe)
