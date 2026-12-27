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


class H2OCache:
    def __init__(self, capacity, sink_size=1, recent_size=1, decay=0.9):
        sizes = capacity, sink_size, recent_size
        if (any(not isinstance(n, (int, np.integer)) or n < 0 for n in sizes)
                or not capacity or sink_size + recent_size > capacity or not 0 <= decay <= 1):
            raise ValueError("invalid eviction policy")
        self.capacity, self.sink, self.recent = sizes
        self.decay = decay
        self.next_position = 0
        self.positions = np.empty(0, int)
        self.scores = np.empty(0)
        self.entries = []

    def append(self, key, value, attn_step):
        if np.shape(attn_step) != (len(self.entries) + 1,):
            raise ValueError("misaligned attention")
        self.entries.append((np.copy(key), np.copy(value)))
        self.positions = np.append(self.positions, self.next_position)
        self.next_position += 1
        self.scores = self.decay * np.append(self.scores, 0.) + attn_step
        if len(self.entries) > self.capacity:
            candidates = np.arange(self.sink, len(self.entries) - self.recent)
            victim = candidates[np.argmin(self.scores[candidates])]
            self.entries.pop(victim)
            self.positions = np.delete(self.positions, victim)
            self.scores = np.delete(self.scores, victim)

    def read(self):
        if not self.entries:
            raise KeyError("empty cache")
        return tuple(np.stack(items) for items in zip(*self.entries))
