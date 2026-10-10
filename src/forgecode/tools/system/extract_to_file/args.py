# tools/system/extract_to_file/args.py

"""Arguments du tool extract_to_file."""

from __future__ import annotations

from pydantic import BaseModel, Field, model_validator


class ExtractToFileArgs(BaseModel):
    """
    Arguments acceptés par ExtractToFileTool.

    Contrat :
        - source      : fichier à lire (doit exister)
        - target      : fichier à créer (ne doit PAS exister)
        - instructions : description de ce qu'il faut extraire
        - language    : langage du code généré (défaut python)
    """

    source: str = Field(
        ...,
        min_length=1,
        description="Chemin relatif à la sandbox du fichier source.",
    )

    target: str = Field(
        ...,
        min_length=1,
        description="Chemin relatif à la sandbox du fichier à créer.",
    )

    instructions: str = Field(
        ...,
        min_length=1,
        description=(
            "Description de ce qu'il faut extraire du fichier source "
            "(ex : 'the User, Order, Product classes with their methods')."
        ),
    )

    language: str = Field(
        default="python",
        min_length=1,
        description="Langage du code généré (utilisé dans le prompt).",
    )

    max_output: int = Field(
        default=16000,
        ge=1,
        description="Taille maximale du contenu généré accepté.",
    )

    @model_validator(mode="after")
    def _check_source_and_target_differ(self) -> "ExtractToFileArgs":
        """source et target doivent être deux chemins différents."""
        if self.source == self.target:
            raise ValueError(
                "source and target must be different files"
            )
        return self


__all__ = ["ExtractToFileArgs"]
