# tests/tools/patch/apply_patch/test_normalizer.py

from __future__ import annotations

from forgecode.tools.patch.apply_patch.normalizer import normalize_patch


def test_normalize_lf_untouched():
    patch = "--- a\n+++ b\n@@ -1,1 +1,1 @@\n-x\n+y\n"
    assert normalize_patch(patch) == patch


def test_normalize_crlf_to_lf():
    patch = "--- a\r\n+++ b\r\n@@ -1,1 +1,1 @@\r\n-x\r\n+y\r\n"
    result = normalize_patch(patch)
    assert "\r" not in result
    assert result.endswith("\n")


def test_normalize_cr_to_lf():
    patch = "--- a\r+++ b\r@@ -1,1 +1,1 @@\r-x\r+y\r"
    result = normalize_patch(patch)
    assert "\r" not in result
    assert result.endswith("\n")


def test_normalize_adds_trailing_newline():
    patch = "--- a\n+++ b\n@@ -1,1 +1,1 @@\n-x\n+y"
    result = normalize_patch(patch)
    assert result.endswith("\n")


def test_normalize_does_not_double_newline():
    patch = "--- a\n+++ b\n@@ -1,1 +1,1 @@\n-x\n+y\n"
    result = normalize_patch(patch)
    assert not result.endswith("\n\n")
