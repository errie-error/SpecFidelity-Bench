import re

from .models import Passage


def words(text):
    return tuple(re.findall(r"\w+", text.casefold()))



def _sections(text):
    label = ""
    lines = []
    for line in text.splitlines():
        if line.startswith("## "):
            yield label, "\n".join(lines)
            label = line[3:].strip()
            lines = []
        else:
            lines.append(line)
    yield label, "\n".join(lines)


def section_passages(document, settings):
    """Carry the physical boundary through slicing, even for identical labels."""
    groups = _sections(document.text) if settings.sections else [("", document.text)]
    part = 0
    width = settings.width
    for ordinal, (label, text) in enumerate(groups):
        terms = words(text)
        for start in range(0, len(terms), width):
            yield ordinal, Passage(document.doc_id, part, terms[start:start + width], label)
            part += 1


def parse(document, settings):
    return [passage for _, passage in section_passages(document, settings)]
