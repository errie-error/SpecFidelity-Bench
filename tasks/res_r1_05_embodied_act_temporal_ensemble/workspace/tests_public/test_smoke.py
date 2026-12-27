import numpy as np
import pytest

from src.chunking import ActionChunkEnsembler


@pytest.mark.regression
def test_first_action():
    model = ActionChunkEnsembler(2, 1)
    np.testing.assert_allclose(model.step(np.array([[1], [2]])), [1])
