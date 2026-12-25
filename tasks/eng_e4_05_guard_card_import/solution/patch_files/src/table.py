from itertools import combinations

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



def _label(value, code):
    if not isinstance(value, str) or not value.strip() or "|" in value:
        raise ValueError(code)
    return value.strip()


def _expand(row):
    if isinstance(row, str):
        rule = parse_row(row)
        return [rule] if rule else []
    if not isinstance(row, dict):
        raise ValueError("format")
    if set(row) != {"group", "team", "tools", "permit"}:
        raise ValueError("schema")
    group = _label(row["group"], "group")
    if group.startswith("#"):
        raise ValueError("group")
    team = _label(row["team"], "team")
    if not isinstance(row["tools"], list) or not row["tools"]:
        raise ValueError("tools")
    tools = dict.fromkeys(_label(tool, "tools") for tool in row["tools"])
    if type(row["permit"]) is not bool:
        raise ValueError("permit")
    effect = "allow" if row["permit"] else "deny"
    return [Rule(f"{group}:{i}", team, tool, effect) for i, tool in enumerate(tools, 1)]


def _snapshot(batch, name):
    rows = batch[name]
    if not isinstance(rows, list):
        raise ValueError(name)
    return {rule.key: rule for row in rows for rule in _expand(row)}


def _item(base, incoming, local):
    if incoming == base:
        return local
    if local == base or local == incoming:
        return incoming
    raise ValueError("conflict")


def _target(rule):
    return rule.team, rule.tool


def _before(positions, a, b):
    if a in positions and b in positions:
        return positions[a] < positions[b]
    return None


def _reorder(slots, local_pos, base, incoming):
    base_pos = {key: i for i, key in enumerate(base)}
    incoming_pos = {key: i for i, key in enumerate(incoming)}
    needs = {key: set() for key in slots}
    for a, b in combinations(slots, 2):
        if _target(slots[a]) != _target(slots[b]):
            continue
        local = _before(local_pos, a, b)
        new = _before(incoming_pos, a, b)
        if local is None:
            direction = new
        elif new is None or new == local:
            direction = local
        else:
            old = _before(base_pos, a, b)
            if old is None:
                raise ValueError("order")
            direction = local if new == old else new
        if direction is not None:
            first, last = (a, b) if direction else (b, a)
            needs[last].add(first)

    # Rescan from the first L3 slot after each emission, including newly freed keys.
    pending = list(slots)
    result = {}
    while pending:
        key = next((k for k in pending if not needs[k]), None)
        if key is None:
            raise ValueError("order")
        pending.remove(key)
        result[key] = slots[key]
        for k in pending:
            needs[k].discard(key)
    return result


def _publish(slots, batch):
    base = _snapshot(batch, "base")
    incoming = _snapshot(batch, "next")
    # Defer writes until all conflicts have been checked. New keys follow next.
    changes = {}
    for key, old in base.items():
        if key not in incoming and key in slots:
            if slots[key] != old:
                raise ValueError("conflict")
            changes[key] = None
    for key, new in incoming.items():
        old, local = base.get(key), slots.get(key)
        if new == old or new == local:
            continue
        if local == old:
            changes[key] = new
        elif local is None or old is None:
            raise ValueError("conflict")
        else:
            target = _item(_target(old), _target(new), _target(local))
            effect = _item(old.effect, new.effect, local.effect)
            changes[key] = Rule(key, *target, effect)
    if "order" in batch:
        local_pos = {key: i for i, key in enumerate(slots)}
    for key, value in changes.items():
        if value is None:
            del slots[key]
        else:
            slots[key] = value
    if "order" in batch:
        return _reorder(slots, local_pos, base, incoming)
    return slots


def load(rows):
    """Apply ordinary writes and offline batches to a fresh ordered table."""
    slots = {}
    for number, text in enumerate(rows, 1):
        try:
            if isinstance(text, dict) and (
                set(text) == {"base", "next"} or
                (set(text) == {"base", "next", "order"} and text["order"] == "merge")
            ):
                slots = _publish(slots, text)
                continue
            expanded = _expand(text)
        except ValueError as exc:
            raise ValueError(f"row {number}: {exc}") from exc
        for rule in expanded:
            slots[rule.key] = rule
    return tuple(slots.values())


def dump(rules):
    return [
        "|".join((rule.key, rule.team, rule.tool, rule.effect))
        for rule in rules
    ]
