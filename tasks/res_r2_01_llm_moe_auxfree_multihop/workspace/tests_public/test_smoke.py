import numpy as np
import pytest

from src import routing


def test_legacy():
    assert routing.route(np.ones((1, 2)), 1)[0].item() == 0
