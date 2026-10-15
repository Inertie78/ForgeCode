# tests/core/test_file_scanner.py

from forgecode.core.context.file_scanner import FileScanner
import os


def test_file_scanner(tmp_path):
    (tmp_path / "a.py").write_text("x")
    (tmp_path / "b.txt").write_text("y")

    s = FileScanner()
    out = s.scan(str(tmp_path))

    assert len(out) == 2
