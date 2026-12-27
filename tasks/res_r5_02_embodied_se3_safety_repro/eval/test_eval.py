import numpy as np
import pytest

from src import se3, controller

close = np.testing.assert_allclose

I = np.eye(4)


def tracker():
    assert hasattr(controller, 'CartesianTracker')
    return controller.CartesianTracker([-1]*3, [1]*3, 1., .5, 1., .1)


def pose(p, angle=0.):
    return se3.transform([np.cos(angle/2),0,0,np.sin(angle/2)], p)


def math_api(name="so3_log"):
    assert hasattr(se3, name)
    return se3


# B1 P1
@pytest.mark.retrieval
def test_hemisphere():
    s = math_api()
    close(s.slerp([2,0,0,0], [-1,0,0,-1], .25), [np.cos(np.pi/16),0,0,np.sin(np.pi/16)])


# B1
@pytest.mark.core_logic
def test_small():
    q = np.array([1.,0,.02,0])
    close(math_api("slerp").slerp([1,0,0,0], q, .2), se3.unit(.8*I[0]+.2*se3.unit(q)), atol=1e-14, rtol=0)
    close(se3.slerp(q,-q,.5), se3.unit(q))


# B2
@pytest.mark.core_logic
def test_tiny():
    w = np.array([1.,-2.,3.])*1e-12
    R = math_api().so3_exp(w)
    close(R[1,0], 3e-12)
    close(se3.so3_log(R), w, atol=1e-22)
    close(se3.so3_log(np.eye(3)), np.zeros(3))


# B2
@pytest.mark.core_logic
def test_pi():
    axis = np.array([-3.,1.,2.])/np.sqrt(14)
    for a in (np.pi, np.pi-1e-9):
        R = se3.rotation(np.r_[np.cos(a/2),axis*np.sin(a/2)])
        w = math_api().so3_log(R)
        close(np.linalg.norm(w), a, atol=1e-11, rtol=0)
        close(se3.so3_exp(w), R, atol=1e-11, rtol=0)


# B3 P1
@pytest.mark.retrieval
def test_body():
    T = pose([1,1,0], np.pi/2)
    close(math_api("se3_error").se3_error(T,pose([2,1,0],np.pi/2)), [0,-1,0,0,0,0], atol=1e-12)


# B2 B3
@pytest.mark.core_logic
def test_twist():
    close(math_api("se3_error").se3_error(I,pose([1,0,0],np.pi/2)), np.pi*np.array([1,-1,0,0,0,2])/4, atol=1e-12)


# S1 P2
@pytest.mark.retrieval
def test_projection():
    close(tracker().project([3,1,2]), [2**-.5,2**-.5,1])


# S2
@pytest.mark.core_logic
def test_limits():
    close(tracker().step(I, pose([.6,.8,0],2)), pose([.03,.04,0],.1), atol=1e-12)


# S2 P1
@pytest.mark.plan_contract
def test_short():
    goal = pose([.001,0,0],-.04)
    close(tracker().step(I,goal),goal,atol=1e-13)
    close(I,np.eye(4))


# P3
@pytest.mark.plan_contract
def test_budget():
    with pytest.raises(RuntimeError):
        tracker().track(I,[pose([.2,0,0])],3)


# P3 S2
@pytest.mark.plan_contract
def test_repeated():
    g = pose([0,0,0],.3)
    x, ends = tracker().track(I,[I,g,g],3)
    close(ends,[0,3,3])
    close(x[-1],g,atol=1e-12)


# S1 S2 S3 P3 B2
@pytest.mark.core_logic
def test_stress_route():
    c = tracker()
    goals = [pose([2,2,.3],2.9),pose([-.6,.2,0],-2.8),I]
    x, ends = c.track(I,goals)
    assert len(ends) == 3 and ends[-1] == len(x)-1
    close(x[0], I)
    assert np.max(np.linalg.norm(x[:,:2,3],axis=1)) <= 1+1e-12
    assert np.max(abs(x[:,:3,3])) <= 1+1e-12
    start = 0
    for goal, end in zip(goals,ends):
        segment = x[start:end+1]
        dist = np.linalg.norm(segment[:,:3,3]-c.project(goal[:3,3]),axis=1)
        yaw = np.arctan2(segment[:,1,0],segment[:,0,0])
        target = np.arctan2(goal[1,0],goal[0,0])
        gap = abs(np.angle(np.exp(1j*(yaw-target))))
        close(dist[1:], np.maximum(0,dist[:-1]-.05), atol=1e-10)
        close(gap[1:], np.maximum(0,gap[:-1]-.1), atol=1e-10)
        assert max(dist[-1],gap[-1]) < 1e-9
        assert np.max(np.linalg.norm(np.diff(segment[:,:3,3],axis=0),axis=1)) <= .05+1e-10
        start = end


# B2 S2 P3
@pytest.mark.core_logic
def test_stress_rotations():
    rng = np.random.default_rng(42)
    goals = [se3.transform(rng.normal(size=4),[0,0,0]) for _ in range(8)]
    x, ends = tracker().track(I,goals)
    close(x[np.asarray(ends, dtype=int)], goals, atol=1e-9)
    for a,b in zip(x,x[1:]):
        R = a[:3,:3].T @ b[:3,:3]
        assert np.trace(R) >= 1+2*np.cos(.1)-1e-10
        close(R.T @ R, np.eye(3), atol=1e-10)


# P9
@pytest.mark.regression
def test_legacy_se3():
    q = se3.multiply([1,0,0,0], [0,0,0,2])
    T = se3.transform(q, [1,2,3])
    close(se3.apply(T, [1,2,3]), [0,0,6])
    close(se3.inverse(T) @ T, np.eye(4))


# P9
@pytest.mark.regression
def test_legacy_controller():
    from src.chunking import ActionChunkEnsembler
    c = controller.Controller(lambda x: [x + 1], ActionChunkEnsembler(1, 1), .5)
    s, a = controller.rollout(c, [0.], np.add, 3)
    close(s, [[0], [.5], [1], [1.5]])
    close(a, [[.5]] * 3)
    assert c.time == 3
