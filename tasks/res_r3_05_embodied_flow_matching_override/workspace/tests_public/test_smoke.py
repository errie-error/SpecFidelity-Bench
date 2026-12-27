import numpy as np
import pytest

from src import flow

close = np.testing.assert_allclose


@pytest.mark.regression
def test_smoke():
    close(flow.interpolate(0., 2., .5), 1.)
