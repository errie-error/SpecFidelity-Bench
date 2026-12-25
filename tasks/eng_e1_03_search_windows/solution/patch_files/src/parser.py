import re

from .models import Passage


STOP = {"a", "an", "the", "of", "and"}


def words(text):
    return tuple(t for t in re.findall(r"\w+", text.casefold()) if t not in STOP)


def parse(document, settings):
    parts = []
    width = settings.width
    for paragraph in re.split(r"\n[ \t]*\n", document.text.replace("\r\n", "\n")):
        terms = words(paragraph)
        for start in range(0, len(terms), max(1, width - 1)):
            parts.append(Passage(document.doc_id, len(parts), terms[start:start + width]))
            if start + width >= len(terms):
                break
    return parts
