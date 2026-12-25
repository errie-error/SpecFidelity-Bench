from math import isfinite

from .models import Hit


def rank(hits, limit=10):
    if type(limit) is not int or not 0 <= limit <= 100:
        raise ValueError("limit")

    winners = {}
    for i, hit in enumerate(hits):
        if not isinstance(hit, Hit):
            raise TypeError(f"hit:{i}")
        if type(hit.doc_id) is not str or not hit.doc_id.strip():
            raise ValueError(f"id:{i}")
        if type(hit.part) is not int or hit.part < 0:
            raise ValueError(f"part:{i}")
        if type(hit.score) is not int and (
            type(hit.score) is not float or not isfinite(hit.score)
        ):
            raise ValueError(f"score:{i}")

        key = (-round(hit.score, 6), hit.doc_id, hit.part)
        if hit.doc_id not in winners or key < winners[hit.doc_id][0]:
            winners[hit.doc_id] = key, hit

    ordered = sorted(winners.values(), key=lambda pair: pair[0])
    return [hit for _, hit in ordered[:limit]]
