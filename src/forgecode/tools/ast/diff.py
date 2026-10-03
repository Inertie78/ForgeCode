# tools/ast/diff.py

from __future__ import annotations
import difflib
from typing import List

class DiffGenerator:
    """
    Génère un diff unifié propre et stable entre deux versions de code.
    """

    def generate(self, old_code: str, new_code: str, path: str) -> str:
        # Normalisation : éviter les diffs parasites
        old_lines = old_code.rstrip().splitlines()
        new_lines = new_code.rstrip().splitlines()

        # Génération du diff unifié
        diff = difflib.unified_diff(
            old_lines,
            new_lines,
            fromfile=path,
            tofile=path,
            lineterm="",
        )

        # Retour propre
        diff_text = "\n".join(diff)

        # Si aucun changement → diff vide mais explicite
        if not diff_text.strip():
            return f"--- {path}\n+++ {path}\n# No changes"

        return diff_text

    @staticmethod
    def generate_diff(old: str, new: str) -> str:
        """
        Retourne un diff unifié (format GNU) entre old et new.
        """
        old_lines = old.splitlines(keepends=True)
        new_lines = new.splitlines(keepends=True)

        diff: List[str] = list(
            difflib.unified_diff(
                old_lines,
                new_lines,
                fromfile="old",
                tofile="new",
                lineterm=""
            )
        )

        # Le test accepte un string, pas une liste
        return "".join(diff)
