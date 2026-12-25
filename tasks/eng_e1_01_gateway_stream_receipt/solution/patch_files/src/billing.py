"""Provider response adapter; credits are integer micro-units."""
from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class Receipt:
    inputs: int
    outputs: int
    credits: int


def quote(inputs, events):
    generated = 0
    cached = 0
    seen = set()
    for event in events:
        kind = event["kind"]
        if kind == "done":
            break
        if kind == "cache":
            cached = min(inputs, max(cached, event["tokens"]))
        if kind != "delta":
            continue
        if "seq" in event:
            if event["seq"] in seen:
                continue
            seen.add(event["seq"])
        generated += event["tokens"]
    return Receipt(inputs, generated, inputs * 2 - cached + generated * 5)


def render(body):
    """Both regular and buffered streaming backends use this envelope."""
    if "events" in body:
        receipt = quote(body["inputs"], body["events"])
    else:
        outputs = body["outputs"]
        inputs = body["inputs"]
        receipt = Receipt(inputs, outputs, inputs * 2 + outputs * 5)
    return {"text": body["text"], "usage": asdict(receipt)}
