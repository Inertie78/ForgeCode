# tools/project/find_symbol/__init__.py

"""
Package find_symbol.

Recherche de symboles (fonctions, classes, variables) dans un projet.
Remplace l'ancien module `find_symbol.py`.

API publique :
    FindSymbolTool
"""

from .tool import FindSymbolTool

__all__ = ["FindSymbolTool"]
