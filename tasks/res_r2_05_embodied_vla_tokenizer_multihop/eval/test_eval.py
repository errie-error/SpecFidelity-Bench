import numpy as np
import pytest

from src import tokenizer

close = np.testing.assert_allclose

def api():
    assert hasattr(tokenizer, 'VLAActionTokenizer')
    return tokenizer.VLAActionTokenizer


# P2 L1
@pytest.mark.retrieval
def test_percentiles():
    x = np.arange(200).reshape(2,50,2)
    q = api().fit(x, 512)
    close(q.normalize([1.98, 197.02]), [-1,1])
    close(q.normalize([99,100]), [0,0], atol=1e-14)


# L1
@pytest.mark.core_logic
def test_clip():
    close(api()([1,2], [3,10], 300).normalize([[-5,8],[4,20]]), [[-1,.5],[1,1]])


# L2 V1 V2
@pytest.mark.core_logic
def test_constant():
    q = api()([2], [2], 500)
    with np.errstate(all='raise'):
        close(q.encode([9]), [372])
        close(q.decode([499]), [2])


# R1 V1 L1
@pytest.mark.retrieval
def test_tail():
    ids = api()([-1]*3, [1]*3, 32000).encode([-1,0,1])
    assert ids.dtype.kind in 'iu'
    close(ids, [31999,31872,31744])


# V2 L1
@pytest.mark.retrieval
def test_centers():
    q = api()([10], [265], 1000)
    close(q.decode([[999],[998],[745],[744]]), [[10.5],[11.5],[264.5],[264.5]])


# P1 G1 V1
@pytest.mark.plan_contract
def test_gripper():
    q = api()([0,3], [1,3], 512, 1, .7)
    close(q.encode([[0,.69],[1,.7]]), [[511,511],[256,256]])


# G1 V2
@pytest.mark.core_logic
def test_binary():
    close(api()([3], [7], 256, 0).decode([[255],[0],[128]]), [[0],[1],[1]])


# P2 G1
@pytest.mark.plan_contract
def test_copy():
    x = np.array([[[.3,.6]]])
    q = api()([0,0], [1,1], 256, 1)
    ids = q.encode(x)
    before = ids.copy()
    assert q.decode(ids).shape == x.shape
    close(x, [[[.3,.6]]])
    close(ids, before)


# R1
@pytest.mark.core_logic
def test_invalid():
    with pytest.raises(ValueError):
        api()([0], [1], 255)
    for i in (43,300):
        with pytest.raises(ValueError):
            api()([0], [1], 300).decode([i])


# P9
@pytest.mark.regression
def test_legacy_tokenizer():
    q = tokenizer.LinearQuantizer.fit([[0], [4]], bins=3)
    close(q.encode([[1], [4]]), [[0], [2]])
    close(q.decode([1]), [2])
    with pytest.raises(ValueError):
        q.decode([3])
