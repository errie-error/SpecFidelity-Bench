import numpy as np
import pytest

from src.alignment import compute_dpo_loss, group_advantages


@pytest.mark.regression
def test_pair():
    assert compute_dpo_loss([1], [1]) == pytest.approx(np.log(2))
    assert group_advantages([1, 2], 2).shape == (2,)
