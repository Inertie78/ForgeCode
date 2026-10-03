# tools/patch/apply_patch/hunk_validator.py

from __future__ import annotations

from typing import TypedDict

from .constants import NO_NEWLINE_MARKER


class HunkCounts(TypedDict):
    old: int
    new: int


def count_hunk_lines(hunk_lines: list[str]) -> HunkCounts | str:
    """
    Compte les lignes old/new d'un hunk.

    Règles :
        ' ' (context) → old +1, new +1
        '-' (delete)  → old +1
        '+' (add)     → new +1
        '\\ No newline at end of file' → ignorée

    Returns:
        HunkCounts en cas de succès
        str (message d'erreur) en cas de format invalide
    """
    old_count = 0
    new_count = 0

    for line in hunk_lines:
        if line == NO_NEWLINE_MARKER:
            continue

        if not line:
            return "Invalid unified diff: empty line inside hunk."

        prefix = line[0]

        if prefix == " ":
            old_count += 1
            new_count += 1
        elif prefix == "-":
            old_count += 1
        elif prefix == "+":
            new_count += 1
        else:
            return (
                "Invalid unified diff: malformed hunk line: "
                f"{line!r}"
            )

    return {"old": old_count, "new": new_count}


def validate_hunk_counts(
    expected_old: int,
    expected_new: int,
    actual: HunkCounts,
) -> str | None:
    """Compare les compteurs attendus et réels."""
    if actual["old"] != expected_old:
        return (
            "Invalid unified diff: hunk old-line count mismatch: "
            f"expected {expected_old}, got {actual['old']}."
        )

    if actual["new"] != expected_new:
        return (
            "Invalid unified diff: hunk new-line count mismatch: "
            f"expected {expected_new}, got {actual['new']}."
        )

    return None
