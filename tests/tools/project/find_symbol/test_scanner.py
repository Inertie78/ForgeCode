# tests/tools/project/find_symbol/test_scanner.py

from __future__ import annotations

from pathlib import Path

import pytest

from forgecode.tools.project.find_symbol.scanner import scan_project


def test_scan_finds_symbol_in_root(project_root: Path):
    results = scan_project(
        root=str(project_root),
        symbol_name="greet",
        symbol_type="all",
        language="python",
    )

    # greet est présent dans main.py, sub/helper.py ET app.js (langage filtré)
    files = {r["file"] for r in results}
    assert "main.py" in files
    assert "sub/helper.py" in files


def test_scan_ignores_pycache(project_root: Path):
    """Vérifie que __pycache__/ est bien ignoré (BUG FIX)."""
    results = scan_project(
        root=str(project_root),
        symbol_name="greet",
        symbol_type="all",
        language="python",
    )

    for r in results:
        assert "__pycache__" not in r["file"], f"__pycache__ non ignoré: {r}"


def test_scan_ignores_git(project_root: Path):
    """Vérifie que .git/ est bien ignoré (BUG FIX)."""
    results = scan_project(
        root=str(project_root),
        symbol_name="greet",
        symbol_type="all",
        language="python",
    )

    for r in results:
        assert ".git" not in r["file"], f".git non ignoré: {r}"


def test_scan_ignores_node_modules(project_root: Path):
    """Vérifie que node_modules/ est bien ignoré (BUG FIX)."""
    results = scan_project(
        root=str(project_root),
        symbol_name="greet",
        symbol_type="all",
        language="python",
    )

    for r in results:
        assert "node_modules" not in r["file"], f"node_modules non ignoré: {r}"


def test_scan_ignores_non_supported_extension(project_root: Path):
    """README.md ne doit pas être scanné pour Python."""
    results = scan_project(
        root=str(project_root),
        symbol_name="greet",
        symbol_type="all",
        language="python",
    )

    for r in results:
        assert not r["file"].endswith(".md"), f"Fichier non supporté scanné: {r}"


def test_scan_javascript_only(project_root: Path):
    results = scan_project(
        root=str(project_root),
        symbol_name="greet",
        symbol_type="all",
        language="javascript",
    )

    assert len(results) >= 1
    assert all(r["language"] == "javascript" for r in results)
    assert any(r["file"] == "app.js" for r in results)


def test_scan_all_languages(project_root: Path):
    results = scan_project(
        root=str(project_root),
        symbol_name="greet",
        symbol_type="all",
        language="all",
    )

    languages = {r["language"] for r in results}
    assert "python" in languages
    assert "javascript" in languages


def test_scan_symbol_type_filter(project_root: Path):
    results = scan_project(
        root=str(project_root),
        symbol_name="Greeter",
        symbol_type="class",
        language="python",
    )

    assert len(results) == 1
    assert results[0]["type"] == "class"


def test_scan_symbol_type_function_only(project_root: Path):
    results = scan_project(
        root=str(project_root),
        symbol_name="greet",
        symbol_type="function",
        language="python",
    )

    assert len(results) >= 1
    for r in results:
        assert r["type"] == "function"


def test_scan_root_not_found_raises():
    with pytest.raises(FileNotFoundError):
        scan_project(
            root="/tmp/does_not_exist_xyz_123",
            symbol_name="greet",
            symbol_type="all",
            language="python",
        )


def test_scan_unknown_language_returns_empty(project_root: Path):
    results = scan_project(
        root=str(project_root),
        symbol_name="greet",
        symbol_type="all",
        language="ruby",
    )
    assert results == []


def test_scan_unknown_symbol_type_returns_empty(project_root: Path):
    results = scan_project(
        root=str(project_root),
        symbol_name="greet",
        symbol_type="unknown_type",
        language="python",
    )
    assert results == []


def test_scan_symbol_not_found(project_root: Path):
    results = scan_project(
        root=str(project_root),
        symbol_name="does_not_exist_at_all",
        symbol_type="all",
        language="python",
    )
    assert results == []
