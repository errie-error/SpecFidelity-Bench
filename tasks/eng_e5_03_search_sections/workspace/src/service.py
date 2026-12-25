from .config import Settings
from .index import Index
from .ranking import rank
from .store import dump, read_lines, restore


class Search:
    def __init__(self, index):
        self.index = index

    @classmethod
    def build(cls, documents, options=None):
        settings = Settings.load(options or {})
        return cls(Index(documents, settings))

    @classmethod
    def open(cls, snapshot):
        return cls(restore(snapshot))

    def snapshot(self):
        return dump(self.index)

    def import_lines(self, lines):
        self.index.apply(read_lines(lines))
        return self.index.stats()

    def delete_group(self, group):
        ids = [
            doc.doc_id for doc in self.index.documents.values()
            if doc.group == group
        ]
        self.index.apply(ids)
        return len(ids)

    def search(self, text, group=None, limit=10):
        return rank(self.index.candidates(text, group), limit)

    def batch(self, texts, group=None, limit=10):
        return [self.search(text, group, limit) for text in texts]
