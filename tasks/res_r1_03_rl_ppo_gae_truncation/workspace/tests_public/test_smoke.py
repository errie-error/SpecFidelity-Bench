import numpy as np
import pytest

from src.advantages import discounted_returns, normalize_advantages


@pytest.mark.regression
def test_rollout():
    np.testing.assert_allclose(discounted_returns([1, 2], .5), [2, 2])
    x = np.ones((2, 1))
    assert normalize_advantages(x, x > 0).shape == x.shape
