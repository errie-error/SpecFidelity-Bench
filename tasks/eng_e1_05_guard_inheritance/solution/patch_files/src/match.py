from .model import Choice


def select(rules, job):
    scopes = job.team.split("/")
    distance = {"/".join(scopes[:n]): len(scopes) - n for n in range(1, len(scopes) + 1)}
    distance["*"] = len(scopes)
    actual = job.tool.split(".")
    best = result = None
    for rule in rules:
        if rule.team not in distance:
            continue
        parts = rule.tool.split(".")
        mode = {"*": 1, "**": 2}.get(parts[-1], 0)
        prefix = parts[:-1] if mode else parts
        if actual[:len(prefix)] != prefix:
            continue
        if mode != 2 and len(actual) != len(prefix) + mode:
            continue
        rank = (distance[rule.team], -len(prefix), mode, rule.effect == "allow")
        if best is None or rank < best:
            best = rank
            result = Choice(rule.effect == "allow", "listed", rule.key)
    return result
