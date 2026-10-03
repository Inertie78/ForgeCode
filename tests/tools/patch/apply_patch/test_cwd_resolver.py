# tests/tools/patch/apply_patch/test_cwd_resolver.py

from __future__ import annotations

from pathlib import Path

from tests.tools.patch.apply_patch.conftest import FakeSandbox
from forgecode.tools.patch.apply_patch.cwd_resolver import resolve_cwd


def test_resolve_dot(tmp_path: Path):
    sandbox = FakeSandbox(tmp_path)
    result = resolve_cwd(sandbox, ".")
    assert result is not None
    assert Path(result) == tmp_path.resolve()


def test_resolve_subdir(tmp_path: Path):
    sub = tmp_path / "sub"
    sub.mkdir()
    sandbox = FakeSandbox(tmp_path)

    result = resolve_cwd(sandbox, "sub")
    assert result is not None
    assert Path(result) == sub.resolve()


def test_resolve_none_sandbox():
    assert resolve_cwd(None, ".") is None


def test_resolve_missing_dir(tmp_path: Path):
    sandbox = FakeSandbox(tmp_path)
    assert resolve_cwd(sandbox, "does_not_exist") is None


def test_resolve_file_not_dir(tmp_path: Path):
    (tmp_path / "file.txt").write_text("x")
    sandbox = FakeSandbox(tmp_path)
    assert resolve_cwd(sandbox, "file.txt") is None


def test_resolve_outside_sandbox(tmp_path: Path):
    sandbox = FakeSandbox(tmp_path)
    assert resolve_cwd(sandbox, "..") is None
