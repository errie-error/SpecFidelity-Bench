from collections import Counter

from .config import Settings
from .models import Document, Hit
from .parser import section_passages, words
from .scoring import nominate, score


def _select(pool):
    owners = {}
    for hit in pool:
        owners.setdefault(hit.snippet, set()).add(hit.doc_id)
    shared = [text for text, docs in owners.items() if len(docs) > 1]
    conflicts = {text: 1 << i for i, text in enumerate(shared)}

    # Within each document only the best offer for each conflict mask matters.
    # Earlier nominations have more significant bits, so maximizing the last
    # component breaks equal-size ties by the earliest differing nomination.
    offers = {}
    for i, hit in enumerate(pool):
        choices = offers.setdefault(hit.doc_id, {})
        mask = conflicts.get(hit.snippet, 0)
        value = round(hit.score * 1_000_000), 1 << (len(pool) - i - 1)
        if mask not in choices or value > choices[mask]:
            choices[mask] = value

    # One stage per book. State keys contain only cross-book duplicates.
    best = {0: (0, 0, 0)}
    for choices in offers.values():
        updated = best.copy()
        for used, (size, total, selected) in best.items():
            for mask, (units, bit) in choices.items():
                if used & mask:
                    continue
                proposal = (size + 1, total + units, selected | bit)
                key = used | mask
                if key not in updated or proposal > updated[key]:
                    updated[key] = proposal
        best = updated

    chosen = max(best.values())[2]
    for i, hit in enumerate(pool):
        if chosen & (1 << (len(pool) - i - 1)):
            yield hit


class Index:
    """In-memory passage index. Treat published mappings as read-only."""

    def __init__(self, documents=(), settings=None):
        self.settings = settings if settings is not None else Settings()
        self._build({doc.doc_id: doc for doc in documents})

    def _build(self, documents):
        passages = {}
        sections = {}
        postings = {}
        length = 0
        for doc in documents.values():
            for ordinal, passage in section_passages(doc, self.settings):
                passages[passage.key] = passage
                if self.settings.diverse:
                    sections[passage.key] = doc.doc_id, ordinal
                length += len(passage.terms)
                counts = Counter(passage.terms)
                if self.settings.sections:
                    counts.update(dict.fromkeys(words(passage.label), 1))
                for term, frequency in counts.items():
                    postings.setdefault(term, {})[passage.key] = frequency

        self.documents = documents
        self.passages = passages
        self._sections = sections
        self.postings = postings
        self.total_length = length

    @property
    def average_length(self):
        if not self.passages:
            return 0.0
        return self.total_length / len(self.passages)

    def stats(self):
        return {
            "documents": len(self.documents),
            "passages": len(self.passages),
            "terms": len(self.postings),
            "tokens": self.total_length,
        }

    def apply(self, changes):
        """Apply Documents and deletion ids in order, then rebuild."""
        documents = self.documents.copy()
        for item in changes:
            if isinstance(item, Document):
                documents[item.doc_id] = item
            elif isinstance(item, str):
                documents.pop(item, None)
            else:
                raise TypeError("change")
        self._build(documents)

    def candidates(self, text, group=None):
        """Collect in first matching query term / posting order."""
        query = tuple(dict.fromkeys(words(text)))
        hits = self._hits(query, group)
        if not self.settings.diverse:
            yield from hits
            return
        labeled = ((self._sections[hit.doc_id, hit.part], hit) for hit in hits)
        yield from _select(list(nominate(self, query, labeled)))

    def _hits(self, query, group):
        keys = dict.fromkeys(
            key
            for term in query
            for key in self.postings.get(term, {})
        )
        for key in keys:
            passage = self.passages[key]
            doc = self.documents[passage.doc_id]
            if group is not None and doc.group != group:
                continue
            yield Hit(
                doc.doc_id,
                passage.part,
                score(self, passage, query),
                " ".join(passage.terms),
                passage.label,
            )

    def vocabulary(self, prefix="", limit=10):
        """Autocomplete by global passage frequency, then spelling."""
        if limit < 0:
            raise ValueError("limit")
        prefix = prefix.casefold()
        matches = [
            (term, len(posting))
            for term, posting in self.postings.items()
            if term.startswith(prefix)
        ]
        return sorted(matches, key=lambda row: (-row[1], row[0]))[:limit]
