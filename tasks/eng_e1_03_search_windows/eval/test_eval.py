import pytest
from src.config import Settings
from src.models import Document, Passage
from src.parser import parse, words
from src.service import Search


@pytest.mark.retrieval
def test_whole_tokens():
    assert words("A an THE of AnD Straße, THEME a_b 3 Straße") == ("strasse", "theme", "a_b", "3", "strasse")


@pytest.mark.retrieval
def test_paragraphs():
    doc = Document("p", "red\r\nblue\r\n \t\r\nof\n\n\nEast")
    assert parse(doc, Settings(7)) == [Passage("p", 0, ("red", "blue")), Passage("p", 1, ("east",))]


@pytest.mark.core_logic
def test_short_tail():
    parts = parse(Document("x", "one the two three four of five"), Settings(4))
    assert [p.terms for p in parts] == [("one","two","three","four"), ("four","five")]


@pytest.mark.core_logic
def test_exact_end():
    parts = parse(Document("x", "b c d e f"), Settings(3))
    assert [p.terms for p in parts] == [("b","c","d"), ("d","e","f")]


@pytest.mark.plan_contract
def test_empty_and_unit():
    assert parse(Document("x", "the and !"), Settings(1)) == []
    assert parse(Document("x", "b a b"), Settings(1)) == [Passage("x", 0, ("b",)), Passage("x", 1, ("b",))]


@pytest.mark.regression
def test_query_alignment():
    engine = Search.build([Document("x", "North-east")])
    assert engine.search("THE east") == engine.search("EAST")
    assert engine.search("north")[0].snippet == "north east"

@pytest.mark.retrieval
def test_windows_indented_break():
    doc = Document("w", "Red\r\nblue\r\n \t \r\nGreen")
    assert parse(doc, Settings(8)) == [
        Passage("w", 0, ("red", "blue")), Passage("w", 1, ("green",)),
    ]


@pytest.mark.retrieval
def test_nbsp_is_not_indentation():
    doc = Document("n", "Red\n \u00a0\t\nblue")
    assert parse(doc, Settings(8)) == [Passage("n", 0, ("red", "blue"))]
