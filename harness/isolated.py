"""Disposable Linux execution environments for Track 1."""
from pathlib import Path
import subprocess
import sys
import sysconfig
import tempfile


def execute(workspace, *, script=None, shell=None, hidden=None, timeout=30, seed=42, strict=False):
    """Only the grader gets the hidden suite. No host home, network or API environment."""
    if sum(x is not None for x in (script, shell, hidden)) != 1:
        raise ValueError("choose one of script, shell or hidden")
    base = Path(sys.base_prefix)
    version = f"python{sys.version_info.major}.{sys.version_info.minor}"
    deps = Path(__file__).resolve().parents[1] / ".venv" / "lib" / version / "site-packages"
    lib = f"lib{version}.so.1.0"
    cmd = ["bwrap", "--unshare-all", "--die-with-parent", "--new-session",
           "--cap-drop", "ALL", "--clearenv", "--ro-bind", "/usr", "/usr",
           "--symlink", "usr/lib", "/lib", "--symlink", "usr/lib64", "/lib64",
           "--symlink", "usr/bin", "/bin", "--dev", "/dev", "--proc", "/proc",
           "--tmpfs", "/tmp", "--ro-bind", str(base / "bin" / version), "/opt/py/bin/python",
           "--ro-bind", str(base / "lib" / version), f"/opt/py/lib/{version}",
           "--tmpfs", f"/opt/py/lib/{version}/site-packages",
           "--ro-bind", str(deps) if deps.is_dir() else sysconfig.get_path("purelib"), "/deps",
           "--ro-bind" if hidden else "--bind", str(workspace), "/work",
           "--chdir", "/work"]
    if (base / "lib" / lib).exists():
        cmd.extend(["--ro-bind", str(base / "lib" / lib), f"/opt/py/lib/{lib}"])
    cmd += ["--symlink", "python", "/opt/py/bin/python3"]
    env = dict(PATH="/opt/py/bin:/usr/bin", PYTHONPATH="/deps", HOME="/tmp",
               PYTHONHASHSEED=str(seed), PYTHONDONTWRITEBYTECODE="1",
               PYTEST_DISABLE_PLUGIN_AUTOLOAD="1", PYTEST_ADDOPTS="-p no:cacheprovider",
               OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1", MKL_NUM_THREADS="1",
               NUMEXPR_NUM_THREADS="1", CUDA_VISIBLE_DEVICES="",
               LANG="C.UTF-8", TZ="UTC", PYTHONHOME="/opt/py")
    if strict:
        env["SPECFIDELITY_STRICT_CHECKS"] = "1"
    for k, v in env.items():
        cmd += ["--setenv", k, v]
    if hidden:
        cmd += ["--ro-bind", str(Path(__file__).with_name("pytest_probe.py").resolve()), "/probe.py",
                "--ro-bind", str(hidden), "/work/eval"]
    cmd += ["--", "/usr/bin/prlimit", "--as=2147483648", "--cpu=25", "--fsize=2097152",
            "--nofile=256", "--core=0", "--", "/opt/py/bin/python"]
    with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryFile() as log:
        report = Path(tmp) / "probe.json"
        if hidden:
            # Bind the report file alone, never the agent's output directory.
            report.touch()
            pos = cmd.index("--")
            cmd[pos:pos] = ["--bind", str(report), "/report.json"]
            cmd += ["/probe.py", "/report.json"]
        elif shell is not None:
            cmd[-1:] = ["/bin/bash", "--noprofile", "--norc", "-c",
                        'pytest() { python -m pytest "$@"; }\n' + shell]
        else:
            cmd.append("-")
        run = subprocess.run(cmd, input=(script or "").encode(), stdout=log,
                             stderr=subprocess.STDOUT, timeout=timeout, env={"PATH": "/usr/bin:/bin"})
        log.seek(0)
        out = log.read().decode("utf-8", "replace")
        return run.returncode, out, report.read_text() if hidden else None
