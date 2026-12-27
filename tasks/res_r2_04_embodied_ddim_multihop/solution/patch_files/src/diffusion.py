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


def _integer(value, minimum=0):
    if (isinstance(value, bool) or not isinstance(value, (int, np.integer))
            or value < minimum):
        raise ValueError("invalid integer")
    return int(value)


def _scalar(value):
    if not isinstance(value, (float, int, np.floating, np.integer)) or isinstance(value, bool):
        raise ValueError("expected real scalar")
    value = float(value)
    if not np.isfinite(value):
        raise ValueError("expected finite scalar")
    return value


def _array(value, shape=None):
    data = np.asarray(value)
    if (data.dtype.kind not in "iuf" or not data.ndim or not data.size
            or (shape is not None and data.shape != shape)):
        raise ValueError("invalid action tensor")
    data = data.astype(np.float64, copy=False)
    if not np.isfinite(data).all():
        raise ValueError("nonfinite tensor")
    return data


class DDIMActionScheduler:
    def __init__(self, steps, inference_steps, clip_sample=False, dynamic_thresholding=False,
                 thresholding_percentile=0.995, clip_range=1.0):
        steps = _integer(steps, 1)
        inference_steps = _integer(inference_steps, 1)
        self.p = _scalar(thresholding_percentile)
        self.limit = _scalar(clip_range)
        if inference_steps > steps or not 0 < self.p <= 1 or self.limit <= 0:
            raise ValueError("invalid schedule or threshold")
        if not isinstance(clip_sample, bool) or not isinstance(dynamic_thresholding, bool):
            raise ValueError("expected boolean clipping flags")
        self.clip_sample = clip_sample
        self.dynamic_thresholding = dynamic_thresholding
        self.betas = cosine_schedule(steps)
        self.alpha_bar = np.cumprod(1 - self.betas)
        self.timesteps = np.arange(inference_steps)[::-1] * (steps // inference_steps)

    def guided_noise(self, eps_uncond, eps_cond, guidance_scale=1.0):
        u = _array(eps_uncond)
        c = _array(eps_cond, u.shape)
        w = _scalar(guidance_scale)
        if w < 0:
            raise ValueError("negative guidance")
        if w == 0 or w == 1:
            return (c if w else u).copy()
        if w < 1:
            return (1 - w) * u + w * c
        return u + w * (c - u)

    def _dynamic_threshold(self, x, floor=1.0):
        axes = tuple(range(1, x.ndim)) if x.ndim > 1 else None
        q = np.percentile(np.abs(x), 100 * self.p, axis=axes, keepdims=True)
        s = np.maximum(q, floor)
        return np.clip(x, -s, s) / s

    def threshold_x0(self, pred_x0):
        x = _array(pred_x0)
        if self.dynamic_thresholding:
            return self._dynamic_threshold(x, 1.0)
        if self.clip_sample:
            return np.clip(x, -self.limit, self.limit)
        return x.copy()

    def step(self, x, eps, t, prev, eta=0.0, z=None):
        t, prev = _integer(t), _integer(prev, -1)
        eta = _scalar(eta)
        if not prev < t < len(self.betas) or not 0 <= eta <= 1:
            raise ValueError("invalid transition")
        x = _array(x)
        eps = _array(eps, x.shape)
        if eta:
            z = _array(z, x.shape)
        a = self.alpha_bar[t]
        b = 1.0 if prev < 0 else self.alpha_bar[prev]
        signal, noise = np.sqrt(a), np.sqrt(1 - a)
        if self.dynamic_thresholding:
            clean = self._dynamic_threshold(x - noise * eps, signal)
        elif self.clip_sample:
            bound = self.limit * signal
            # An overflowing subtraction is already outside the clipping interval.
            with np.errstate(over="ignore"):
                numerator = np.clip(x - noise * eps, -bound, bound)
            clean = numerator / signal
        else:
            clean = self.threshold_x0((x - noise * eps) / signal)
        if b == 1.:
            return clean
        sigma = 0.0
        if eta and prev >= 0:
            sigma = eta * np.sqrt((1 - b) / (1 - a) * (1 - a / b))
        residual = x - signal * clean
        dir_scale = np.sqrt(max(0.0, 1 - b - sigma**2))
        if np.any(np.abs(residual) > 1e300 * noise):
            mean = np.sqrt(b) * clean + (dir_scale / noise) * residual
        else:
            effective = residual / noise
            mean = np.sqrt(b) * clean + dir_scale * effective
        return mean + sigma * z if sigma else mean

    def denoise_loop(self, x_init, eps_fn, eta=0.0, guidance_scale=1.0, seed=42,
                     resume_state=None, stop_after=None):
        from copy import deepcopy

        eta, w = _scalar(eta), _scalar(guidance_scale)
        if not 0 <= eta <= 1 or w < 0:
            raise ValueError("invalid loop parameters")
        x = _array(x_init).copy()
        count = len(self.timesteps)
        start = 0
        rng = np.random.default_rng(_integer(seed))
        if resume_state is not None:
            if not isinstance(resume_state, dict) or set(resume_state) != {"next_index", "x", "rng_state"}:
                raise ValueError("invalid snapshot")
            start = _integer(resume_state["next_index"])
            if start > count:
                raise ValueError("checkpoint outside schedule")
            x = _array(resume_state["x"], x.shape).copy()
            try:
                rng.bit_generator.state = deepcopy(resume_state["rng_state"])
            except (TypeError, ValueError, KeyError, OverflowError) as exc:
                raise ValueError("invalid generator state") from exc

        end = count if stop_after is None else min(count, start + _integer(stop_after))
        for i in range(start, end):
            t = int(self.timesteps[i])
            prev = int(self.timesteps[i + 1]) if i + 1 < count else -1
            eps = eps_fn(x.copy(), t)
            if isinstance(eps, tuple):
                if len(eps) != 2:
                    raise ValueError("expected two noise predictions")
                eps = self.guided_noise(*eps, guidance_scale=w)
            z = rng.standard_normal(x.shape) if eta else None
            x = self.step(x, eps, t, prev, eta, z)
        return x, {"next_index": end, "x": x.copy(),
                   "rng_state": deepcopy(rng.bit_generator.state)}

    def execute(self, chunk, To, Ta):
        chunk = np.asarray(chunk)
        start, length = _integer(To, 1) - 1, _integer(Ta, 1)
        if chunk.ndim < 2 or start + length > chunk.shape[-2]:
            raise ValueError("invalid execution window")
        return chunk[..., start:start + length, :].copy()
