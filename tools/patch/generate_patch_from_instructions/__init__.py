# tools/patch/generate_patch_from_instructions/__init__.py

"""
Package generate_patch_from_instructions.

Génère un unified diff à partir d'instructions en langage naturel.
Remplace l'ancien module du même nom.
"""

from .tool import GeneratePatchFromInstructionsTool

__all__ = ["GeneratePatchFromInstructionsTool"]
