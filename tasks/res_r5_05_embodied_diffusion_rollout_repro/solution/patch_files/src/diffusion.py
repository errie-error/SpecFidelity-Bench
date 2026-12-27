"""Forward diffusion of batched action trajectories."""
import numpy as np


def linear_schedule(steps, low=1e-4, high=.02):
    if steps < 1 or not 0 < low <= high < 1:
        raise ValueError("invalid noise schedule")
    return np.linspace(low, high, steps)


def cosine_schedule(steps, offset=.008):
    time = np.linspace(0, 1, steps + 1)
    angle = (time + offset) / (1 + offset) * np.pi / 2
    power = np.cos(angle)**2
    return np.clip(1 - power[1:] / power[:-1], 0, .999)


class Diffusion:
    def __init__(self, betas):
        self.power = np.cumprod(1 - np.asarray(betas))

    def coefficients(self, t):
        power = self.power[t]
        return np.sqrt(power), np.sqrt(1 - power)

    def add_noise(self, clean, noise, t):
        signal, scale = self.coefficients(t)
        return signal * clean + scale * noise

    def recover(self, noisy, predicted_noise, t):
        signal, scale = self.coefficients(t)
        return (noisy - scale * predicted_noise) / signal


def predict_noise(x, means, weights, alpha_bar, variance):
    a = alpha_bar
    total = a*variance + (1-a)
    residual = x - np.sqrt(a)*means
    logits = np.log(weights) - np.sum(residual**2, axis=(1, 2))/(2*total)
    mass = np.exp(logits - logits.max())
    average = np.average(residual, axis=0, weights=mass)
    return np.sqrt(1-a)*average/total


def sample_chunk(means, weights, initial, steps=12, variance=1e-6):
    power = np.cumprod(1-cosine_schedule(steps))
    x = initial.copy()
    for t in reversed(range(steps)):
        a = power[t]
        b = power[t-1] if t else 1.
        eps = predict_noise(x, means, weights, a, variance)
        clean = (x - np.sqrt(1-a)*eps)/np.sqrt(a)
        x = np.sqrt(b)*clean + np.sqrt(1-b)*eps
    return x
