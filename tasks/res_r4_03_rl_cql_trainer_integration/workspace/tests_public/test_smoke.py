import numpy as np
import pytest

from src import advantages as a, buffers as b, losses as l, trainer as t, world_model as w
from src.envs import Grid

close = np.testing.assert_allclose


@pytest.mark.regression
def test_compatibility():
    close(l.ppo_loss(np.zeros(1), np.zeros(1), np.ones(1)), -1)
    assert len(list(t.rollout(Grid(), lambda s: 0, 3))) == 3
