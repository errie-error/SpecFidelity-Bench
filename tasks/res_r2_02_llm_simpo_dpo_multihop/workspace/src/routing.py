"""Top-k routing for a flat batch of token vectors."""
import numpy as np

from .tensor_ops import softmax


def route(logits, k):
    if not 1 <= k <= logits.shape[-1]:
        raise ValueError("invalid expert count")
    indices = np.argsort(-logits, axis=-1, kind="stable")[..., :k]
    selected = np.take_along_axis(logits, indices, axis=-1)
    return indices, softmax(selected)


def load(indices, experts):
    return np.bincount(indices.ravel(), minlength=experts)


def mixture(x, router, experts, k=2):
    logits = x @ router
    if logits.shape[-1] != len(experts):
        raise ValueError("missing expert")
    ids, weights = route(logits, k)
    output = np.zeros_like(x, dtype=float)
    for index, expert in enumerate(experts):
        tokens, slots = np.nonzero(ids == index)
        if tokens.size:
            output[tokens] += weights[tokens, slots, None] * expert(x[tokens])
    return output
