from collections import Counter
from copy import copy
from dataclasses import replace

from .config import Settings
from .models import Document, Hit
from .parser import parse, words
from .scoring import score


def _alignment(old, new):
    """Best suffix plan: negative coverage, drift, then (new, old) pairs."""
    below = [(0, 0, ())] * (len(new) + 1)
    for s in reversed(range(len(old))):
        row = below.copy()
        for d in reversed(range(len(new))):
            row[d] = min(below[d], row[d + 1])
            if (old[s].terms, old[s].label) == (new[d].terms, new[d].label):
                cost, drift, pairs = below[d + 1]
                match = (cost - 1, drift + abs(s - d), ((d, s),) + pairs)
                row[d] = min(row[d], match)
        below = row
    return {d: old[s] for d, s in below[0][2]}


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

    def apply(self, changes, *, align=False):
        """Apply Documents and deletion ids in order, then publish a new generation."""
        documents = self.documents.copy()
        for item in changes:
            if isinstance(item, Document):
                documents[item.doc_id] = item
            elif isinstance(item, str):
                documents.pop(item, None)
            else:
                raise TypeError("change")

        if list(documents.items()) == list(self.documents.items()):
            return

        # Resolve even cycles and copies against the same committed generation.
        sources = {}
        for doc in self.documents.values():
            sources.setdefault(doc.text, doc.doc_id)
        by_doc = {}
        for passage in self.passages.values():
            by_doc.setdefault(passage.doc_id, []).append(passage)

        passages = {}
        length = 0
        additions = {}
        targets = {}
        for key, doc in documents.items():
            source = sources.get(doc.text)
            if key in self.documents and self.documents[key].text == doc.text:
                source = key
            if source is not None:
                targets.setdefault(source, []).append(key)
                for original in by_doc.get(source, ()):
                    row = original if key == source else replace(original, doc_id=key)
                    passages[row.key] = row
                    length += len(row.terms)
                continue

            parsed = parse(doc, self.settings)
            selected = _alignment(by_doc.get(key, ()), parsed) if align else None
            for row in parsed:
                previous = selected.get(row.part) if align else self.passages.get(row.key)
                if align and previous is not None and previous.part != row.part:
                    row = replace(row, terms=previous.terms)
                if previous == row:
                    row = previous
                passages[row.key] = row
                length += len(row.terms)
                for term, count in Counter(row.terms).items():
                    additions.setdefault(term, {})[row.key] = count

        positions = {key: i for i, key in enumerate(passages)}
        postings = {}
        for term in dict.fromkeys([*self.postings, *additions]):
            old = self.postings.get(term, {})
            merged = {
                (target, part): frequency
                for (source, part), frequency in old.items()
                for target in targets.get(source, ())
            }
            merged.update(additions.get(term, {}))
            if merged:
                ordered = {k: merged[k] for k in sorted(merged, key=positions.get)}
                postings[term] = old if list(old.items()) == list(ordered.items()) else ordered

        self.documents = documents
        self.passages = passages
        self.postings = postings
        self.total_length = length

    def candidates(self, text, group=None):
        """Collect in first matching query term / posting order."""
        # A shallow snapshot pins the immutable mappings and length at first next().
        view = copy(self)
        query = tuple(dict.fromkeys(words(text)))
        keys = dict.fromkeys(
            key
            for term in query
            for key in view.postings.get(term, {})
        )
        for key in keys:
            passage = view.passages[key]
            doc = view.documents[passage.doc_id]
            if group is not None and doc.group != group:
                continue
            yield Hit(
                doc.doc_id,
                passage.part,
                score(view, passage, query),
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
