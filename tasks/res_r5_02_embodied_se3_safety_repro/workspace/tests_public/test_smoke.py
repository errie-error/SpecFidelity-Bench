import numpy as np
import pytest

from src import se3, controller

close = np.testing.assert_allclose


@pytest.mark.regression
def test_smoke():
    close(se3.rotation([1,0,0,0]), np.eye(3))
    from src.chunking import ActionChunkEnsembler
    c = controller.Controller(lambda x: [[0.]], ActionChunkEnsembler(1, 1))
    close(c.step(None), [0.])
