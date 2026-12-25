"""Normalize manifest options at the execution boundary."""


def natural(value, field):
    if type(value) is not int or value < 0:
        raise ValueError(field)
    return value


def settings(options):
    options = options or {}
    return {
        "retries": natural(options.get("retries", 0), "retries"),
        "cache": bool(options.get("cache", True)),
    }
