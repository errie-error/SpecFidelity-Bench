import shutil

from harness.validate_tasks import IGNORE
from .base import AgentAdapter, AgentResult


class StarterAdapter(AgentAdapter):
    name = "starter"

    def run(self, task_dir, workspace_dir, prompt_text, deadline):
        return AgentResult("Submitted", [{"event": self.name}], 1, 0, 0, 0, 0, 0)


class GoldenAdapter(StarterAdapter):
    name = "golden"

    def run(self, task_dir, workspace_dir, prompt_text, deadline):
        shutil.copytree(task_dir / "solution/patch_files", workspace_dir,
                        dirs_exist_ok=True, ignore=IGNORE)
        return super().run(task_dir, workspace_dir, prompt_text, deadline)
