# tools/system/auto_refactor/args.py

"""Arguments du tool auto_refactor."""

from __future__ import annotations

from pydantic import BaseModel, Field


class AutoRefactorArgs(BaseModel):
    """
    Arguments acceptés par AutoRefactorTool.

    Contrat v1 : on ne supporte que Python, avec un seuil de
    complexité A ou B (radon).
    """

    path: str = Field(
        ...,
        min_length=1,
        description="Chemin relatif à la sandbox du fichier à refactorer.",
    )

    max_rank: str = Field(
        default="B",
        pattern=r"^[AB]$",
        description=(
            "Rang radon maximal accepté (A ou B uniquement en v1). "
            "Les fonctions au-dessus de ce rang sont candidats au split."
        ),
    )

    target_rank: str = Field(
        default="B",
        pattern=r"^[AB]$",
        description=(
            "Rang radon visé après refactorisation (A ou B). "
            "Utilisé pour valider le résultat."
        ),
    )

    max_iterations: int = Field(
        default=3,
        ge=1,
        le=5,
        description=(
            "Nombre maximal d'itérations de split récursif. "
            "Chaque itération re-analyse le fichier et splitte "
            "les fonctions encore complexes."
        ),
    )

    normalize: bool = Field(
        default=False,
        description=(
            "Si True, normalise l'AST global après le split "
            "(retire les parenthèses superflues, normalise "
            "l'indentation). Supprime aussi les commentaires : "
            "à activer explicitement (défaut False)."
        ),
    )


__all__ = ["AutoRefactorArgs"]
