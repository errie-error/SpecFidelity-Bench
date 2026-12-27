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
    def __init__(self, capacity, sink_size=0):
        if (any(isinstance(x, bool) or not isinstance(x, (int, np.integer))
                for x in (capacity, sink_size)) or not 0 <= sink_size < capacity):
            raise ValueError("invalid window")
        self.sink_size = int(sink_size)
        super().__init__(int(capacity))

    def _indices(self, n):
        if n <= self.capacity:
            return np.arange(n)
        k = self.sink_size
        return np.r_[0:k, n-self.capacity+k:n]

    def positions(self, layer):
        return self._indices(self.seen.get(layer, 0))

    def append(self, layer, c_kv, k_pe):
        pair = c_kv, k_pe
        if (any(x.ndim != 3 or not all(x.shape) or x.dtype not in
                (np.float16, np.float32, np.float64) for x in pair)
                or c_kv.shape[:2] != k_pe.shape[:2] or k_pe.shape[-1] % 2):
            raise ValueError("invalid latent or key")
        if layer in self.layers:
            history = self.layers[layer]
            if any(x.shape[::2] != y.shape[::2] or x.dtype != y.dtype
                   for x, y in zip(history, pair)):
                raise ValueError("inconsistent layer")
            pair = tuple(np.concatenate(xs, axis=1) for xs in zip(history, pair))
        idx = self._indices(pair[0].shape[1])
        self.layers[layer] = tuple(x.take(idx, axis=1) for x in pair)
        self.seen[layer] = self.seen.get(layer, 0) + c_kv.shape[1]
        return self.read(layer)

    def state_dict(self):
        return dict(capacity=self.capacity, sink_size=self.sink_size,
                    seen=self.seen.copy(), layers={i: self.read(i) for i in self.layers})

    @classmethod
    def from_state_dict(cls, state):
        obj = cls(state["capacity"], state["sink_size"])
        obj.seen = state["seen"].copy()
        obj.layers = {i: tuple(x.copy() for x in pair)
                      for i, pair in state["layers"].items()}
        return obj
