# tools/system/run_xenon/args.py

"""Arguments du tool run_xenon."""

from __future__ import annotations

from pydantic import BaseModel, Field


# Rangs de complexité cyclomatique (radon) :
#   A : 1-5     (simple)
#   B : 6-10    (légèrement complexe)
#   C : 11-20   (complexe)
#   D : 21-30   (très complexe)
#   E : 31-40   (extrêmement complexe)
#   F : 41+     (ingérable)

RANK_PATTERN = r"^[A-F]$"


class RunXenonArgs(BaseModel):
    """Arguments acceptés par RunXenonTool."""

    path: str = Field(
        default=".",
        min_length=1,
        description=(
            "Chemin relatif à la sandbox (fichier ou dossier) "
            "sur lequel mesurer la complexité."
        ),
    )

    max_absolute: str = Field(
        default="B",
        pattern=RANK_PATTERN,
        description=(
            "Rang maximal accepté pour un bloc individuel (A-F). "
            "Défaut projet : B."
        ),
    )

    max_modules: str = Field(
        default="B",
        pattern=RANK_PATTERN,
        description=(
            "Rang maximal accepté pour un module entier (A-F). "
            "Défaut projet : B."
        ),
    )

    timeout: int = Field(
        default=60,
        ge=1,
        le=300,
        description="Timeout en secondes.",
    )

    max_output: int = Field(
        default=8000,
        ge=1,
        description="Taille maximale de la sortie brute conservée.",
    )


__all__ = ["RunXenonArgs", "RANK_PATTERN"]
