"""Provider response adapter; credits are integer micro-units."""
from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class Receipt:
    inputs: int
    outputs: int
    credits: int


def quote(inputs, events):
    generated = 0
    for event in events:
        if event["kind"] == "delta":
            generated += event["tokens"]
    return Receipt(inputs, generated, inputs * 2 + generated * 5)


def render(body):
    """Both regular and buffered streaming backends use this envelope."""
    if "events" in body:
        receipt = quote(body["inputs"], body["events"])
    else:
        outputs = body["outputs"]
        inputs = body["inputs"]
        receipt = Receipt(inputs, outputs, inputs * 2 + outputs * 5)
    return {"text": body["text"], "usage": asdict(receipt)}
