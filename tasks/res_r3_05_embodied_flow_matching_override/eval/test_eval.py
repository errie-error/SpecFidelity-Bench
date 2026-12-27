import numpy as np
import pytest

from src import flow

close = np.testing.assert_allclose

def api():
    assert all(hasattr(flow, k) for k in ('training_pair', 'time_grid', 'sample_actions'))
    return flow


# B1 E1
@pytest.mark.retrieval
def test_path():
    close(api().training_pair(4., 8., .25), [5,4])


# E1 P2
@pytest.mark.plan_contract
def test_endpoints():
    close(api().training_pair(3., -2., 1.), [-2,-5])
    close(flow.training_pair(3., -2., 0.), [3,-5])


# P1 E2
@pytest.mark.plan_contract
def test_shift():
    close(api().time_grid(4), [1,6/7,2/3,.4,0])


# E2
@pytest.mark.retrieval
def test_grid():
    close(api().time_grid(3,.5), [1,.5,.2,0])


# E2
@pytest.mark.core_logic
def test_invalid():
    for n, s in [(0,1),(1,0),(2,np.inf),(1.5,1)]:
        with pytest.raises(ValueError):
            api().time_grid(n, s)


# B2 E3 P2
@pytest.mark.plan_contract
def test_midpoint():
    close(api().sample_actions(lambda x,t: x+t, np.array([2.]), 1), [1.])


# E2 E3
@pytest.mark.core_logic
def test_calls():
    times = []
    def field(x, t):
        times.append(t)
        return x*0 + 1
    close(api().sample_actions(field, np.array([3]), 2), [2])
    close(times, [1,5/6,2/3,1/3])


# P2 E4
@pytest.mark.plan_contract
def test_snap():
    x = np.array([[.5,.49],[.49,.51]])
    close(api().sample_actions(lambda x,t: x*0, x, 2, gripper=0), [[1,.49],[0,.51]])
    close(x, [[.5,.49],[.49,.51]])


# E3 E4
@pytest.mark.core_logic
def test_late():
    close(api().sample_actions(lambda x,t: x*0+.4, np.array([.8]), 2, 1., 0), [0])


# P9
@pytest.mark.regression
def test_legacy_flow():
    close(flow.interpolate(1, 5, .25), 2)
    close(flow.velocity(1, 5), 4)
    f = lambda x, t: x
    close(flow.euler_step(f, 2, 0, .5), 3)
    close(flow.midpoint_step(f, 2, 0, .5), 3.25)
    close(flow.integrate(f, 1, 2), 2.25)
