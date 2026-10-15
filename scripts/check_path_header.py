# scripts/check_path_header.py

"""Verify that every source file starts with its project-relative path header.

Convention (Bloc 6):
- Files under src/forgecode/ use paths relative to src/forgecode/.
- Files under tests/ use paths including the tests/ prefix.

Examples:
    src/forgecode/core/context/ranking/bm25.py
    # core/context/ranking/bm25.py

    tests/test_context.py
    # tests/test_context.py

Exit code 0 if every file matches, 1 otherwise (with a report).
"""

from __future__ import annotations

import sys
from pathlib import Path

SOURCE_ROOTS = [
    (Path("src/forgecode"), "relative"),
    (Path("tests"), "full"),
]

HEADER_PREFIX = "# "


def expected_header(path: Path) -> str:
    """Return the expected header for a source file."""
    for root, mode in SOURCE_ROOTS:
        try:
            relative = path.relative_to(root)
        except ValueError:
            continue

        if mode == "full":
            relative = root / relative

        return f"{HEADER_PREFIX}{relative.as_posix()}"

    raise ValueError(
        f"{path} is not inside a configured source root"
    )


def check_file(path: Path) -> str | None:
    """Return an error message if the header is missing or incorrect."""
    try:
        with path.open("r", encoding="utf-8") as file:
            first_line = file.readline().rstrip("\r\n")
    except OSError as exc:
        return f"{path}: cannot read first line ({exc})"

    expected = expected_header(path)

    if first_line != expected:
        return (
            f"{path}\n"
            f"  expected: {expected}\n"
            f"  found:    {first_line or '<empty>'}"
        )

    return None


def main() -> int:
    missing_roots = [
        root for root, _ in SOURCE_ROOTS
        if not root.is_dir()
    ]

    if missing_roots:
        for root in missing_roots:
            print(
                f"ERROR: {root} not found "
                "(run from project root)"
            )
        return 1

    errors: list[str] = []
    checked = 0

    for root, _ in SOURCE_ROOTS:
        for py_file in sorted(root.rglob("*.py")):
            checked += 1
            error = check_file(py_file)

            if error is not None:
                errors.append(error)

    if errors:
        print(
            f"Path header check failed for "
            f"{len(errors)} file(s):\n"
        )

        for err in errors:
            print(err)
            print()

        return 1

    print(f"Path header check passed ({checked} files).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
