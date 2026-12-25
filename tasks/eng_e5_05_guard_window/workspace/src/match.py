from .model import Choice


def select(rules, job):
    """Return the first exact match, or None for an unlisted operation."""
    for rule in rules:
        if rule.team == job.team and rule.tool == job.tool:
            return Choice(rule.effect == "allow", "listed", rule.key)
    return None
