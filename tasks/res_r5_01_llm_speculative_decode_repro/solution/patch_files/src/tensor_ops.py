"""Stable reductions on a selected feature axis."""
import numpy as np


def log_softmax(x, axis=-1):
    x = np.asarray(x, dtype=float)
    z = x - x.max(axis=axis, keepdims=True)
    return z - np.log(np.exp(z).sum(axis=axis, keepdims=True))


def softmax(x, axis=-1):
    return np.exp(log_softmax(x, axis))


def sigmoid(x):
    return np.exp(-np.logaddexp(0, -np.asarray(x, dtype=float)))


def rms_norm(x, weight=1., eps=1e-6):
    x = np.asarray(x, dtype=float)
    return weight * (x / np.sqrt(np.mean(x ** 2, axis=-1, keepdims=True) + eps))


def linear(x, weight, bias=0.):
    """Weight layout is (out_features, in_features)."""
    return np.asarray(x) @ np.asarray(weight).T + bias


def swiglu(x, gate, up, down):
    hidden = linear(x, gate)
    return linear(hidden * sigmoid(hidden) * linear(x, up), down)


def residual_probs(p, q):
    p = np.asarray(p, float)
    diff = np.maximum(p - q, 0.)
    mass = diff.sum()
    return diff / mass if mass > 0 else p.copy()
