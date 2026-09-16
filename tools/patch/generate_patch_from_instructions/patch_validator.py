# tools/patch/generate_patch_from_instructions/patch_validator.py

from __future__ import annotations

import re

from .diff_generator import _normalize

from typing import Any

_HUNK_PATTERN = re.compile(
    r"^@@ "
    r"-(\d+)(?:,(\d+))? "
    r"\+(\d+)(?:,(\d+))? "
    r"@@(?: .*)?$"
)


# ---------------------------------------------------------
# Helpers de validation
# ---------------------------------------------------------

def _check_header(lines: list[str]) -> str | None:
    """Vérifie la présence des en-têtes --- et +++."""
    if not lines[0].startswith("--- "):
        return "Generated patch is missing the --- header."
    if not lines[1].startswith("+++ "):
        return "Generated patch is missing the +++ header."
    return None


def _is_forbidden_header(line: str) -> bool:
    """Vérifie si une ligne est un en-tête interdit dans un hunk."""
    return line.startswith("--- ") or line.startswith("+++ ")


def _count_hunk_lines(
    lines: list[str],
    index: int,
) -> tuple[int, int, int, str | None]:
    """
    Compte les lignes old/new dans un hunk à partir de `index`.

    Retourne (actual_old, actual_new, next_index, error).
    """
    actual_old = 0
    actual_new = 0

    while index < len(lines):
        line = lines[index]

        if line.startswith("@@ "):
            break

        if _is_forbidden_header(line):
            return (
                actual_old,
                actual_new,
                index,
                f"Malformed generated patch: unexpected header at line {index + 1}.",
            )

        if line == "\\ No newline at end of file":
            index += 1
            continue

        if not line:
            return (
                actual_old,
                actual_new,
                index,
                f"Malformed generated patch: empty hunk line at line {index + 1}.",
            )

        prefix = line[0]

        if prefix == " ":
            actual_old += 1
            actual_new += 1
        elif prefix == "-":
            actual_old += 1
        elif prefix == "+":
            actual_new += 1
        else:
            return (
                actual_old,
                actual_new,
                index,
                f"Malformed generated patch: invalid hunk line at line {index + 1}: {line!r}",
            )

        index += 1

    return actual_old, actual_new, index, None


def _check_counts(
    old_count: int,
    new_count: int,
    actual_old: int,
    actual_new: int,
) -> str | None:
    """Vérifie la cohérence entre compteurs attendus et réels."""
    if actual_old != old_count:
        return (
            f"Malformed generated patch: hunk old-line count mismatch: "
            f"expected {old_count}, got {actual_old}."
        )
    if actual_new != new_count:
        return (
            f"Malformed generated patch: hunk new-line count mismatch: "
            f"expected {new_count}, got {actual_new}."
        )
    return None


def _parse_hunk_header(line: str) -> tuple[int, int] | None:
    """Parse un header @@ ... @@ et retourne (old_count, new_count)."""
    match = _HUNK_PATTERN.match(line)
    if match is None:
        return None
    old_count = int(match.group(2) or "1")
    new_count = int(match.group(4) or "1")
    return old_count, new_count


# ---------------------------------------------------------
# Validation par hunk
# ---------------------------------------------------------

def _validate_one_hunk(
    lines: list[str],
    index: int,
) -> tuple[int, str | None]:
    """
    Valide un hunk à partir de `index` (position du header @@).

    Retourne (next_index, error).
    """
    line = lines[index]

    counts = _parse_hunk_header(line)
    if counts is None:
        return (
            index,
            f"Malformed generated patch: invalid hunk header "
            f"at line {index + 1}: {line!r}",
        )

    old_count, new_count = counts
    index += 1

    actual_old, actual_new, index, error = _count_hunk_lines(lines, index)
    if error:
        return index, error

    count_error = _check_counts(old_count, new_count, actual_old, actual_new)
    if count_error:
        return index, count_error

    return index, None


def _validate_hunks(lines: list[str]) -> tuple[int, str | None]:
    """
    Valide tous les hunks après les en-têtes.

    Retourne (hunk_count, error). `error` non-None ⇒ invalide.
    """
    hunk_count = 0
    index = 2

    while index < len(lines):
        line = lines[index]

        if _is_forbidden_header(line):
            return hunk_count, (
                f"Malformed generated patch: unexpected header at line {index + 1}."
            )

        if not line.startswith("@@ "):
            return hunk_count, (
                f"Malformed generated patch: expected hunk header "
                f"at line {index + 1}: {line!r}"
            )

        index, error = _validate_one_hunk(lines, index)
        if error:
            return hunk_count, error

        hunk_count += 1

    return hunk_count, None


# ---------------------------------------------------------
# API publique
# ---------------------------------------------------------

def validate_generated_patch(patch: Any) -> str | None:
    """
    Valide la structure d'un unified diff.

    Accepte Any (les patches peuvent venir de sources non fiables).

    Retourne None si valide, un message d'erreur sinon.
    """
    if not isinstance(patch, str):
        return "Generated patch must be a string."

    if not patch.strip():
        return "Generated patch is empty."

    normalized = _normalize(patch)
    lines = normalized.splitlines()

    if len(lines) < 3:
        return "Generated patch is too short."

    error = _check_header(lines)
    if error:
        return error

    hunk_count, error = _validate_hunks(lines)
    if error:
        return error

    if hunk_count == 0:
        return "Generated patch is missing an @@ hunk."

    return None
