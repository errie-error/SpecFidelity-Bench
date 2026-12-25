import json
from dataclasses import asdict

from .config import Settings
from .index import Index
from .models import Document


def dump(index):
    payload = {
        "version": 1,
        "options": index.settings.export(),
        "documents": [asdict(d) for d in index.documents.values()],
    }
    return json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def restore(snapshot):
    payload = json.loads(snapshot)
    if payload["version"] != 1:
        raise ValueError("version")
    settings = Settings.load(payload.get("options", {}))
    documents = (Document(**row) for row in payload["documents"])
    return Index(documents, settings)


def read_lines(lines):
    """Import newline-delimited document records with line diagnostics."""
    for number, line in enumerate(lines, 1):
        if not line.strip():
            continue
        try:
            yield Document(**json.loads(line))
        except (TypeError, ValueError) as exc:
            raise ValueError(f"record:{number}") from exc
