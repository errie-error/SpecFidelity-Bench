from .policy import LIVE


def cancel(graph, states, target):
    """Apply operator cancellation and return the changed node names."""
    changed = []
    for node in [target, *graph.descendants(target)]:
        if states[node] in LIVE:
            states[node] = "cancelled"
            changed.append(node)
    return changed
