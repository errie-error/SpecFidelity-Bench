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


def enforce_zero_terminal_snr(betas):
    r = np.sqrt(np.cumprod(1 - np.asarray(betas, dtype=float)))
    h = (r - r[-1]) * (r[0] / (r[0] - r[-1]))
    power = h**2
    return 1 - power / np.r_[1., power[:-1]]


class ActionDDIM:
    def __init__(self, betas, steps, low, high):
        n = len(betas)
        if not 1 <= steps <= n:
            raise ValueError("invalid inference length")
        self.alpha_bar = np.cumprod(1 - enforce_zero_terminal_snr(betas))
        self.timesteps = np.rint(n - np.arange(steps)*n/steps).astype(int) - 1
        self.low, self.high = low, high

    def predict(self, x, v, t):
        a = self.alpha_bar[t]
        c, s = np.sqrt(a), np.sqrt(1-a)
        return c*x - s*v, c*v + s*x

    def step(self, x, v, t, prev):
        clean, eps = self.predict(x, v, t)
        clean = np.clip(clean, self.low, self.high)
        b = 1. if prev < 0 else self.alpha_bar[prev]
        return np.sqrt(b)*clean + np.sqrt(1-b)*eps
