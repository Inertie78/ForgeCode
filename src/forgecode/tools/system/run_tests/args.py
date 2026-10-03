# tools/system/run_tests/args.py

"""Modèle d'arguments du tool run_tests."""

from __future__ import annotations

from pydantic import BaseModel, Field


class RunTestsArgs(BaseModel):
    path: str = Field(
        default=".",
        description=(
            "Chemin relatif dans la sandbox où lancer les tests "
            "(dossier projet ou tests)"
        ),
    )

    timeout: int = Field(
        default=120,
        ge=1,
        description="Timeout en secondes pour l'exécution des tests",
    )

    max_output: int = Field(
        default=8000,
        ge=100,
        description="Taille maximale de la sortie brute en caractères",
    )


__all__ = ["RunTestsArgs"]
