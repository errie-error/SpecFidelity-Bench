from math import log1p


def bm25(tf, df, count, length, average):
    """Contribution of one distinct query term to one passage."""
    idf = log1p((count - df + 0.5) / (df + 0.5))
    norm = 1.2 * (0.25 + 0.75 * length / average)
    return idf * tf * 2.2 / (tf + norm)



def fuse(lexical, coverage, quality):
    signal = lexical / (1 + lexical)
    weight = 0.6 if coverage >= 0.5 else 0.8
    relevance = weight * signal + (1 - weight) * coverage
    if quality is None:
        return relevance
    return 0.9 * relevance + 0.1 * quality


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
