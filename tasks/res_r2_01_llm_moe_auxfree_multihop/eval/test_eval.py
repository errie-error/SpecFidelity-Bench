import numpy as np
import pytest

from src import routing


def close(actual, expected):
    np.testing.assert_allclose(actual, expected, atol=1e-8, rtol=1e-6)


def pick(s, b=0, k=2, groups=2, keep=1, **kw):
    s = np.atleast_2d(s)
    return routing.route_auxfree_grouped(np.log(s/(1-s)), np.broadcast_to(b, s.shape[1]),
                                         k, groups, keep, **kw)


# D1 V1
@pytest.mark.retrieval
def test_group_sum():
    assert hasattr(routing, "route_auxfree_grouped")
    close(pick([.9, .1, .7, .6])[0], [[2, 3]])
    close(pick([.9, .8, .01, .7, .65, .6])[0], [[0, 1]])


# V1 D1
@pytest.mark.retrieval
def test_selection():
    assert hasattr(routing, "route_auxfree_grouped")
    close(pick([.8, .7, .3, .2], [0, 0, 0, 2])[0], [[3, 2]])


# V1
@pytest.mark.core_logic
def test_unbiased():
    assert hasattr(routing, "route_auxfree_grouped")
    close(pick([.8, .4, .1, .1], [0, .5, 0, 0])[1], [[1/3, 2/3]])


# V1
@pytest.mark.core_logic
def test_scale():
    assert hasattr(routing, "route_auxfree_grouped")
    close(pick([.5]*4, eps=1, routed_scaling_factor=3)[1], [[.75, .75]])


# P2 D1
@pytest.mark.plan_contract
def test_ties():
    assert hasattr(routing, "route_auxfree_grouped")
    close(pick([.5]*6, groups=3, keep=2, k=3)[0], [[0, 1, 2]])


# G1 D1 V1
@pytest.mark.retrieval
def test_negative():
    assert hasattr(routing, "route_auxfree_grouped")
    close(pick([.2, .3, .4, .5], -1)[0], [[3, 2]])


# D1 V1
@pytest.mark.core_logic
def test_batch():
    assert hasattr(routing, "route_auxfree_grouped")
    close(pick([[.1, .1, .8, .7], [.5, .9, .1, .2]])[0], [[2, 3], [1, 0]])


# V2 S1 P3
@pytest.mark.core_logic
def test_controller():
    assert hasattr(routing, "update_bias")
    b = np.ones(4)
    close(routing.update_bias(b, routing.load(np.array([[0, 1], [0, 2]]), 4), .2), [.8, 1, 1, 1.2])
    close(b, np.ones(4))


# P2
@pytest.mark.plan_contract
def test_invalid():
    assert hasattr(routing, "route_auxfree_grouped")
    with pytest.raises(ValueError):
        pick([.5]*4, k=3)


# P3
@pytest.mark.plan_contract
def test_alias():
    close(routing.route_topk(np.array([[1., 2]]), 1)[0], [[1]])


# P1
@pytest.mark.regression
def test_route():
    close(routing.route(np.log([[2., 1]]), 2)[1], [[2/3, 1/3]])
