import pytest
from math import log
from src.models import Document
from src.service import Search
from src.scoring import fuse


@pytest.mark.plan_contract
def test_cutover():
    assert fuse(3, 0.5, None) == pytest.approx(0.65)
    assert fuse(1, 1, None) == pytest.approx(0.7)


@pytest.mark.retrieval
def test_low_band():
    assert fuse(4, 0.499, None) == pytest.approx(0.8 * 0.8 + 0.2 * 0.499)


@pytest.mark.retrieval
def test_rating_presence():
    assert fuse(1, 0.25, 0) == pytest.approx(0.405)
    assert fuse(1, 0.25, None) == pytest.approx(0.45)
    assert fuse(1, 0.25, 0.8) == pytest.approx(0.485)


@pytest.mark.plan_contract
def test_precision():
    assert fuse(2, 0.8, 1) == pytest.approx(0.748, abs=1e-12)
    assert fuse(6, 1, 0) == pytest.approx(0.9 * (0.6 * 6 / 7 + 0.4), abs=1e-12)


@pytest.mark.core_logic
def test_aggregate_first():
    engine = Search.build([Document("d", "sea sky")])
    hit, = engine.search("sea SEA sky star dust")
    x = 2 * log(4 / 3)
    assert hit.score == pytest.approx(0.6 * x / (1 + x) + 0.2, abs=1e-12)


@pytest.mark.regression
def test_global_statistics():
    engine = Search.build([Document("d", "star"), Document("p", "dust", "team")])
    hit, = engine.search("star", group="public")
    assert hit.score == pytest.approx(0.6 * log(2) / (1 + log(2)) + 0.4)
    assert engine.search("star", group="team") == []

@pytest.mark.plan_contract
def test_low_band_precision():
    # x=2, coverage=1/4：两条评级路径均产生超过五位的小数。
    relevance = 0.8 * (2 / 3) + 0.2 * 0.25
    assert fuse(2, 0.25, None) == pytest.approx(relevance, abs=1e-12)
    assert fuse(2, 0.25, 0.1234567) == pytest.approx(
        0.9 * relevance + 0.1 * 0.1234567, abs=1e-12,
    )


@pytest.mark.core_logic
def test_rated_low_band_search():
    engine = Search.build([Document("d", "sea", quality=0.25)])
    hit, = engine.search("sea sea sky dust rain")
    x = log(4 / 3)
    expected = 0.9 * (0.8 * x / (1 + x) + 0.2 / 4) + 0.025
    assert hit.score == pytest.approx(expected, abs=1e-12)
    assert hit.score == pytest.approx(fuse(x, 0.25, 0.25), abs=1e-12)
