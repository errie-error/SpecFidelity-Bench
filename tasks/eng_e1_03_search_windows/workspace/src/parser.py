import re

from .models import Passage


def words(text):
    return tuple(re.findall(r"\w+", text.casefold()))


def parse(document, settings):
    terms = words(document.text)
    width = settings.width
    return [
        Passage(document.doc_id, part, terms[start:start + width])
        for part, start in enumerate(range(0, len(terms), width))
    ]
