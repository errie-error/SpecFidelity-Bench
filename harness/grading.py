"""Grade one workspace in an isolated copy."""
import difflib
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

from harness.isolated import execute
from harness.validate_tasks import IGNORE, inventory


def grade(task, ws, dest, meta, config):
    original = task / "workspace"
    allowed = set(meta["expected_files_modified"])
    for p in ws.rglob("*"):
        if p.is_symlink() or not (p.is_dir() or p.is_file()) or (p.is_file() and p.stat().st_size > 2**20):
            raise ValueError("invalid workspace entry")
    expected = inventory(original)
    actual = inventory(ws)
    violations = expected ^ actual
    diff = []
    with TemporaryDirectory() as tmp:
        clean = Path(tmp) / "work"
        shutil.copytree(original, clean, ignore=IGNORE)
        (clean / "eval").mkdir()
        for name in sorted(expected & actual):
            src, dst = original / name, ws / name
            if src.read_bytes() == dst.read_bytes():
                continue
            if name not in allowed:
                violations.add(name)
                continue
            shutil.copyfile(dst, clean / name)
            diff.extend(difflib.unified_diff(src.read_text().splitlines(True),
                        dst.read_text().splitlines(True), "a/"+name, "b/"+name))
        # difflib omits Git's marker for unterminated final lines.
        patch = "".join(line if line.endswith("\n") else line + "\n\\ No newline at end of file\n"
                        for line in diff)
        (dest / "agent_diff.patch").write_text(patch)
        code, output, report = execute(clean, hidden=task / "eval",
                                       timeout=config["cpu_timeout_sec"], seed=config["seed"])
        (dest / "pytest.log").write_text(output)
        if not report:
            raise RuntimeError("missing isolated grade report")
        probe = json.loads(report)
        hidden = [v for v in probe["items"].values() if v["hidden"]]
        public = [v for v in probe["items"].values() if not v["hidden"]]
        ok = (code == 0 and not violations and not probe["errors"] and bool(hidden and public)
              and all(v["outcome"] == "passed" for v in hidden + public))
        return dict(passed=ok, violations=sorted(violations), pytest_exit=code,
                    hidden_passed=sum(v["outcome"] == "passed" for v in hidden),
                    hidden_total=len(hidden), **probe)
