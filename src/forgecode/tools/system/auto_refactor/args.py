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


__all__ = ["AutoRefactorArgs"]
