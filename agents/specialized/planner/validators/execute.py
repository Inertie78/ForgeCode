# agents/specialized/planner/validators/execute.py

"""
Validator pour les steps d'exécution.

Responsabilité unique : normaliser un step de type 'execute'.
"""

from __future__ import annotations

from typing import Any

from ..constants import (
    DEFAULT_MAX_OUTPUT,
    DEFAULT_NO_COMMAND,
    DEFAULT_TIMEOUT,
)


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

def validate_execute(
    step: dict[str, Any],
) -> dict[str, Any]:
    """
    Normalise un step execute.

    S'assure que 'command' est présent et que 'tool' est 'run_command'.

    Args:
        step: Step à normaliser

    Returns:
        Step normalisé
    """
    command = _extract_command(step)

    return {
        "type": "execute",
        "tool": "run_command",
        "command": command,
        "timeout": step.get("timeout", DEFAULT_TIMEOUT),
        "max_output": step.get("max_output", DEFAULT_MAX_OUTPUT),
    }


# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------

def _extract_command(step: dict[str, Any]) -> str:
    """Extrait la commande du step."""
    command = step.get("command", "")

    if not command:
        command = step.get("content", "")

    if not command:
        return DEFAULT_NO_COMMAND

    return command
