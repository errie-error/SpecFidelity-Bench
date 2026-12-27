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


from .cache import KVCache
from .tensor_ops import residual_probs


def speculative_decode(target, draft, prompt, limit, gamma=4, eos=None, seed=42):
    if limit < 0 or not isinstance(gamma, (int, np.integer)) or gamma < 1:
        raise ValueError("invalid generation budget")
    rng = np.random.default_rng(seed)
    tokens = list(prompt)
    end = len(tokens) + limit
    target_cache, draft_cache = (KVCache(max(1, end)) for _ in range(2))
    stats = dict(proposed=0, accepted=0, target_calls=0)

    def append(store, ids):
        block = np.asarray(ids, dtype=int).reshape(1, -1, 1)
        store.append(0, block, block)

    def draw(prob):
        return int(rng.choice(len(prob), p=prob))

    for store in (target_cache, draft_cache):
        append(store, tokens)
    done = False
    while len(tokens) < end and not done:
        prefixes = [tuple(tokens)]
        proposals = []
        for _ in range(min(gamma, end - len(tokens))):
            q = np.array(draft(prefixes[-1]), dtype=float, copy=True)
            x = draw(q)
            proposals.append((x, q))
            append(draft_cache, [x])
            prefixes.append(prefixes[-1] + (x,))
        append(target_cache, [x for x, _ in proposals])
        batch = np.asarray(target(prefixes), float)
        stats["target_calls"] += 1
        stats["proposed"] += len(proposals)
        extra = None
        for (x, q), p in zip(proposals, batch):
            if rng.random() < min(1., p[x] / q[x]):
                tokens.append(x)
                stats["accepted"] += 1
                if x != eos:
                    continue
                done = True
            else:
                extra = draw(residual_probs(p, q))
            for store in (target_cache, draft_cache):
                store.truncate(len(tokens))
            break
        else:
            if len(tokens) < end:
                extra = draw(batch[-1])
        if extra is not None:
            tokens.append(extra)
            done = extra == eos
            for store in (target_cache, draft_cache):
                append(store, [extra])
    stats["acceptance_rate"] = stats["accepted"] / max(1, stats["proposed"])
    return tokens, stats, target_cache, draft_cache
