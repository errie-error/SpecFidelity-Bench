import numpy as np
import pytest

from src import decoding, cache, tensor_ops


def test_legacy():
    assert decoding.generate(lambda _: [0., 1.], [], 1) == [1]
