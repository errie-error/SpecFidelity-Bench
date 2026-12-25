from .model import Rule


def parse_row(text):
    """Read one legacy card. Blank cards and annotations have no effect."""
    line = text.strip()
    if not line or line.startswith("#"):
        return None
    parts = [part.strip() for part in line.split("|")]
    if len(parts) != 4 or not all(parts):
        raise ValueError("columns")
    key, team, tool, effect = parts
    effect = {"Y": "allow", "N": "deny"}.get(effect, effect)
    if effect not in ("allow", "deny"):
        raise ValueError("effect")
    return Rule(key, team, tool, effect)


def load(rows):
    """A corrected card replaces the original in its existing slot."""
    slots = {}
    for number, text in enumerate(rows, 1):
        try:
            rule = parse_row(text)
        except ValueError as exc:
            raise ValueError(f"row {number}: {exc}") from exc
        if rule:
            slots[rule.key] = rule
    return tuple(slots.values())


def dump(rules):
    return [
        "|".join((rule.key, rule.team, rule.tool, rule.effect))
        for rule in rules
    ]
