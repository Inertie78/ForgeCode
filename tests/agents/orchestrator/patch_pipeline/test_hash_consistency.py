# tests/agents/orchestrator/patch_pipeline/test_hash_consistency.py
"""Tests de cohérence entre les hashs de generate_patch et hash_file."""

from __future__ import annotations

from pathlib import Path

import pytest

from forgecode.agents.orchestrator.patch_pipeline.hasher import hash_file
from forgecode.tools.patch.generate_patch_from_instructions.result_builder import (
    _hash,
    _normalize,
)


class TestHashConsistency:
    """Le hash du code (via _hash) doit matcher le hash du fichier
    écrit avec le même contenu (via hash_file)."""

    def test_simple_code_with_trailing_newline(self, tmp_path: Path):
        code = "def add(a, b):\n    return a + b\n"
        f = tmp_path / "x.py"
        f.write_text(code, encoding="utf-8")
        assert _hash(_normalize(code)) == hash_file(f)

    def test_simple_code_without_trailing_newline(self, tmp_path: Path):
        code = "def add(a, b):\n    return a + b"
        f = tmp_path / "x.py"
        f.write_text(code, encoding="utf-8")
        assert _hash(_normalize(code)) == hash_file(f)

    def test_code_with_crlf(self, tmp_path: Path):
        code = "def add(a, b):\r\n    return a + b\r\n"
        f = tmp_path / "x.py"
        f.write_bytes(code.encode("utf-8"))
        assert _hash(_normalize(code)) == hash_file(f)

    def test_code_with_cr_only(self, tmp_path: Path):
        code = "def add(a, b):\r    return a + b"
        f = tmp_path / "x.py"
        f.write_bytes(code.encode("utf-8"))
        assert _hash(_normalize(code)) == hash_file(f)

    def test_empty_code(self, tmp_path: Path):
        code = ""
        f = tmp_path / "x.py"
        f.write_text(code, encoding="utf-8")
        assert _hash(_normalize(code)) == hash_file(f)

    def test_multiline_complex(self, tmp_path: Path):
        code = (
            "def add(a: int, b: int) -> int:\n"
            "    return a + b\n"
            "\n"
            "def sub(a: int, b: int) -> int:\n"
            "    return a - b\n"
        )
        f = tmp_path / "x.py"
        f.write_text(code, encoding="utf-8")
        assert _hash(_normalize(code)) == hash_file(f)
