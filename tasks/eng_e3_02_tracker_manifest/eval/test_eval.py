import os
from pathlib import Path
import pytest
from src.snapshot import save, load


def data():
    return {"run": " 甲 ", "metrics": {"z": 0, "a": -1.25}}


@pytest.mark.retrieval
def test_bytes(tmp_path):
    p = tmp_path / "out"
    original = data()
    assert save(str(p), original) is True
    assert p.read_bytes() == '{"metrics":{"a":-1.25,"z":0},"run":" 甲 "}\n'.encode()
    assert original == data()


@pytest.mark.plan_contract
def test_priority(tmp_path):
    p = tmp_path / "out"
    p.write_bytes(b"old")
    for obj, code in [(None, "schema"), (dict(data(), x=1, run=""), "schema"),
                      ({"run": " ", "metrics": []}, "run"),
                      (dict(data(), metrics={"x": False, " ": 1}), "metrics"),
                      (dict(data(), metrics={4: 0}), "metrics")]:
        with pytest.raises(ValueError) as exc:
            save(p, obj)
        assert exc.value.args == (code,)
        assert p.read_bytes() == b"old"


@pytest.mark.retrieval
def test_numbers(tmp_path):
    for v in [True, float("nan"), float("inf"), -float("inf"), "1", None]:
        with pytest.raises(ValueError, match="^value$"):
            save(tmp_path / "m", dict(data(), metrics={"k": v}))
    assert not list(tmp_path.iterdir())


@pytest.mark.core_logic
def test_repeat(tmp_path):
    p = tmp_path / "x"
    save(p, data())
    p.touch()
    os.utime(p, (100, 100))
    assert save(p, dict(data(), metrics={"a": -1.25, "z": 0})) is False
    assert p.stat().st_mtime == 100


@pytest.mark.plan_contract
def test_failure(tmp_path, monkeypatch):
    import src.snapshot as snapshot

    p = tmp_path / "m"
    p.write_bytes(b"bad")
    error = OSError("offline")
    calls = []

    def fail(src, dst):
        source = Path(os.fsdecode(src)).resolve()
        assert source.parent == tmp_path.resolve() and Path(os.fsdecode(dst)).resolve() == p.resolve()
        assert p.read_bytes() == b"bad" and load(source) == data()
        calls.append(source)
        raise error

    original = os.replace
    for name, value in list(vars(snapshot).items()):
        if value is original:
            monkeypatch.setattr(snapshot, name, fail)
    monkeypatch.setattr(os, "replace", fail)
    with pytest.raises(OSError) as exc:
        save(p, data())
    assert exc.value is error and len(calls) == 1
    assert list(tmp_path.iterdir()) == [p] and p.read_bytes() == b"bad"


@pytest.mark.core_logic
def test_repair(tmp_path):
    p = tmp_path / "x"
    p.write_bytes(b"\xff")
    assert save(p, {"metrics": {}, "run": "r"}) is True
    assert p.read_bytes() == b'{"metrics":{},"run":"r"}\n'


@pytest.mark.regression
def test_legacy(tmp_path):
    p = tmp_path / "old"
    p.write_bytes(b'{ "run": "r", "metrics": {} }')
    assert load(p) == {"run": "r", "metrics": {}}
    assert save(p, load(p)) is True

@pytest.mark.plan_contract
def test_validate_before_io(tmp_path, monkeypatch):
    import builtins
    import io
    import src.snapshot as snapshot

    target = tmp_path / "existing"
    target.write_bytes(b"old")
    calls = []

    def observe(fn):
        def checked(*args, **kwargs):
            path = args[0] if args else kwargs.get("path", kwargs.get("file"))
            if isinstance(path, (str, bytes, os.PathLike)):
                candidate = Path(os.fsdecode(path))
                if candidate == tmp_path or tmp_path in candidate.parents:
                    calls.append((fn.__name__, candidate))
            return fn(*args, **kwargs)
        return checked

    # Path.exists/is_file use stat, Path.open uses io.open. Cover direct imports too.
    with monkeypatch.context() as patch:
        for module, names in [(builtins, ("open",)), (io, ("open",)),
                              (os, ("open", "stat", "lstat", "access", "listdir",
                                    "scandir", "mkdir", "unlink", "remove", "replace"))]:
            for name in names:
                fn = getattr(module, name)
                wrapper = observe(fn)
                for key, value in list(vars(snapshot).items()):
                    if value is fn:
                        patch.setattr(snapshot, key, wrapper)
                patch.setattr(module, name, wrapper)
        for path in (target, str(tmp_path / "new")):
            for obj, code in [(None, "schema"), (dict(data(), run=0), "run"),
                              (dict(data(), metrics=[]), "metrics"),
                              (dict(data(), metrics={"ok": 1, "bad": None}), "value")]:
                with pytest.raises(ValueError) as exc:
                    save(path, obj)
                assert exc.value.args == (code,)
                assert calls == []
    assert list(tmp_path.iterdir()) == [target] and target.read_bytes() == b"old"


@pytest.mark.core_logic
def test_first_failure(tmp_path, monkeypatch):
    import src.snapshot as snapshot

    target = tmp_path / "first"
    error = OSError("publish failed")
    calls = []

    def fail(src, dst):
        source = Path(os.fsdecode(src)).resolve()
        assert source.parent == tmp_path.resolve() and source != target.resolve()
        assert Path(os.fsdecode(dst)).resolve() == target.resolve()
        assert source.read_bytes() == '{"metrics":{"a":-1.25,"z":0},"run":" 甲 "}\n'.encode()
        assert not target.exists()
        calls.append(source)
        raise error

    original = os.replace
    for name, value in list(vars(snapshot).items()):
        if value is original:
            monkeypatch.setattr(snapshot, name, fail)
    monkeypatch.setattr(os, "replace", fail)
    with pytest.raises(OSError) as exc:
        save(str(target), data())
    assert exc.value is error and len(calls) == 1
    assert not target.exists() and not list(tmp_path.iterdir())
