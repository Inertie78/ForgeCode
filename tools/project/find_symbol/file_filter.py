# tools/project/find_symbol/file_filter.py

from __future__ import annotations

from pathlib import Path

from .constants import IGNORE_DIRS


def is_ignored(path: Path, root: Path) -> bool:
    """
    Vérifie si un chemin passe par un dossier ignoré.

    Corrige le bug de l'ancien code qui ne testait que `path.name`
    (le nom du fichier) au lieu du chemin complet.
    """
    try:
        relative = path.relative_to(root)
    except ValueError:
        # Le chemin n'est pas sous root → ignorer par sécurité
        return True

    # Vérifier chaque partie du chemin (dossiers + nom final)
    return any(part in IGNORE_DIRS for part in relative.parts)


def has_valid_extension(path: Path, extensions: set[str]) -> bool:
    """Vérifie que l'extension du fichier est dans l'ensemble attendu."""
    if not extensions:
        return False

    return path.suffix.lower() in extensions


def should_process_file(
    path: Path,
    root: Path,
    extensions: set[str],
) -> bool:
    """
    Décide si un fichier doit être scanné.

    Critères :
        - ce n'est pas un dossier
        - son chemin ne traverse pas un dossier ignoré
        - son extension est autorisée
    """
    if path.is_dir():
        return False

    if is_ignored(path, root):
        return False

    return has_valid_extension(path, extensions)
