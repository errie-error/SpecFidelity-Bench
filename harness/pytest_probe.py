"""Run inside a disposable copy of a trusted task, never in the author's tree."""
import json
from pathlib import Path
import sys

import pytest


LABELS = {"retrieval", "core_logic", "plan_contract", "regression"}


class Probe:
    def __init__(self):
        self.items = {}
        self.errors = []

    def pytest_configure(self, config):
        for name in LABELS:
            config.addinivalue_line("markers", f"{name}: SpecFidelity diagnostic")

    def pytest_collection_finish(self, session):
        for item in session.items:
            markers = {m.name for m in item.iter_markers()}
            hidden = item.nodeid.startswith("eval/")
            labels = sorted(markers & LABELS)
            if hidden and len(labels) != 1:
                self.errors.append(f"{item.nodeid}: expected one diagnostic marker")
            if markers & {"skip", "skipif", "xfail"}:
                self.errors.append(f"{item.nodeid}: conditional pass/skip not allowed")
            self.items[item.nodeid] = {
                "hidden": hidden, "label": labels[0] if labels else None,
                "outcome": "missing",
            }

    @pytest.hookimpl(hookwrapper=True)
    def pytest_runtest_makereport(self, item, call):
        report = (yield).get_result()
        if call.when != "call":
            if not report.passed:
                self.errors.append(f"{item.nodeid}: {call.when} {report.outcome}")
            return
        entry = self.items[item.nodeid]
        entry["outcome"] = report.outcome
        if call.excinfo:
            entry["exception"] = call.excinfo.typename


if __name__ == "__main__":
    sys.path.insert(0, str(Path.cwd()))
    probe = Probe()
    code = pytest.main(
        ["-q", "-p", "no:cacheprovider", "--strict-markers", "--tb=short",
         "tests_public", "eval/test_eval.py"],
        plugins=[probe],
    )
    Path(sys.argv[1]).write_text(json.dumps(vars(probe)), encoding="utf-8")
    sys.exit(code)
