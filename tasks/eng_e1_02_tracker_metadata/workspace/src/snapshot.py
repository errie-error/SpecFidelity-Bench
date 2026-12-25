import json
from pathlib import Path


def save(path, payload):
    """Write the run manifest. Return whether a write took place."""
    text = json.dumps(payload, indent=2)
    Path(path).write_text(text, encoding="utf-8")
    return True


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))
