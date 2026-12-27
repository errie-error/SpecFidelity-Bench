"""Native CLI runs with network access and an explicit filesystem allowlist."""
import hashlib
import os
from pathlib import Path
import shlex
import shutil
import signal
import subprocess
import sys
import tempfile
import time

from .base import AgentAdapter, AgentResult


def sandbox(argv, workspace, prompt):
    cmd = ["bwrap", "--unshare-all", "--share-net", "--die-with-parent",
           "--cap-drop", "ALL", "--ro-bind", "/usr", "/usr", "--dev", "/dev",
           "--proc", "/proc", "--tmpfs", "/tmp", "--symlink", "usr/bin", "/bin",
           "--symlink", "usr/lib", "/lib", "--symlink", "usr/lib64", "/lib64"]
    for name in ("/etc/resolv.conf", "/etc/hosts", "/etc/ssl/certs"):
        cmd.extend(["--ro-bind-try", name, name])
    # Standalone native binaries outside /usr need only the executable mounted.
    if argv[0] in ("python", "python3"):
        argv[0] = "/usr/bin/python3"
    binary = Path(shutil.which(argv[0]) or argv[0]).resolve(strict=True)
    if binary.is_relative_to("/usr"):
        argv[0] = str(binary)
    elif binary == Path(sys.executable).resolve():
        # A venv launcher may point to a Python installation outside /usr.
        base = Path(sys.base_prefix)
        version = f"python{sys.version_info.major}.{sys.version_info.minor}"
        library = base / "lib" / version
        cmd.extend(["--ro-bind", str(binary), str(binary),
                    "--ro-bind", str(library), str(library),
                    "--tmpfs", str(library / "site-packages")])
        for lib in (base / "lib").glob(f"lib{version}.so*"):
            cmd.extend(["--ro-bind", str(lib), str(lib)])
        argv[0] = str(binary)
    else:
        cmd.extend(["--ro-bind", str(binary), "/agent"])
        argv[0] = "/agent"
    return cmd + ["--bind", str(workspace), "/work", "--ro-bind", str(prompt),
                  "/prompt.md", "--chdir", "/work", "--", *argv]


class CLIAgentAdapter(AgentAdapter):
    name = "cli"

    def __init__(self, command, key_env=None):
        self.key_env = key_env
        self.key = os.getenv(key_env) if key_env else None
        if key_env and (not key_env.endswith(("_API_KEY", "_TOKEN")) or not self.key):
            raise ValueError("CLI credential must name a populated *_API_KEY or *_TOKEN")
        self.argv = shlex.split(command)
        if not self.argv:
            raise ValueError("empty CLI command")
        self.digest = hashlib.sha256(command.encode()).hexdigest()

    def describe(self):
        return dict(super().describe(), command_sha256=self.digest, network=True,
                    cli_key_env=self.key_env)

    def run(self, task_dir, workspace_dir, prompt_text, deadline):
        argv = [s.replace("{prompt_file}", "/prompt.md").replace("{workspace}", "/work")
                for s in self.argv]
        env = dict(PATH="/usr/local/bin:/usr/bin:/bin", HOME="/tmp", TMPDIR="/tmp",
                   LANG="C.UTF-8", TZ="UTC", PYTHONDONTWRITEBYTECODE="1")
        if self.key:
            env[self.key_env] = self.key
        with tempfile.TemporaryDirectory() as tmp:
            prompt = Path(tmp) / "prompt.md"
            prompt.write_text(prompt_text)
            cmd = sandbox(argv, workspace_dir, prompt)
            with subprocess.Popen(cmd, cwd=workspace_dir, env=env, start_new_session=True,
                                  stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                  stderr=subprocess.PIPE) as proc:
                try:
                    out, err = proc.communicate(timeout=max(0, deadline-time.monotonic()))
                    stop = "Submitted" if proc.returncode == 0 else "CLIError"
                except subprocess.TimeoutExpired:
                    try:
                        os.killpg(proc.pid, signal.SIGKILL)
                    except ProcessLookupError:
                        pass
                    out, err = proc.communicate()
                    stop = "TimeExceeded"
        events = [{"event": key, "content": data.decode("utf8", "replace")}
                  for key, data in (("stdout", out), ("stderr", err))]
        if self.key:
            for event in events:
                event["content"] = event["content"].replace(self.key, "[REDACTED]")
        return AgentResult(stop, events, 1, 0, 0, 0, 0, 0,
                           error="CLIError" if stop == "CLIError" else None,
                           extra={"returncode": proc.returncode})
