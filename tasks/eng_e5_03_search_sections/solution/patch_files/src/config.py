from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    width: int = 32
    sections: bool = False
    diverse: bool = False

    def __post_init__(self):
        if type(self.width) is not int or self.width < 1:
            raise ValueError("width")
        if type(self.sections) is not bool:
            raise ValueError("sections")
        if type(self.diverse) is not bool or (self.diverse and not self.sections):
            raise ValueError("diverse")

    @classmethod
    def load(cls, options):
        """Read known options, ignoring unrelated application settings."""
        return cls(options.get("width", 32), options.get("sections", False),
                   options.get("diverse", False))

    def export(self):
        options = {"width": self.width}
        if self.sections:
            options["sections"] = True
        if self.diverse:
            options["diverse"] = True
        return options
