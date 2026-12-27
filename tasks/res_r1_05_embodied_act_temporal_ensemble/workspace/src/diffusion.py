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
