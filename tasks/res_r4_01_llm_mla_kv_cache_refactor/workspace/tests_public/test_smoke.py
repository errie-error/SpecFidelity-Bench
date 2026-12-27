import numpy as np
import pytest

from src import attention, cache


def test_legacy():
    assert cache.KVCache(2).positions(0).size == 0
    assert attention.rope(np.ones((1, 2)), [0]).shape == (1, 2)
