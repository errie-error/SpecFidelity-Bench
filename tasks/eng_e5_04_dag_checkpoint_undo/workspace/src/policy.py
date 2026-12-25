LIVE = {"pending", "running", "retry"}
GOOD = {"ok", "cached"}


def decide(job, parents, age):
    """Return the action for one scheduling tick."""
    if any(state in LIVE for state in parents.values()):
        return "wait"
    if all(state in GOOD for state in parents.values()):
        return "run"
    return "skip"
