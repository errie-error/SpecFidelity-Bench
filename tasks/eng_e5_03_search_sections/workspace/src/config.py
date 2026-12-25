from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    width: int = 32

    def __post_init__(self):
        if type(self.width) is not int or self.width < 1:
            raise ValueError("width")

    @classmethod
    def load(cls, options):
        """Read known options, ignoring unrelated application settings."""
        return cls(width=options.get("width", 32))

    def export(self):
        return {"width": self.width}
