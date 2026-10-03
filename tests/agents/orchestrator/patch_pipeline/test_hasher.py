# tests/agents/orchestrator/patch_pipeline/test_hasher.py

from pathlib import Path

import pytest

from forgecode.agents.orchestrator.patch_pipeline.hasher import hash_file


class TestHashFile:
    def test_deterministic(self, tmp_path: Path):
        f = tmp_path / "a.py"
        f.write_text("hello\n")
        h1 = hash_file(f)
        h2 = hash_file(f)
        assert h1 == h2

    def test_different_content_different_hash(self, tmp_path: Path):
        f1 = tmp_path / "a.py"
        f2 = tmp_path / "b.py"
        f1.write_text("hello\n")
        f2.write_text("world\n")
        assert hash_file(f1) != hash_file(f2)

    def test_crlf_normalized_to_lf(self, tmp_path: Path):
        f1 = tmp_path / "lf.py"
        f2 = tmp_path / "crlf.py"
        f1.write_bytes(b"line1\nline2\n")
        f2.write_bytes(b"line1\r\nline2\r\n")
        assert hash_file(f1) == hash_file(f2)

    def test_cr_normalized_to_lf(self, tmp_path: Path):
        f1 = tmp_path / "lf.py"
        f2 = tmp_path / "cr.py"
        f1.write_bytes(b"a\nb\n")
        f2.write_bytes(b"a\rb\r")
        assert hash_file(f1) == hash_file(f2)

    def test_accepts_str_path(self, tmp_path: Path):
        f = tmp_path / "a.py"
        f.write_text("hi")
        assert hash_file(str(f)) == hash_file(f)

    def test_missing_file_raises(self, tmp_path: Path):
        with pytest.raises(FileNotFoundError):
            hash_file(tmp_path / "nope.py")
