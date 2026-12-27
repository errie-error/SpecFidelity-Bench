import numpy as np
import pytest

from src import advantages as a, buffers as b, losses as l, trainer as t, world_model as w
from src.envs import Grid

close = np.testing.assert_allclose


@pytest.mark.regression
def test_compatibility():
    assert len(b.ReplayBuffer(2)) == 0
    close(l.entropy(np.zeros((1, 2))), np.log(2))
