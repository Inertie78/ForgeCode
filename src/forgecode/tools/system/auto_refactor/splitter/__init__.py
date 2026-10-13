# tools/system/auto_refactor/splitter/__init__.py

"""
Génération du code refactoré à partir d'un pattern détecté.

Package découpé en sous-modules :
    - common  : helpers partagés (indentation, extraction AST)
    - classic : cas guards + 1 helper (sans régions)
    - regions : cas multi-régions avec setups en paramètres (#29-ter)

API publique : split_function(source, pattern) -> str | None
"""

from __future__ import annotations

from ..analyzer import FunctionPattern
from .classic import render_classic_split
from .common import detect_indentation
from .regions import render_regions_split


def split_function(
    source: str,
    pattern: FunctionPattern,
) -> str | None:
    """
    Génère le code refactoré de la fonction.

    Args:
        source: code source complet du fichier (pour mesurer l'indent).
        pattern: pattern splittable.

    Returns:
        Le nouveau code de la fonction + ses helpers (déjà indenté),
        OU None si le pattern n'est pas splittable.
    """
    if not pattern.is_splittable:
        return None

    func_indent = detect_indentation(source, pattern.lineno)
    if func_indent is None:
        return None

    # Cas spécial : pattern "régions" (#29-bis, optimisé #29-ter)
    if pattern.regions:
        return render_regions_split(pattern, func_indent)

    # Cas classique : guards + 1 helper
    return render_classic_split(pattern, func_indent)


__all__ = ["split_function"]
