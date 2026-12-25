from math import log1p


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
    return fuse(lexical, ratio, quality)
