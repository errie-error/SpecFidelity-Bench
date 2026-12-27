import numpy as np
import pytest

from src import diffusion

close = np.testing.assert_allclose


@pytest.mark.regression
def test_smoke():
    close(diffusion.linear_schedule(2), [1e-4, .02])
