from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    prefix: str = ""
    precision: int = 4


def parse(options):
    prefix = options.get("prefix", "")
    if not isinstance(prefix, str):
        raise ValueError("prefix")
    digits = options.get("precision", 4)
    if type(digits) is not int or not 0 <= digits <= 10:
        raise ValueError("precision")
    return Settings(prefix.strip(), digits)
