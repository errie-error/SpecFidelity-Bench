import numpy as np
import pytest

from src import chunking, controller

close = np.testing.assert_allclose


@pytest.mark.regression
def test_smoke():
    close(chunking.ActionChunkEnsembler(1, 1).step([[2]]), [2])
    from src.chunking import ActionChunkEnsembler
    c = controller.Controller(lambda x: [[0.]], ActionChunkEnsembler(1, 1))
    close(c.step(None), [0.])
