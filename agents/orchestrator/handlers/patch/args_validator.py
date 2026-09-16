# agents/orchestrator/handlers/patch/args_validator.py

"""
Validation des arguments du step PATCH.

Responsabilité unique : vérifier path et instructions.
"""

from __future__ import annotations

from typing import Any

from .constants import (
    ERROR_NO_INSTRUCTIONS,
    ERROR_NO_PATH,
    INSTRUCTIONS_KEY,
    PATH_KEY,
)


# ---------------------------------------------------------------------------
# RESULT TYPE
# ---------------------------------------------------------------------------

class PatchArgs:
    """Arguments validés du step PATCH."""

    def __init__(
        self,
        path: str,
        instructions: str,
    ) -> None:
        self.path = path
        self.instructions = instructions


class ValidationResult:
    """Résultat de la validation."""

    def __init__(
        self,
        args: PatchArgs | None = None,
        error: str | None = None,
    ) -> None:
        self._args = args
        self._error = error

    @property
    def ok(self) -> bool:
        return self._args is not None

    @property
    def args(self) -> PatchArgs:
        if self._args is None:
            raise RuntimeError("ValidationResult has no args")
        return self._args

    @property
    def error(self) -> str | None:
        return self._error

    def get_error(self) -> str:
        if self._error is None:
            raise RuntimeError("ValidationResult has no error")
        return self._error


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

def validate_patch_args(
    step: dict[str, Any],
) -> ValidationResult:
    """
    Valide les arguments d'un step PATCH.

    Args:
        step: Step brut

    Returns:
        ValidationResult avec args OU error
    """
    # 1. Valider path
    path = step.get(PATH_KEY)

    if not path:
        return ValidationResult(error=ERROR_NO_PATH)

    # 2. Valider instructions
    instructions = step.get(INSTRUCTIONS_KEY)

    if not instructions or not isinstance(instructions, str):
        return ValidationResult(error=ERROR_NO_INSTRUCTIONS)

    return ValidationResult(
        args=PatchArgs(path=path, instructions=instructions)
    )
