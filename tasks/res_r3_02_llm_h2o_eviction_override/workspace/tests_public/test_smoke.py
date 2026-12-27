import numpy as np
import pytest

from src import cache


def test_legacy():
    assert cache.KVCache(2).positions(0).size == 0
