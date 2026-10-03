# tests/tools/patch/apply_patch/test_temp_writer.py

from __future__ import annotations

import os
from pathlib import Path

from forgecode.tools.patch.apply_patch.temp_writer import (
    cleanup_temp,
    write_temp_patch,
)


def test_write_creates_file():
    path = write_temp_patch("--- a\n+++ b\n@@ -1,1 +1,1 @@\n-x\n+y\n")

    try:
        assert Path(path).exists()
        content = Path(path).read_text(encoding="utf-8")
        assert content.endswith("\n")
        assert "\r" not in content

    finally:
        cleanup_temp(path)


def test_write_normalizes_content():
    path = write_temp_patch(
        "--- a\r\n+++ b\r\n@@ -1,1 +1,1 @@\r\n-x\r\n+y"
    )

    try:
        content = Path(path).read_text(encoding="utf-8")
        assert "\r" not in content
        assert content.endswith("\n")

    finally:
        cleanup_temp(path)


def test_cleanup_removes_file():
    path = write_temp_patch("--- a\n+++ b\n@@ -1,1 +1,1 @@\n-x\n+y\n")
    assert Path(path).exists()

    cleanup_temp(path)
    assert not Path(path).exists()


def test_cleanup_none_is_safe():
    # Ne doit pas lever
    cleanup_temp(None)


def test_cleanup_missing_file_is_safe():
    # Ne doit pas lever
    cleanup_temp("/tmp/does_not_exist_xyz_987.patch")
