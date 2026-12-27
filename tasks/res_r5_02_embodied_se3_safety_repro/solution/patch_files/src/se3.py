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


def slerp(q0, q1, alpha):
    a, b = unit(q0), unit(q1)
    dot = a @ b
    if dot < 0:
        b, dot = -b, -dot
    if dot > .9995:
        return unit((1-alpha)*a + alpha*b)
    theta = np.arccos(dot)
    return unit(np.sin((1-alpha)*theta)*a + np.sin(alpha*theta)*b)


def _skew(w):
    x, y, z = w
    return np.array([[0., -z, y], [z, 0., -x], [-y, x, 0.]])


def so3_exp(w):
    theta = np.linalg.norm(w)
    W = _skew(w)
    return np.eye(3) + np.sinc(theta/np.pi)*W + .5*np.sinc(theta/(2*np.pi))**2*(W @ W)


def so3_log(R):
    S = (R - R.T)/2
    v = np.array([S[2,1], S[0,2], S[1,0]])
    sine = np.linalg.norm(v)
    cosine = (np.trace(R)-1)/2
    angle = np.arctan2(sine, cosine)
    if cosine < -.9999:
        # Symmetric part minus cos(theta) I is a scaled axis outer product.
        outer = (R + R.T)/2 - cosine*np.eye(3)
        axis = outer[:, np.argmax(np.diag(outer))]
        if axis @ v < 0:
            axis = -axis
        return angle*axis/np.linalg.norm(axis)
    return v if sine == 0 else v*(angle/sine)


def se3_error(current_pose, target_pose):
    relative = inverse(current_pose) @ target_pose
    w = so3_log(relative[:3, :3])
    W = _skew(w)
    theta = np.linalg.norm(w)
    c = 1/12 if theta < 1e-4 else (1 - theta/2/np.tan(theta/2))/theta**2
    linear = (np.eye(3) - W/2 + c*(W @ W)) @ relative[:3, 3]
    return np.r_[linear, w]
