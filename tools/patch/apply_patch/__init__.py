# tools/patch/apply_patch/__init__.py

"""
Package apply_patch.

Applique un unified diff dans le workspace.
Remplace l'ancien module `apply_patch.py`.

API publique :
    ApplyPatchTool
"""

from .tool import ApplyPatchTool

__all__ = ["ApplyPatchTool"]
