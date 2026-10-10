# tools/system/run_pylint/args.py

"""Arguments du tool run_pylint."""

from __future__ import annotations

from pydantic import BaseModel, Field


class RunPylintArgs(BaseModel):
    """Arguments acceptés par RunPylintTool."""

    path: str = Field(
        default=".",
        min_length=1,
        description=(
            "Chemin relatif à la sandbox (fichier ou dossier) "
            "sur lequel lancer pylint."
        ),
    )

    timeout: int = Field(
        default=60,
        ge=1,
        le=300,
        description="Timeout en secondes.",
    )

    fail_under: float = Field(
        default=10.0,
        ge=0.0,
        le=10.0,
        description=(
            "Score pylint minimum requis pour considérer "
            "le tool comme réussi."
        ),
    )

    max_output: int = Field(
        default=8000,
        ge=1,
        description="Taille maximale de la sortie brute conservée.",
    )


__all__ = ["RunPylintArgs"]
