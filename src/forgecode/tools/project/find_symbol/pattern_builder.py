# tools/project/find_symbol/pattern_builder.py

from __future__ import annotations

from .constants import (
    ALL_LANGUAGES,
    ALL_SYMBOL_TYPES,
    LANGUAGE_EXTENSIONS,
    PATTERNS,
)


def get_languages(language: str) -> list[str]:
    """
    Retourne la liste des langages à parcourir.

    Si `language == "all"`, retourne tous les langages connus.
    """
    if language == ALL_LANGUAGES:
        return list(PATTERNS.keys())

    if language not in PATTERNS:
        return []

    return [language]


def get_patterns_for_language(language: str) -> dict[str, str]:
    """Retourne les patterns associés à un langage."""
    return PATTERNS.get(language, {})


def select_types(patterns: dict[str, str], symbol_type: str) -> list[str]:
    """
    Retourne les types de symboles à chercher.

    Si `symbol_type == "all"`, retourne tous les types du langage.
    """
    if symbol_type == ALL_SYMBOL_TYPES:
        return list(patterns.keys())

    return [symbol_type] if symbol_type in patterns else []


def get_extensions_for_language(language: str) -> set[str]:
    """Retourne les extensions autorisées pour un langage."""
    return LANGUAGE_EXTENSIONS.get(language, set())
