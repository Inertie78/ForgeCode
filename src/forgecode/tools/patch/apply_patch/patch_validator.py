# tools/patch/apply_patch/patch_validator.py

from __future__ import annotations

from forgecode.core.logger import LoggerManager

from .constants import (
    FILE_HEADER_NEW,
    FILE_HEADER_OLD,
    LOG_TOOL_NAME,
)
from .header_validator import validate_headers
from .hunk_parser import is_hunk_header, parse_hunk_header
from .hunk_validator import (
    count_hunk_lines,
    validate_hunk_counts,
)
from .normalizer import normalize_patch


logger = LoggerManager.get_logger(__name__)


def _extract_hunk_lines(
    lines: list[str],
    start_index: int,
) -> tuple[list[str], int]:
    """
    Extrait les lignes d'un hunk à partir de `start_index`.

    Returns:
        (hunk_lines, next_index)
    """
    hunk_lines: list[str] = []
    index = start_index

    while index < len(lines):
        line = lines[index]

        if is_hunk_header(line):
            break

        if line.startswith(FILE_HEADER_OLD):
            return hunk_lines, index

        if line.startswith(FILE_HEADER_NEW):
            return hunk_lines, index

        hunk_lines.append(line)
        index += 1

    return hunk_lines, index


def _validate_single_hunk(
    lines: list[str],
    index: int,
) -> tuple[str | None, int]:
    """
    Valide un hunk à partir de `index`.

    Returns:
        (erreur, next_index) — erreur = None si OK
    """
    header = parse_hunk_header(lines[index])
    if header is None:
        return (
            "Invalid unified diff: malformed hunk header at "
            f"line {index + 1}: {lines[index]!r}",
            index,
        )

    hunk_lines, next_index = _extract_hunk_lines(
        lines, index + 1
    )

    counts = count_hunk_lines(hunk_lines)
    if isinstance(counts, str):
        return counts, next_index

    error = validate_hunk_counts(
        expected_old=header["old_count"],
        expected_new=header["new_count"],
        actual=counts,
    )
    if error is not None:
        return error, next_index

    return None, next_index


def _validate_hunks(lines: list[str]) -> str | None:
    """Valide tous les hunks après les headers."""
    index = 2
    hunk_count = 0

    while index < len(lines):
        line = lines[index]

        if not is_hunk_header(line):
            return (
                "Invalid unified diff: expected @@ hunk header "
                f"at line {index + 1}: {line!r}"
            )

        error, index = _validate_single_hunk(lines, index)
        if error is not None:
            return error

        hunk_count += 1

    if hunk_count == 0:
        return "Invalid unified diff: missing @@ hunk header."

    return None


def validate_patch(patch: str) -> str | None:
    """
    Valide la structure complète d'un patch unifié.

    Returns:
        None si valide, sinon message d'erreur.
    """
    if not isinstance(patch, str):
        return "Patch must be a string."

    if not patch.strip():
        logger.error(
            "🚨 [%s] Empty patch content",
            LOG_TOOL_NAME,
        )
        return "Empty or invalid patch content."

    patch = normalize_patch(patch)
    lines = patch.splitlines()

    error = validate_headers(lines)
    if error is not None:
        return error

    return _validate_hunks(lines)
