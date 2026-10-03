# agents/orchestrator/patch_pipeline/patch_normalizer.py

from __future__ import annotations

from pathlib import Path
from typing import Any

from .constants import DEV_NULL


def _split_path_and_suffix(remainder: str) -> tuple[str, str]:
    """Sépare un chemin de son suffixe (timestamp après tabulation)."""
    if "\t" in remainder:
        raw_path, suffix = remainder.split("\t", 1)
        return raw_path, "\t" + suffix
    return remainder, ""


def _newline_of(line: str) -> str:
    return "\n" if line.endswith("\n") else ""


def _normalize_path_against_workspace(
    raw_path: str,
    workspace: Path,
) -> str:
    """
    Normalise un chemin de diff relativement au workspace.
    Raise ValueError si le chemin sort du workspace.
    """
    path = Path(raw_path)

    if path.is_absolute():
        absolute = path.resolve(strict=False)
        try:
            relative = absolute.relative_to(workspace)
        except ValueError as exc:
            raise ValueError(
                f"Patch contains a path outside the workspace: {absolute}"
            ) from exc
        return relative.as_posix()

    # Chemin relatif : retirer le nom du workspace s'il est en tête
    parts = path.parts
    if parts and parts[0] == workspace.name:
        path = Path(*parts[1:])

    candidate = (workspace / path).resolve(strict=False)

    try:
        relative = candidate.relative_to(workspace)
    except ValueError as exc:
        raise ValueError(
            f"Patch contains a path outside the workspace: {candidate}"
        ) from exc

    return relative.as_posix()


def _normalize_diff_line(
    line: str,
    workspace: Path,
) -> str:
    """Normalise une ligne --- ou +++ d'un unified diff."""
    prefix = line[:4]
    remainder = line[4:].rstrip("\r\n")

    raw_path, suffix = _split_path_and_suffix(remainder)
    raw_path = raw_path.strip()
    newline = _newline_of(line)

    if raw_path == DEV_NULL:
        return f"{prefix}{DEV_NULL}{suffix}{newline}"

    normalized_path = _normalize_path_against_workspace(raw_path, workspace)
    return f"{prefix}{normalized_path}{suffix}{newline}"


def normalize_patch_paths(
    patch: str,
    workspace_root: str | Path | None,
) -> str:
    """
    Normalise et valide les chemins d'un unified diff.

    - Convertit les chemins absolus en relatifs au workspace
    - Retire le préfixe <workspace_name> le cas échéant
    - Rejette les chemins hors workspace
    - Préserve les suffixes (timestamps) et les marqueurs /dev/null
    """
    if not isinstance(patch, str):
        raise TypeError("patch must be a string")

    if not patch.strip():
        return patch

    if workspace_root is None:
        return patch

    workspace = Path(workspace_root).resolve()

    normalized: list[str] = []

    for line in patch.splitlines(keepends=True):
        if not (line.startswith("--- ") or line.startswith("+++ ")):
            normalized.append(line)
            continue

        normalized.append(_normalize_diff_line(line, workspace))

    return "".join(normalized)


# Compat : garder l'ancien nom comme alias
_normalize_patch_paths = normalize_patch_paths


# Type hint utilisé dans le module parent pour Any
_ = Any
