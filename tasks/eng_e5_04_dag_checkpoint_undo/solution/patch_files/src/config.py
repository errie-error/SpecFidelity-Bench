"""Normalize manifest options at the execution boundary."""


def natural(value, field):
    if type(value) is not int or value < 0:
        raise ValueError(field)
    return value


def undo_policy(spec):
    """None distinguishes a legacy operator from a receipt with no retries."""
    if isinstance(spec, dict):
        return spec["op"], natural(spec["retries"], "undo.retries")
    return spec, None


def settings(options):
    options = options or {}
    rollback = options.get("rollback", False)
    if type(rollback) is not bool:
        raise ValueError("rollback")
    return {
        "rollback": rollback,
        "retries": natural(options.get("retries", 0), "retries"),
        "cache": bool(options.get("cache", True)),
    }
