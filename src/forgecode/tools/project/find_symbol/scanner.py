# tools/project/find_symbol/scanner.py

from __future__ import annotations

from pathlib import Path
from typing import Any

from .file_filter import should_process_file
from .pattern_builder import (
    get_extensions_for_language,
    get_languages,
    get_patterns_for_language,
    select_types,
)
from .searcher import search_in_file


def _scan_language(
    root_path: Path,
    language: str,
    symbol_name: str,
    symbol_type: str,
) -> list[dict[str, Any]]:
    """Parcourt tous les fichiers d'un langage donné."""
    patterns = get_patterns_for_language(language)
    if not patterns:
        return []

    types_to_search = select_types(patterns, symbol_type)
    if not types_to_search:
        return []

    extensions = get_extensions_for_language(language)
    if not extensions:
        return []

    results: list[dict[str, Any]] = []

    for file_path in root_path.rglob("*"):
        if not should_process_file(file_path, root_path, extensions):
            continue

        results.extend(
            search_in_file(
                path=file_path,
                root=root_path,
                patterns=patterns,
                types_to_search=types_to_search,
                symbol_name=symbol_name,
                language=language,
            )
        )

    return results


def scan_project(
    root: str,
    symbol_name: str,
    symbol_type: str,
    language: str,
) -> list[dict[str, Any]]:
    """
    Scanne un projet à la recherche d'un symbole.

    Args:
        root: chemin racine du projet
        symbol_name: nom exact du symbole recherché
        symbol_type: "function", "class", "variable", "method" ou "all"
        language: "python", "javascript" ou "all"

    Returns:
        Liste de dicts contenant name, symbol, type, file, line, language, content

    Raises:
        FileNotFoundError: si `root` n'existe pas
    """
    root_path = Path(root).resolve()

    if not root_path.exists():
        raise FileNotFoundError(f"Root directory not found: {root}")

    languages = get_languages(language)
    results: list[dict[str, Any]] = []

    for lang in languages:
        results.extend(
            _scan_language(
                root_path=root_path,
                language=lang,
                symbol_name=symbol_name,
                symbol_type=symbol_type,
            )
        )

    return results
