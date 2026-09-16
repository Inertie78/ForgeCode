# tools/patch/apply_patch/path_validator.py

from __future__ import annotations

from pathlib import Path

from .constants import (
    DEV_NULL,
    FILE_HEADER_NEW,
    FILE_HEADER_OLD,
)


def _collect_header_paths(patch: str) -> list[str]:
    """Récupère les chemins des lignes --- et +++ du patch."""
    paths: list[str] = []

    for line in patch.splitlines():
        if line.startswith(FILE_HEADER_OLD):
            paths.append(line[len(FILE_HEADER_OLD):])
        elif line.startswith(FILE_HEADER_NEW):
            paths.append(line[len(FILE_HEADER_NEW):])

    return paths


def _strip_git_prefix(raw: str) -> str:
    """Retire le préfixe a/ ou b/ typique des patches git."""
    if raw.startswith("a/"):
        return raw[2:]
    if raw.startswith("b/"):
        return raw[2:]
    return raw


def _clean_path(raw: str) -> str:
    """Nettoie un chemin de header (espaces, tabulations)."""
    raw = raw.strip()

    if "\t" in raw:
        raw = raw.split("\t", 1)[0].strip()

    return raw


def _is_inside_root(path: Path, root: Path) -> bool:
    """Vérifie que `path` résolu est bien sous `root`."""
    try:
        path.resolve().relative_to(root)
        return True
    except (OSError, ValueError):
        return False


def _validate_one_path(raw: str, root: Path) -> str | None:
    """
    Valide un chemin unique.

    Returns:
        None si OK, sinon message d'erreur.
    """
    raw = _clean_path(raw)

    if raw == DEV_NULL:
        return None

    raw = _strip_git_prefix(raw)

    if not raw:
        return "Patch contains an empty file path."

    candidate = Path(raw)

    resolved = (
        candidate.resolve()
        if candidate.is_absolute()
        else (root / candidate).resolve()
    )

    if not _is_inside_root(resolved, root):
        return (
            "Patch contains a path outside the workspace: "
            f"{raw}"
        )

    return None


def validate_patch_paths(patch: str, cwd: str) -> str | None:
    """
    Vérifie que tous les chemins du patch sont dans le workspace.

    Returns:
        None si valide, sinon message d'erreur.
    """
    root = Path(cwd).resolve()
    headers = _collect_header_paths(patch)

    if not headers:
        return "Patch does not contain file paths."

    for raw in headers:
        error = _validate_one_path(raw, root)
        if error is not None:
            return error

    return None
