"""Rigid transforms acting on column vectors, scalar-first quaternions."""
import numpy as np


def unit(q):
    q = np.asarray(q, dtype=float)
    norm = np.linalg.norm(q)
    if q.shape != (4,) or norm == 0:
        raise ValueError("invalid quaternion")
    return q / norm


def multiply(a, b):
    w, x, y, z = unit(a)
    s, i, j, k = unit(b)
    return np.array([w*s - x*i - y*j - z*k,
                     w*i + x*s + y*k - z*j,
                     w*j - x*k + y*s + z*i,
                     w*k + x*j - y*i + z*s])


def rotation(q):
    w, x, y, z = unit(q)
    skew = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    return np.eye(3) + 2 * (w * skew + skew @ skew)


def transform(q, translation):
    pose = np.eye(4)
    pose[:3, :3] = rotation(q)
    pose[:3, 3] = translation
    return pose


def inverse(pose):
    result = np.eye(4)
    result[:3, :3] = pose[:3, :3].T
    result[:3, 3] = -result[:3, :3] @ pose[:3, 3]
    return result


def apply(pose, points):
    return np.asarray(points) @ pose[:3, :3].T + pose[:3, 3]
