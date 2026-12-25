from dataclasses import dataclass


@dataclass(frozen=True)
class Document:
    doc_id: str
    text: str
    group: str = "public"
    quality: float | None = None

    def __post_init__(self):
        if not isinstance(self.doc_id, str) or not self.doc_id:
            raise ValueError("doc_id")
        if not isinstance(self.text, str):
            raise ValueError("text")
        if not isinstance(self.group, str) or not self.group:
            raise ValueError("group")
        if self.quality is not None and not 0 <= self.quality <= 1:
            raise ValueError("quality")


@dataclass(frozen=True)
class Passage:
    doc_id: str
    part: int
    terms: tuple[str, ...]
    label: str = ""

    @property
    def key(self):
        return self.doc_id, self.part


@dataclass(frozen=True)
class Hit:
    doc_id: str
    part: int
    score: float
    snippet: str
    label: str = ""
