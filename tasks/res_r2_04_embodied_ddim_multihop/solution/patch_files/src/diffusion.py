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


class DDIMActionScheduler:
    def __init__(self, steps, inference_steps, clip_sample=False):
        if not 1 <= inference_steps <= steps:
            raise ValueError("invalid inference length")
        self.betas = cosine_schedule(steps)
        self.alpha_bar = np.cumprod(1 - self.betas)
        self.timesteps = np.arange(inference_steps)[::-1] * (steps // inference_steps)
        self.clip_sample = clip_sample

    def step(self, x, eps, t, prev, eta=0., z=None):
        a = self.alpha_bar[t]
        b = 1. if prev < 0 else self.alpha_bar[prev]
        x0 = (x - np.sqrt(1-a)*eps) / np.sqrt(a)
        if self.clip_sample:
            x0 = np.clip(x0, -1, 1)
            eps = (x - np.sqrt(a)*x0) / np.sqrt(1-a)
        sigma = eta * np.sqrt((1-b)/(1-a)) * np.sqrt(1-a/b)
        mean = np.sqrt(b)*x0 + np.sqrt(max(0., 1-b-sigma**2))*eps
        return mean if eta == 0 else mean + sigma*z

    def execute(self, chunk, To, Ta):
        start = To - 1
        if start < 0 or Ta < 1 or start + Ta > chunk.shape[-2]:
            raise ValueError("invalid execution window")
        return chunk[..., start:start+Ta, :].copy()
