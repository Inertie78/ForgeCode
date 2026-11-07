# tools/ast/tool/code_mapper/directory_mapper.py

from __future__ import annotations

import os

from pathlib import Path
from typing import Any

from .file_mapper import map_single_file

_MAX_DEPTH = 20  # éviter les récursions profondes / symlinks

# Extensions à analyser
_ANALYZED_EXTENSIONS = frozenset({
    '.py', '.txt', '.js', '.html', '.css', '.json',
    '.xml', '.md', '.yml', '.yaml', '.toml', '.ini',
})

# Fragments de chemin à ignorer
_IGNORED_PATH_PARTS = ('.git', '__pycache__', 'node_modules')

# Nombre max de fichiers affichés
_MAX_FILES_DISPLAYED = 10
_MAX_FUNCS_PER_FILE = 3
_MAX_CLASSES_PER_FILE = 3
_MAX_IMPORTS_PER_FILE = 2


def _should_skip_file(file_path: Path) -> bool:
    """Détermine si un fichier doit être ignoré."""
    if file_path.suffix not in _ANALYZED_EXTENSIONS:
        return True

    # Dossiers cachés
    if any(part.startswith('.') for part in file_path.parts):
        return True

    # Dossiers techniques
    path_str = str(file_path)
    if any(fragment in path_str for fragment in _IGNORED_PATH_PARTS):
        return True

    return False


def _read_file_safely(file_path: Path, logger) -> str | None:
    """Lit un fichier en ignorant les erreurs."""
    try:
        return file_path.read_text(encoding='utf-8', errors='ignore')
    except Exception as exc:
        logger.debug(
            "🔧 [ASTEditTool] Could not read %s: %s",
            file_path,
            exc,
        )
        return None


def _relative_name(file_path: Path, base: Path) -> str:
    """Retourne le chemin relatif à `base` si possible."""
    try:
        return str(file_path.relative_to(base))
    except ValueError:
        return file_path.name


def _collect_structures(
    path: Path,
    logger,
) -> list[dict[str, Any]]:
    """Parcourt récursivement le dossier et collecte les structures.

    Garde-fous :
        - Profondeur limitée (_MAX_DEPTH)
        - Ignore les fichiers non-réguliers (fifo, socket, device)
        - Ignore les symlinks (pas suivis)
        - Ignore les fichiers trop gros (> 1 Mo)
    """
    structures: list[dict[str, Any]] = []
    base_depth = len(path.parts)

    for file_path in path.rglob("*"):
        # 1. Garde-fou profondeur
        if len(file_path.parts) - base_depth > _MAX_DEPTH:
            logger.debug(
                "🔧 [ASTEditTool] Skipping deep path: %s",
                file_path,
            )
            continue

        # 2. Skip non-regular files (fifo, socket, device, symlink)
        try:
            st = file_path.lstat()
        except OSError:
            continue
        if not os.path.isfile(file_path) or file_path.is_symlink():
            continue

        # 3. Skip files too large (> 1 MiB)
        if st.st_size > 1_048_576:
            logger.debug(
                "🔧 [ASTEditTool] Skipping large file: %s (%d bytes)",
                file_path,
                st.st_size,
            )
            continue

        if _should_skip_file(file_path):
            continue

        content = _read_file_safely(file_path, logger)
        if content is None:
            continue

        structure = map_single_file(content, file_path)
        structure["file"] = _relative_name(file_path, path)
        structures.append(structure)

    return structures


def _format_function_entry(func: dict[str, Any]) -> str:
    return f"    📌 {func['name']} (line {func['line']})"


def _format_class_entry(cls: dict[str, Any]) -> str:
    return f"    📦 {cls['name']} (line {cls['line']})"


def _format_import_entry(imp: dict[str, Any]) -> str:
    return f"    📦 {imp['content']}"


def _format_structure(struct: dict[str, Any]) -> list[str]:
    """Formate une structure de fichier pour l'affichage."""
    lines = [
        f"\n  📄 {struct.get('file', 'unknown')} "
        f"({struct.get('total_lines', 0)} lines)"
    ]

    funcs = struct.get('functions', [])
    for func in funcs[:_MAX_FUNCS_PER_FILE]:
        lines.append(_format_function_entry(func))
    if len(funcs) > _MAX_FUNCS_PER_FILE:
        lines.append(f"    ... and {len(funcs) - _MAX_FUNCS_PER_FILE} more functions")

    classes = struct.get('classes', [])
    for cls in classes[:_MAX_CLASSES_PER_FILE]:
        lines.append(_format_class_entry(cls))
    if len(classes) > _MAX_CLASSES_PER_FILE:
        lines.append(f"    ... and {len(classes) - _MAX_CLASSES_PER_FILE} more classes")

    imports = struct.get('imports', [])
    for imp in imports[:_MAX_IMPORTS_PER_FILE]:
        lines.append(_format_import_entry(imp))
    if len(imports) > _MAX_IMPORTS_PER_FILE:
        lines.append(f"    ... and {len(imports) - _MAX_IMPORTS_PER_FILE} more imports")

    return lines


def map_directory(path: Path, logger) -> dict[str, Any]:
    """
    Mappe récursivement un dossier.
    """
    structures = _collect_structures(path, logger)
    total_files = len(structures)

    total_functions = sum(len(s.get('functions', [])) for s in structures)
    total_classes = sum(len(s.get('classes', [])) for s in structures)

    parts = [
        f"📁 Codebase mapped: {total_files} files found",
        f"📊 Total: {total_functions} functions, {total_classes} classes",
    ]

    # Tri par nom pour un affichage stable
    structures.sort(key=lambda s: s.get('file', ''))

    for struct in structures[:_MAX_FILES_DISPLAYED]:
        parts.extend(_format_structure(struct))

    if len(structures) > _MAX_FILES_DISPLAYED:
        parts.append(
            f"\n... and {len(structures) - _MAX_FILES_DISPLAYED} more files"
        )

    return {
        "success": True,
        "output": structures,
        "formatted": "\n".join(parts),
        "modified": False,
    }
