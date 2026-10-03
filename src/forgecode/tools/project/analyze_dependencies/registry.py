# tools/project/analyze_dependencies/registry.py

"""Table de dispatch filename → parser."""

from __future__ import annotations

from .base import DependencyParser
from .parsers import PARSERS


def build_registry() -> dict[str, DependencyParser]:
    """
    Construit la table filename → instance de parser.

    Chaque parser déclare ses `filenames`. On instancie une
    fois et on associe chaque filename à cette instance.
    """
    registry: dict[str, DependencyParser] = {}

    for parser_class in PARSERS:
        instance = parser_class()
        for filename in instance.filenames:
            if filename in registry:
                raise ValueError(
                    f"Duplicate parser for '{filename}': "
                    f"{type(registry[filename]).__name__} and "
                    f"{parser_class.__name__}"
                )
            registry[filename] = instance

    return registry


__all__ = ["build_registry"]
