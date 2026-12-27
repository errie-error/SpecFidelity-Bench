"""Validate trusted benchmark fixtures, not untrusted agent submissions."""
import argparse
import ast
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import monotonic

if __package__:
    from .pytest_probe import CHECKPOINTS, LABELS
else:
    from pytest_probe import CHECKPOINTS, LABELS


def strict_version(meta):
    return int(meta["version"].split(".")[0]) >= 2


def strict_research(meta):
    return meta["track"] == "research" and strict_version(meta)


ROOT = Path(__file__).resolve().parents[1]
PROBE = Path(__file__).with_name("pytest_probe.py").resolve()
DOMAINS = ("llm_gateway", "exp_tracker", "hybrid_search", "dag_runner", "policy_guard")
PRIMARY = {"1": "retrieval", "2": "retrieval", "3": "plan_contract",
           "4": "regression", "5": "core_logic"}
IGNORE = shutil.ignore_patterns("__pycache__", ".pytest_cache", "*.pyc")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def inventory(root):
    paths = set()
    for path in root.rglob("*"):
        rel = path.relative_to(root)
        require(not path.is_symlink(), f"symlink: {rel}")
        if path.is_file() and not IGNORE("", list(rel.parts)):
            paths.add(rel.as_posix())
    return paths


def task_digest(task):
    digest = hashlib.sha256()
    for name in sorted(inventory(task)):
        digest.update(name.encode() + b"\0" + (task / name).read_bytes() + b"\0")
    return digest.hexdigest()


def text(path):
    data = path.read_text(encoding="utf-8")
    require(data.strip(), f"empty: {path}")
    return data


def check_task(task):
    inventory(task)
    meta = json.loads(text(task / "task_meta.json"))
    config = json.loads(text(task / "eval/eval_config.json"))
    text(task / "prompt.md")
    trace = text(task / "solution/traceability.md")
    match = re.fullmatch(r"(eng_e|res_r)([1-5])_0([1-5])_[a-z0-9_]+", task.name)
    require(match and meta["task_id"] == task.name, "invalid task ID")
    prefix, level, index = match.groups()
    eng = prefix == "eng_e"
    require(meta["track"] == ("engineering" if eng else "research"), "track mismatch")
    require(meta["fidelity_layer"].startswith(f"L{level}_"), "layer mismatch")
    require(meta["sub_dimension"].startswith(prefix[-1].upper() + level + "_"), "sub_dimension")
    if eng:
        require(meta["domain"] == DOMAINS[int(index)-1], "domain mismatch")
    else:
        require(meta["domain"] in ("llm", "rl", "embodied"), "unknown domain")
    for key in ("title", "author", "reviewer", "version"):
        require(isinstance(meta[key], str) and meta[key].strip(), f"invalid {key}")
    require(meta["author"] != meta["reviewer"], "self-review")
    require(meta["difficulty"] in ("easy", "medium", "hard"), "invalid difficulty")
    timeout = meta["cpu_timeout_sec"]
    require(type(timeout) is int and 0 < timeout <= 30 and timeout == config["cpu_timeout_sec"],
            "timeout mismatch or out of range")
    require(type(config["seed"]) is int and 0 <= config["seed"] < 2**32, "invalid seed")

    ws = task / "workspace"
    files = inventory(ws)
    refs = {p for p in files if p.startswith("docs/")} | {"PLAN.md"}
    distractors = meta.get("distractor_refs", [])
    require(isinstance(distractors, list) and all(isinstance(p, str) for p in distractors),
            "invalid distractor_refs")
    sources = set(meta["source_refs"])
    require(sources.isdisjoint(distractors), "source_refs and distractor_refs overlap")
    require(len(refs) >= 3 and refs == sources | set(distractors), "source_refs / docs mismatch")
    size = sum(len(text(ws / name)) for name in refs)
    if strict_research(meta):
        require(size >= 6000, "need at least 6000 documentation characters")
    require(all(p == "PLAN.md" or p.startswith(("docs/", "src/", "data/", "tests_public/"))
                for p in files), "unexpected workspace files")
    patch = task / "solution/patch_files"
    changed = inventory(patch)
    protected = set(meta["protected_files"])
    require(changed and changed == set(meta["expected_files_modified"]) and
            all(p.startswith("src/") for p in changed), "solution patch mismatch")
    require(changed <= files and protected == files - changed and
            protected == set(config["protected_files"]), "protected file mismatch")
    for name in changed:
        require((ws / name).read_bytes() != (patch / name).read_bytes(), f"identical patch: {name}")

    # Common accidental online/GPU dependencies. This is a lint, not isolation.
    for base in (ws, patch, task / "eval"):
        for path in base.rglob("*.py"):
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
            for node in ast.walk(tree):
                imports = []
                if isinstance(node, ast.Import):
                    imports = [alias.name for alias in node.names]
                elif isinstance(node, ast.ImportFrom):
                    imports = [node.module or ""]
                for name in imports:
                    require(name.split(".")[0] not in {"requests", "httpx", "socket", "aiohttp"}
                            and not name.startswith(("urllib.request", "http.client")),
                            f"network import in {path}")
                if isinstance(node, ast.Attribute):
                    require(node.attr != "cuda", f"CUDA usage in {path}")
    text(task / "eval/test_eval.py")
    return meta, config, trace


def check_design(task, meta, cases):
    """Validate the author-only requirements map and mutation plan against collected tests."""
    tests = {node.split("[", 1)[0].split("::")[-1] for node in cases if node.startswith("eval/")}
    links = json.loads(text(task / "solution/dependencies.json"))
    require(isinstance(links, list), "dependencies must be a list")
    for link in links:
        require(link["test"] in tests and link["requirement"].strip(), f"invalid dependency: {link}")
    require({r["source"] for r in links} == set(meta["source_refs"]), "incomplete source coverage")
    require(len({r["test"] for r in links}) >= 2, "map sources to distinct tests")
    variants = json.loads(text(task / "solution/mutations.json"))
    minimum = 6 if strict_research(meta) else 3
    require(isinstance(variants, list) and len(variants) >= minimum, f"need at least {minimum} mutants")
    ids, edits, targets = set(), set(), set()
    for variant in variants:
        name, source, target = variant["id"], variant["file"], variant["test"]
        old, new = variant["old"], variant["new"]
        require(re.fullmatch("[a-z][a-z0-9_]*", name) and name not in ids, f"invalid mutant id {name}")
        require(source in meta["expected_files_modified"], f"{name}: invalid source")
        require(target in tests and variant["reason"].strip(), f"{name}: missing target or reason")
        original = text(task / "solution/patch_files" / source)
        require(old and original.count(old) == 1, f"{name}: mutation must match exactly once")
        replacement = original.replace(old, new)
        signature = ast.dump(ast.parse(replacement))
        require(signature != ast.dump(ast.parse(original)), f"{name}: unchanged syntax tree")
        require((source, signature) not in edits, f"{name}: duplicate mutant")
        edits.add((source, signature))
        ids.add(name)
        targets.add(target)
    require(len(targets) >= minimum, f"need at least {minimum} distinct mutation targets")
    return variants


def check_outcomes(code, probe, golden, level, trace, mutant=None, strict=False):
    items = probe["items"]
    require(code in (0, 1) and not probe["errors"], f"pytest {code}: {probe['errors']}")
    require(all(v["outcome"] in {"passed", "failed"} for v in items.values()), "skipped/missing")
    public = [v for v in items.values() if not v["hidden"]]
    require(public and all(v["outcome"] == "passed" for v in public), "public smoke test")
    hidden = {k: v for k, v in items.items() if v["hidden"]}
    marks = Counter(v["label"] for v in hidden.values())
    require(len(marks) >= 2 and PRIMARY[level] in marks, f"diagnostic coverage: {marks}")
    if strict:
        require(len(hidden) >= 18, "need at least 18 hidden tests")
        require(set(marks) == LABELS, "incomplete diagnostic coverage")
        require({v.get("checkpoint") for v in hidden.values()} == set(CHECKPOINTS),
                "incomplete or invalid checkpoint coverage")
        if golden and not mutant:
            require(not probe["warning_violations"] and not probe["rng_violations"],
                    "golden strict violations")
    for key in hidden:
        name = key.split("[", 1)[0].split("::")[-1]
        require(re.search(rf"\b{re.escape(name)}\b", trace), f"no traceability for {name}")
    failed = [key for key, v in hidden.items() if v["outcome"] == "failed"]
    if mutant:
        # Import, runtime and fixture errors cannot stand in for a semantic counterexample.
        target = "eval/test_eval.py::" + mutant["test"]
        require(code == 1 and any(k.split("[", 1)[0] == target and
                hidden[k].get("exception") in ("AssertionError", "Failed") for k in failed),
                f"{mutant['id']}: not rejected by {target}")
    elif golden:
        require(code == 0 and not failed, "golden failed")
    else:
        require(code == 1 and any(hidden[k].get("exception") == "AssertionError" for k in failed),
                "starter must fail a hidden assertion")
    return {"public": len(public), "hidden": len(hidden), "labels": dict(marks),
            "failed": failed}


def run_copy(task, meta, config, trace, golden, mutant=None):
    with TemporaryDirectory(prefix="specfidelity-") as tmp:
        ws = Path(tmp) / "workspace"
        shutil.copytree(task / "workspace", ws, ignore=IGNORE)
        if golden:
            shutil.copytree(task / "solution/patch_files", ws, dirs_exist_ok=True, ignore=IGNORE)
        if mutant:
            path = ws / mutant["file"]
            path.write_text(text(path).replace(mutant["old"], mutant["new"]), encoding="utf-8")
        shutil.copytree(task / "eval", ws / "eval", ignore=IGNORE)
        report = Path(tmp) / "probe.json"
        env = {"PATH": os.defpath, "HOME": tmp, "TMPDIR": tmp, "TZ": "UTC",
               "PYTHONHASHSEED": str(config["seed"]), "PYTHONNOUSERSITE": "1",
               "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1", "CUDA_VISIBLE_DEVICES": "",
               "OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1"}
        if strict_version(meta):
            env["SPECFIDELITY_STRICT_CHECKS"] = "1"
        start = monotonic()
        proc = subprocess.run([sys.executable, "-B", str(PROBE), str(report)],
                              cwd=ws, env=env, timeout=meta["cpu_timeout_sec"],
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        elapsed = monotonic() - start
        try:
            require(report.exists(), "missing pytest report")
            probe = json.loads(text(report))
            result = check_outcomes(proc.returncode, probe, golden, meta["fidelity_layer"][1], trace, mutant,
                                    strict=strict_research(meta))
            for name in meta["protected_files"]:
                require((ws / name).read_bytes() == (task / "workspace" / name).read_bytes(),
                        f"modified protected file: {name}")
        except ValueError as error:
            raise ValueError(f"{error}\n{proc.stdout[-2500:]}") from error
        result["seconds"] = round(elapsed, 3)
        return result, {k: (v["label"], v.get("checkpoint")) for k, v in probe["items"].items()}


def validate(task):
    result = {"task_id": task.name, "ok": False}
    stage = "schema"
    try:
        meta, config, trace = check_task(task)
        for stage in ("starter", "golden_1", "golden_2"):
            result[stage], cases = run_copy(task, meta, config, trace, stage != "starter")
            if stage == "starter":
                expected = cases
            else:
                require(cases == expected, "test collection changed")
        stage = "design"
        variants = check_design(task, meta, expected)
        result["mutations"] = []
        for variant in variants:
            stage = "mutation:" + variant["id"]
            observed, cases = run_copy(task, meta, config, trace, True, variant)
            require(cases == expected, "mutant changed test collection")
            result["mutations"].append({"id": variant["id"], "target": variant["test"],
                                        "failed": observed["failed"], "seconds": observed["seconds"]})
        result["version"] = meta["version"]
        result["ok"] = True
    except (ValueError, OSError, SyntaxError, TypeError, AttributeError, KeyError,
            subprocess.TimeoutExpired) as exc:
        result["error"] = f"{stage}: {exc}"
    return result


def select_tasks(root, track, task_id):
    folders = sorted(p for p in root.iterdir() if p.is_dir() and not p.name.startswith("."))
    if task_id:
        selected = [p for p in folders if p.name == task_id]
        require(selected, f"unknown task: {task_id}")
        return selected
    prefixes = {"engineering": ("eng_e",), "research": ("res_r",), "all": ("eng_e", "res_r")}[track]
    selected = [p for p in folders if track == "all" or p.name.startswith(prefixes)]
    expected = {f"{prefix}{level}_{i:02}" for prefix in prefixes
                for level in range(1, 6) for i in range(1, 6)}
    actual = [p.name[:9] for p in selected]
    require(set(actual) == expected and len(actual) == len(expected),
            f"{track}: expected {len(expected)} distinct cells, found {len(actual)}; "
            f"missing={sorted(expected - set(actual))}, extra={sorted(set(actual)-expected)}")
    return selected


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    scope = parser.add_mutually_exclusive_group()
    scope.add_argument("--track", choices=("engineering", "research", "all"), default="engineering")
    scope.add_argument("--task", help="validate one exact task ID without the matrix check")
    parser.add_argument("--jobs", type=int, default=4)
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    if args.jobs < 1:
        parser.error("--jobs must be positive")
    try:
        tasks = select_tasks(ROOT / "tasks", args.track, args.task)
    except (ValueError, OSError) as error:
        parser.error(str(error))
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        results = list(pool.map(validate, tasks))
    for result in results:
        if result["ok"]:
            starter = result["starter"]
            extra = f"; {len(result['mutations'])} mutants rejected" if "mutations" in result else ""
            print(f"PASS {result['task_id']}: starter failed {len(starter['failed'])}/"
                  f"{starter['hidden']}; golden passed twice{extra}")
        else:
            print(f"FAIL {result['task_id']}: {result['error']}")
    passed = sum(r["ok"] for r in results)
    print(f"{passed}/{len(results)} tasks valid")
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        summary = {"kind": "fixture_validation", "python": sys.version.split()[0],
                   "scope": args.task or args.track, "passed": passed, "tasks": results}
        args.report.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return int(passed != len(results))


if __name__ == "__main__":
    sys.exit(main())
