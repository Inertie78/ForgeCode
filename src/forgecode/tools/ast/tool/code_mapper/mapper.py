# tools/ast/tool/code_mapper/mapper.py

from __future__ import annotations

from pathlib import Path
from typing import Any

from .directory_mapper import map_directory
from .file_mapper import map_single_file


def _format_single_file(structure: dict[str, Any]) -> str:
    """Formate un seul fichier mappé pour l'affichage."""
    parts = [
        f"📁 {structure.get('file', 'file')} "
        f"({structure.get('total_lines', 0)} lines)"
    ]

    for func in structure.get('functions', []):
        parts.append(f"  📌 {func['name']} (line {func['line']})")

    for cls in structure.get('classes', []):
        parts.append(f"  📦 {cls['name']} (line {cls['line']})")

    for imp in structure.get('imports', [])[:3]:
        parts.append(f"  📦 {imp['content']}")

    return "\n".join(parts)


def _map_file(path: Path) -> dict[str, Any]:
    """Mappe un fichier unique."""
    try:
        content = path.read_text(encoding='utf-8', errors='ignore')
        structure = map_single_file(content, path)
    except Exception as exc:
        return {
            "success": False,
            "error": f"Failed to read file: {exc}",
            "modified": False,
        }

    return {
        "success": True,
        "output": structure,
        "formatted": _format_single_file(structure),
        "modified": False,
    }


def code_mapper(
    path_str: str,
    logger,
) -> dict[str, Any]:
    """
    Mappe la structure du code.

    - Si `path_str` est un dossier → parcours récursif
    - Si `path_str` est un fichier → mapping unique
    - Sinon → erreur
    """
    path = Path(path_str)

    if path.is_dir():
        return map_directory(path, logger)

    if path.is_file():
        return _map_file(path)

    return {
        "success": False,
        "error": f"Path not found: {path_str}",
        "modified": False,
    }
