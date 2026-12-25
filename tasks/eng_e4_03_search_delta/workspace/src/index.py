from collections import Counter

from .config import Settings
from .models import Document, Hit
from .parser import parse, words
from .scoring import score


class Index:
    """In-memory passage index. Treat published mappings as read-only."""

    def __init__(self, documents=(), settings=None):
        self.settings = settings if settings is not None else Settings()
        self._build({doc.doc_id: doc for doc in documents})

    def _build(self, documents):
        passages = {}
        postings = {}
        length = 0
        for doc in documents.values():
            for passage in parse(doc, self.settings):
                passages[passage.key] = passage
                length += len(passage.terms)
                for term, frequency in Counter(passage.terms).items():
                    postings.setdefault(term, {})[passage.key] = frequency

        self.documents = documents
        self.passages = passages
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
