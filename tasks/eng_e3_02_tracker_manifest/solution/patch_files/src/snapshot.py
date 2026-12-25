import json
import math
import os
import tempfile
from pathlib import Path


def save(path, payload):
    if type(payload) is not dict or payload.keys() != {"run", "metrics"}:
        raise ValueError("schema")
    run = payload["run"]
    if type(run) is not str or not run.strip():
        raise ValueError("run")
    metrics = payload["metrics"]
    if type(metrics) is not dict or any(type(k) is not str or not k.strip() for k in metrics):
        raise ValueError("metrics")
    for value in metrics.values():
        if type(value) is int or (type(value) is float and math.isfinite(value)):
            continue
        raise ValueError("value")
    data = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    data = (data + "\n").encode("utf-8")
    target = Path(path)
    try:
        if target.read_bytes() == data:
            return False
    except FileNotFoundError:
        pass
    tmp = tempfile.NamedTemporaryFile(dir=target.parent, delete=False)
    try:
        with tmp:
            tmp.write(data)
        os.replace(tmp.name, target)
    finally:
        Path(tmp.name).unlink(missing_ok=True)
    return True


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))
