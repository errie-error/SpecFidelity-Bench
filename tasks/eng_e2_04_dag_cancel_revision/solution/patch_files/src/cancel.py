from .policy import LIVE


def cancel(graph, states, target):
    """Apply operator cancellation and return the changed node names."""

    if target not in graph.jobs:
        raise ValueError("UNKNOWN")
    reached = set()
    changed = []
    for node in graph.order:
        if node != target:
            if graph.jobs[node].get("shield") or reached.isdisjoint(graph.parents[node]):
                continue
        state = states[node]
        if state in LIVE:
            states[node] = "draining" if state == "running" else "cancelled"
            changed.append(node)
        elif state not in ("draining", "cancelled"):
            continue
        reached.add(node)
    return changed
