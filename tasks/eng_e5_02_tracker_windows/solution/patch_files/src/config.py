from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    prefix: str = ""
    precision: int = 4
    window: int = 0
    lateness: int = 0


def parse(options):
    prefix = options.get("prefix", "")
    if not isinstance(prefix, str):
        raise ValueError("prefix")
    digits = options.get("precision", 4)
    if type(digits) is not int or not 0 <= digits <= 10:
        raise ValueError("precision")
    width = options.get("window", 0)
    if type(width) is not int or width < 0:
        raise ValueError("window")
    lateness = options.get("lateness", 0)
    if type(lateness) is not int or lateness < 0 or (lateness and not width):
        raise ValueError("lateness")
    return Settings(prefix.strip(), digits, width, lateness)
