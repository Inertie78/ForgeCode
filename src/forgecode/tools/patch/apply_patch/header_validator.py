# tools/patch/apply_patch/header_validator.py

from __future__ import annotations

from .constants import FILE_HEADER_NEW, FILE_HEADER_OLD


def validate_headers(lines: list[str]) -> str | None:
    """
    Vérifie les deux premières lignes d'un patch unifié.

    Doit contenir :
        --- fichier
        +++ fichier

    Returns:
        None si valide, sinon message d'erreur.
    """
    if len(lines) < 3:
        return "Invalid unified diff: patch is too short."

    if not lines[0].startswith(FILE_HEADER_OLD):
        return "Invalid unified diff: missing --- file header."

    if not lines[1].startswith(FILE_HEADER_NEW):
        return "Invalid unified diff: missing +++ file header."

    return None
