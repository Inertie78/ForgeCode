# tools/patch/apply_patch/hunk_parser.py

from __future__ import annotations

from .constants import HUNK_HEADER_PATTERN, HUNK_HEADER_PREFIX


def is_hunk_header(line: str) -> bool:
    """Vrai si la ligne commence par '@@ '."""
    return line.startswith(HUNK_HEADER_PREFIX)


def parse_hunk_header(line: str) -> dict[str, int] | None:
    """
    Parse une ligne de header de hunk : '@@ -1,3 +1,4 @@ ...'.

    Returns:
        dict avec old_start, old_count, new_start, new_count
        None si le format est invalide
    """
    match = HUNK_HEADER_PATTERN.match(line)
    if match is None:
        return None

    return {
        "old_start": int(match.group(1)),
        "old_count": int(match.group(2) or "1"),
        "new_start": int(match.group(3)),
        "new_count": int(match.group(4) or "1"),
    }
