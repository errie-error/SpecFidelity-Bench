"""Straight interpolation paths and explicit ODE solvers."""
import numpy as np


def interpolate(source, target, t):
    return (1 - t) * source + t * target


def velocity(source, target):
    return target - source


def euler_step(field, x, t, dt):
    return x + dt * field(x, t)


def midpoint_step(field, x, t, dt):
    middle = euler_step(field, x, t, dt / 2)
    return x + dt * field(middle, t + dt / 2)


def integrate(field, initial, steps, method=euler_step):
    if steps < 1:
        raise ValueError("expected at least one step")
    dt = 1 / steps
    x = np.array(initial, dtype=float, copy=True)
    for i in range(steps):
        x = method(field, x, i * dt, dt)
    return x


def training_pair(action, noise, t):
    return interpolate(action, noise, t), velocity(action, noise)


def time_grid(steps, shift=2.):
    if not isinstance(steps, (int, np.integer)) or steps < 1 or not np.isfinite(shift) or shift <= 0:
        raise ValueError("invalid grid")
    u = 1 - np.arange(steps + 1)/steps
    return shift*u/((1-u) + shift*u)


def sample_actions(field, noise, steps, shift=2., gripper=None):
    grid = time_grid(steps, shift)
    x = np.array(noise, dtype=float, copy=True)
    for t, end in zip(grid, grid[1:]):
        x = midpoint_step(field, x, t, end - t)
    if gripper is not None:
        x[..., gripper] = x[..., gripper] >= .5
    return x
