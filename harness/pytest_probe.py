"""Run inside a disposable copy of a trusted task, never in the author's tree."""
import json
import os
import warnings
from pathlib import Path
import sys

try:
    import pytest
except ImportError:  # Host runners without pytest only read marker constants.
    pytest = None


def _hookimpl(**kwargs):
    return pytest.hookimpl(**kwargs) if pytest is not None else (lambda fn: fn)


LABELS = {"retrieval", "core_logic", "plan_contract", "regression"}


CHECKPOINTS = {
    "cp1_contract": "CP1 API signatures, schemas, immutability and legacy contracts",
    "cp2_fidelity": "CP2 equations, multi-document synthesis and errata",
    "cp3_stability": "CP3 gradients, stop-gradient, precision, stability and NaN/Inf masking",
    "cp4_coupled": "CP4 combined constraints and state save/load round trips",
    "cp5_stress": "CP5 randomized properties, vectorized scaling and memory ceilings",
}


def rng_state():
    # Establish a baseline even when the test imports NumPy inside its body.
    import numpy as np
    state = np.random.get_state()
    return (state[0], state[1].tobytes(), *state[2:])


class Probe:
    @property
    def strict(self):
        return hasattr(self, "warning_violations")

    def __init__(self):
        self.items = {}
        self.errors = []
        if os.getenv("SPECFIDELITY_STRICT_CHECKS") == "1":
            self.warning_violations = []
            self.rng_violations = []

    def pytest_configure(self, config):
        for name, description in CHECKPOINTS.items():
            config.addinivalue_line("markers", f"{name}: {description}")
        for name in LABELS:
            config.addinivalue_line("markers", f"{name}: SpecFidelity diagnostic")

    def pytest_collection_finish(self, session):
        for item in session.items:
            markers = {m.name for m in item.iter_markers()}
            hidden = item.nodeid.startswith("eval/")
            labels = sorted(markers & LABELS)
            if self.strict:
                labels = [m.name for m in item.iter_markers() if m.name in LABELS]
            checkpoints = [m.name for m in item.iter_markers() if m.name in CHECKPOINTS]
            if hidden and len(checkpoints) > 1:
                self.errors.append(f"{item.nodeid}: multiple checkpoint markers")
            if hidden and len(labels) != 1:
                self.errors.append(f"{item.nodeid}: expected one diagnostic marker")
            if markers & {"skip", "skipif", "xfail"}:
                self.errors.append(f"{item.nodeid}: conditional pass/skip not allowed")
            self.items[item.nodeid] = {
                "hidden": hidden, "label": labels[0] if labels else None,
                "outcome": "missing",
            }
            if hidden and (self.strict or checkpoints):
                self.items[item.nodeid]["checkpoint"] = checkpoints[0] if len(checkpoints) == 1 else None

    @_hookimpl(hookwrapper=True, tryfirst=True)
    def pytest_runtest_call(self, item):
        if not self.strict or not self.items[item.nodeid]["hidden"]:
            yield
            return
        before = rng_state()
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            yield
        if before != rng_state():
            self.rng_violations.append(item.nodeid)
        if any(issubclass(w.category, RuntimeWarning) or w.category.__name__ == "ComplexWarning"
               for w in caught):
            self.warning_violations.append(item.nodeid)

    @_hookimpl(hookwrapper=True)
    def pytest_runtest_makereport(self, item, call):
        report = (yield).get_result()
        if call.when != "call":
            if not report.passed:
                self.errors.append(f"{item.nodeid}: {call.when} {report.outcome}")
            return
        entry = self.items[item.nodeid]
        if self.strict and (item.nodeid in self.warning_violations or item.nodeid in self.rng_violations):
            report.outcome = "failed"
            if not call.excinfo:
                report.longrepr = f"{item.nodeid}: numerical warning or global RNG mutation"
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
