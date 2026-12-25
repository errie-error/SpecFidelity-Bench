LIVE = {"pending", "running", "retry"}
GOOD = {"ok", "cached"}


def decide(job, parents, age):
    """Return the action for one scheduling tick."""

    timeout = job.get("timeout")
    if timeout is not None and age >= timeout:
        return "timeout"
    values = parents.values()
    if any(s in LIVE for s in values):
        return "wait"
    when = job.get("when", "success")
    if when == "settled":
        return "run"
    if when == "failure":
        return "run" if "failed" in values else "skip"
    return "run" if all(s in GOOD for s in values) else "skip"
