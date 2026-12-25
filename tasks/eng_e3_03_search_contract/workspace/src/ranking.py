from operator import attrgetter


def rank(hits, limit=10):
    """Best passages first. Ties retain the incoming order."""
    if limit < 0:
        raise ValueError("limit")
    return sorted(hits, key=attrgetter("score"), reverse=True)[:limit]
