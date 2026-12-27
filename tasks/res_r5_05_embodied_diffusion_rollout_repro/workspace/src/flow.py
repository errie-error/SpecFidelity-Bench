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
