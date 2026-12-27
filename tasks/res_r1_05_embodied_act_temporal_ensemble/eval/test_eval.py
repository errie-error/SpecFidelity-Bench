import numpy as np
import pytest

from src.chunking import ActionChunkEnsembler, ReplayChunkQueue


# A1 B1
@pytest.mark.retrieval
def test_oldest():
    model = ActionChunkEnsembler(3, 1, m=np.log(2))
    model.step([[1], [2], [3]])
    model.step([[4], [5], [6]])
    np.testing.assert_allclose(model.step([[7], [8], [9]]), [(12+10+7)/7])


# B1 A1
@pytest.mark.core_logic
def test_expire():
    model = ActionChunkEnsembler(2, 1, m=0)
    model.step([[1], [20]])
    model.step([[8], [4]])
    np.testing.assert_allclose(model.step([[0], [2]]), [2])


# A1 R1 B1
@pytest.mark.retrieval
def test_stride():
    model = ActionChunkEnsembler(4, 1, q=2, m=np.log(3))
    model.step([[1], [2], [3], [4]])
    np.testing.assert_allclose(model.step(), [2])
    model.step([[5], [8], [7], [6]])
    np.testing.assert_allclose(model.step(), [5])


# R1
@pytest.mark.core_logic
def test_gap():
    model = ActionChunkEnsembler(1, 1, q=2)
    model.step([[1]])
    assert model.step() is None
    np.testing.assert_allclose(model.step([[2]]), [2])


# T1 A1 B1
@pytest.mark.retrieval
def test_default():
    model = ActionChunkEnsembler(2, 2)
    model.step([[0, 0], [0, 2]])
    w = np.exp(-.01)
    np.testing.assert_allclose(model.step([[3, 0], [1, 1]]), np.array([3*w, 2])/(1+w))


# P1
@pytest.mark.plan_contract
def test_reset():
    model = ActionChunkEnsembler(3, 1, q=2)
    model.step([[1], [2], [3]])
    model.reset()
    np.testing.assert_allclose(model.step([[7], [8], [9]]), [7])


# R2 P1
@pytest.mark.plan_contract
def test_snapshot():
    a, b = [ActionChunkEnsembler(2, 1, q=2) for _ in range(2)]
    x = np.array([[1.], [2.]])
    a.step(x)
    np.testing.assert_array_equal(x, [[1], [2]])
    x[:] = 9
    b.step(x)
    np.testing.assert_allclose(a.step(), [2])


# R2
@pytest.mark.core_logic
def test_invalid():
    model = ActionChunkEnsembler(2, 1)
    for bad in ([[1+2j]], np.array([[1+2j], [3]]),
                np.array([[1 + 2j], [0]], dtype=object),
                np.array([[np.complex128(1 + 2j)], [0]], dtype=object),
                [1, 2], [[1]], [[1, 2], [3, 4]], [[1], [np.nan]], [[np.inf], [1]]):
        with pytest.raises(ValueError):
            model.step(bad)
    np.testing.assert_allclose(model.step([[5], [1]]), [5])


# R1 R2
@pytest.mark.plan_contract
def test_schedule():
    model = ActionChunkEnsembler(2, 1, q=2)
    with pytest.raises(ValueError):
        model.step()
    model.step([[1], [2]])
    with pytest.raises(ValueError):
        model.step([[3], [4]])
    np.testing.assert_allclose(model.step(), [2])


# T1
@pytest.mark.retrieval
def test_parameters():
    for args in [(0, 1), (2, -1), (2, 1, 0), (1.5, 1), (1, 1, 1, -.1), (1, 1, 1, np.inf)]:
        with pytest.raises(ValueError):
            ActionChunkEnsembler(*args)


# P1
@pytest.mark.regression
def test_queue():
    queue = ReplayChunkQueue()
    x = np.array([[1], [2]])
    queue.push(x)
    x[:] = 0
    queue.push([[3]])
    assert [queue.pop().item() for _ in range(2)] == [1, 2]
    queue.reset()
    with pytest.raises(IndexError):
        queue.pop()
