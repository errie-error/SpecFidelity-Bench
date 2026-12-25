from dataclasses import replace
from math import log1p

from .parser import words


def bm25(tf, df, count, length, average):
    """Contribution of one distinct query term to one passage."""
    idf = log1p((count - df + 0.5) / (df + 0.5))
    norm = 1.2 * (0.25 + 0.75 * length / average)
    return idf * tf * 2.2 / (tf + norm)


def fuse(lexical, coverage, quality):
    return 0.7 * lexical + 0.2 * coverage + 0.1 * (quality or 0.0)


def score(index, passage, query):
    lexical = 0.0
    matches = 0
    for term in query:
        posting = index.postings.get(term, {})
        frequency = posting.get(passage.key, 0)
        if frequency:
            matches += 1
            lexical += bm25(
                frequency, len(posting), len(index.passages),
                len(passage.terms), index.average_length,
            )
    ratio = matches / len(query) if query else 0.0
    quality = index.documents[passage.doc_id].quality
    base = fuse(lexical, ratio, quality)
    if not index.settings.sections or not query:
        return base
    title = set(words(passage.label))
    return base + 0.35 * len(title.intersection(query)) / len(query)


def nominate(index, query, hits):
    """Fold visible hits in retrieval order, keeping the first best lead per section."""
    visible = set()
    evidence = {}
    leads = {}
    for section, hit in hits:
        key = hit.doc_id, hit.part
        matched = {term for term in query if key in index.postings.get(term, {})}
        visible.update(matched)
        evidence.setdefault(section, set()).update(matched)
        if section not in leads or hit.score > leads[section][0].score:
            leads[section] = hit, len(matched)

    threshold = min(2, len(visible))
    for section, terms in evidence.items():
        if len(terms) >= threshold:
            lead, covered = leads[section]
            bonus = 0.2 * (len(terms) - covered) / len(query)
            yield replace(lead, score=lead.score + bonus)
