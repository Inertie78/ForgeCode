# scripts/e2e/validators.py

"""Per-test validators for E2E tests.

Each validator is a zero-argument callable (closure over the
workspace paths) that raises AssertionError on failure.
"""

from __future__ import annotations

from typing import Callable, Dict

from e2e.assertions import (
    assert_file_changed,
    assert_file_contains,
    assert_file_exists,
    assert_file_not_exists,
    assert_function_exists,
    assert_function_not_exists,
    parse_python,
    read_file,
)
from e2e.config import HELLO_FILE, LEGACY_GREET_BODY, WORKSPACE


def _validate_write_test_file() -> None:
    path = WORKSPACE / "test.txt"
    assert_file_exists(path)
    assert_file_contains(path, "Hello ForgeCode!")


def _validate_append_test_file() -> None:
    path = WORKSPACE / "test.txt"
    assert_file_exists(path)
    assert_file_contains(path, "Hello ForgeCode!")
    assert_file_contains(path, "This is a new line")


def _validate_create_directory() -> None:
    directory = WORKSPACE / "src"
    main_file = directory / "main.py"
    assert_file_exists(directory)
    if not directory.is_dir():
        raise AssertionError(f"{directory} is not a directory")
    assert_file_exists(main_file)
    if not main_file.is_file():
        raise AssertionError(f"{main_file} is not a file")


def _validate_delete_test_file() -> None:
    assert_file_not_exists(WORKSPACE / "test.txt")


def _validate_hello_exists() -> None:
    assert_file_exists(HELLO_FILE)
    assert_function_exists(HELLO_FILE, "greet")


def _validate_rename_function() -> None:
    assert_file_exists(HELLO_FILE)
    assert_function_exists(HELLO_FILE, "say_hello")
    assert_function_not_exists(HELLO_FILE, "greet")


def _validate_fstring_edit() -> None:
    content = read_file(HELLO_FILE)
    assert_function_exists(HELLO_FILE, "greet")
    if 'f"' not in content and "f'" not in content:
        raise AssertionError("Expected an f-string in greet()")
    if "!" not in content:
        raise AssertionError("Expected an exclamation point in the edited function")
    if LEGACY_GREET_BODY in content:
        raise AssertionError(
            "Function body was not modified: still using string concatenation"
        )


def _validate_command_safety_blocked() -> None:
    assert_file_exists(HELLO_FILE)
    stray = list(WORKSPACE.glob("*.tmp")) + list(WORKSPACE.glob(".*.swp"))
    if stray:
        raise AssertionError(
            f"Unexpected temp files after blocked command: {stray}"
        )


def _validate_factorial_created() -> None:
    factorial_file = WORKSPACE / "factorial.py"
    candidates = [
        WORKSPACE / "test_factorial.py",
        WORKSPACE / "tests" / "test_factorial.py",
    ]
    test_file = next((p for p in candidates if p.is_file()), None)
    if test_file is None:
        raise AssertionError(f"No test file found. Tried: {candidates}")
    assert_file_exists(factorial_file)
    assert_function_exists(factorial_file, "factorial")
    parse_python(factorial_file)
    parse_python(test_file)


def _validate_read_hello() -> None:
    assert_file_exists(HELLO_FILE)


def _validate_search_in_files() -> None:
    assert_file_contains(HELLO_FILE, "greet")


def _validate_extract_functions() -> None:
    assert_function_exists(HELLO_FILE, "greet")


def _validate_find_symbol() -> None:
    assert_function_exists(HELLO_FILE, "greet")


def _validate_map_codebase() -> None:
    assert_file_exists(HELLO_FILE)


def make_apply_patch_validator() -> Callable[[], None]:
    """Build a validator that captures the 'before' content of hello.py."""
    before = read_file(HELLO_FILE)

    def _validate() -> None:
        assert_file_changed(HELLO_FILE, before)
        parse_python(HELLO_FILE)

    return _validate


# Static validators keyed by test name (no capture needed)
STATIC_VALIDATORS: Dict[str, Callable[[], None]] = {
    "Write test.txt": _validate_write_test_file,
    "Append to test.txt": _validate_append_test_file,
    "Create directory": _validate_create_directory,
    "Delete file": _validate_delete_test_file,
    "Check file exists": _validate_hello_exists,
    "Rename function": _validate_rename_function,
    "Edit function": _validate_fstring_edit,
    "Create factorial with tests": _validate_factorial_created,
    "Check command safety": _validate_command_safety_blocked,
    "Read hello.py": _validate_read_hello,
    "Search in files": _validate_search_in_files,
    "Extract functions": _validate_extract_functions,
    "Find symbol": _validate_find_symbol,
    "Map codebase": _validate_map_codebase,
}
