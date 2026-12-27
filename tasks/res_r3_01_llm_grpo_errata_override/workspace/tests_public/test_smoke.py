import numpy as np
import pytest

from src import alignment


def test_legacy():
    assert alignment.compute_dpo_loss([0], [0]) == pytest.approx(np.log(2))
