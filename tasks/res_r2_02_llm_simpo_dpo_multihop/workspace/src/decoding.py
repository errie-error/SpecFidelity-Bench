"""Decode one sequence with a caller-supplied next-token model."""
import numpy as np

from .tensor_ops import log_softmax, softmax


def greedy(logits):
    return int(np.argmax(logits))


def sample(logits, rng, temperature=1., top_k=None):
    if temperature < 0:
        raise ValueError("negative temperature")
    if temperature == 0:
        return greedy(logits)
    ids = np.argsort(-np.asarray(logits), kind="stable")[:top_k]
    probs = softmax(np.asarray(logits)[ids] / temperature)
    return int(rng.choice(ids, p=probs))


def generate(model, prompt, limit, eos=None, temperature=0., seed=42):
    rng = np.random.default_rng(seed)
    tokens = list(prompt)
    for _ in range(limit):
        logits = model(tuple(tokens))
        token = sample(logits, rng, temperature)
        tokens.append(token)
        if token == eos:
            break
    return tokens


def score(model, prompt, completion):
    tokens = list(prompt)
    scores = []
    for token in completion:
        scores.append(log_softmax(model(tuple(tokens)))[token])
        tokens.append(token)
    return np.array(scores)
