from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class AgentResult:
    exit_status: str
    messages: list[dict]
    turns: int
    tools: int
    prompt_tokens: int
    completion_tokens: int
    reasoning_tokens: int
    length_stops: int
    error: str | None = None
    extra: dict = field(default_factory=dict)


class AgentAdapter(ABC):
    name: str

    def describe(self) -> dict:
        return {"adapter": self.name}

    @abstractmethod
    def run(self, task_dir: Path, workspace_dir: Path, prompt_text: str,
            deadline: float) -> AgentResult:
        """Modify only the disposable workspace. Deadline uses time.monotonic()."""
