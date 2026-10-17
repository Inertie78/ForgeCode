# scripts/e2e/assertions.py

"""File and AST assertions used by E2E validators.

All functions raise AssertionError on failure (pytest-style),
so they can be used directly as validators.
"""

from __future__ import annotations

import ast
from pathlib import Path


# ---------------------------------------------------------------------------
# File helpers
# ---------------------------------------------------------------------------


def read_file(path: Path) -> str:
    """Read a UTF-8 file, raising AssertionError if missing/not a file."""
    if not path.exists():
        raise AssertionError(f"Expected file does not exist: {path}")
    if not path.is_file():
        raise AssertionError(f"Expected a file, got: {path}")
    return path.read_text(encoding="utf-8")


def assert_file_exists(path: Path) -> None:
    if not path.exists():
        raise AssertionError(f"Expected path to exist: {path}")


def assert_file_not_exists(path: Path) -> None:
    if path.exists():
        raise AssertionError(f"Expected path NOT to exist: {path}")


def assert_file_contains(path: Path, text: str) -> None:
    content = read_file(path)
    if text not in content:
        raise AssertionError(
            f"Expected {path} to contain {text!r}.\n\n"
            f"Actual content:\n{content}"
        )


def assert_file_not_contains(path: Path, text: str) -> None:
    content = read_file(path)
    if text in content:
        raise AssertionError(
            f"Expected {path} NOT to contain {text!r}.\n\n"
            f"Actual content:\n{content}"
        )


def assert_file_changed(path: Path, before: str) -> None:
    after = read_file(path)
    if before == after:
        raise AssertionError(
            f"{path} was expected to change but remained identical."
        )


# ---------------------------------------------------------------------------
# AST helpers
# ---------------------------------------------------------------------------


def parse_python(path: Path) -> ast.AST:
    content = read_file(path)
    try:
        return ast.parse(content, filename=str(path))
    except SyntaxError as exc:
        raise AssertionError(
            f"Invalid Python syntax in {path}: {exc}"
        ) from exc


def get_function_names(path: Path) -> list[str]:
    tree = parse_python(path)
    return [
        node.name
        for node in ast.walk(tree)
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
    ]


def assert_function_exists(path: Path, name: str) -> None:
    functions = get_function_names(path)
    if name not in functions:
        raise AssertionError(
            f"Function {name!r} not found in {path}.\n"
            f"Functions found: {functions}"
        )


def assert_function_not_exists(path: Path, name: str) -> None:
    functions = get_function_names(path)
    if name in functions:
        raise AssertionError(
            f"Function {name!r} still exists in {path}."
        )
