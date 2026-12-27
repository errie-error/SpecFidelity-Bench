import numpy as np
import pytest

from src import attention


def test_legacy():
    assert attention.rope(np.ones((1, 2)), [0]).shape == (1, 2)
