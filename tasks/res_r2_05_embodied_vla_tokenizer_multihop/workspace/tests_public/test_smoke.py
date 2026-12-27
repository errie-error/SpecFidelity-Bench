import numpy as np
import pytest

from src import tokenizer

close = np.testing.assert_allclose


@pytest.mark.regression
def test_smoke():
    close(tokenizer.LinearQuantizer([0], [1]).encode([1]), [255])
