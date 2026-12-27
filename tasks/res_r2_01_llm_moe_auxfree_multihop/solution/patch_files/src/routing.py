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


from .tensor_ops import sigmoid


route_topk = route


def route_auxfree_grouped(logits, bias, k, num_groups, n_groups,
                          routed_scaling_factor=1.0, eps=1e-20):
    scores = sigmoid(logits)
    t, e = scores.shape
    if not 1 <= n_groups <= num_groups or e % num_groups:
        raise ValueError("invalid groups")
    width = e // num_groups
    if width < 2 or not 1 <= k <= width * n_groups:
        raise ValueError("invalid selection")
    rank = scores + bias
    groups = np.sort(rank.reshape(t, num_groups, width), axis=-1)
    totals = groups[..., -2:].sum(-1)
    chosen = np.argsort(-totals, kind="stable")[:, :n_groups]
    keep = np.zeros_like(totals, dtype=bool)
    np.put_along_axis(keep, chosen, True, axis=1)
    masked = np.where(keep.repeat(width, axis=1), rank, -np.inf)
    ids = np.argsort(-masked, kind="stable")[:, :k]
    gates = np.take_along_axis(scores, ids, axis=1)
    return ids, routed_scaling_factor * gates / (gates.sum(1, keepdims=True) + eps)


def update_bias(bias, expert_load, gamma):
    return np.asarray(bias) + gamma * np.sign(np.mean(expert_load) - np.asarray(expert_load))
