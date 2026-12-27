import numpy as np
import pytest

from src import advantages as a, buffers as b, losses as l, trainer as t, world_model as w
from src.envs import Grid

close = np.testing.assert_allclose


@pytest.mark.regression
def test_compatibility():
    close(l.value_loss(np.array([2.]), np.zeros(1)), 2)
