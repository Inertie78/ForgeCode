# agents/orchestrator/handlers/command/constants.py

"""
Constantes partagées pour le handler COMMAND.

Contient la configuration spécifique à chaque outil.
"""

from __future__ import annotations

from typing import Any


# ---------------------------------------------------------------------------
# CONFIGURATION PAR OUTIL
# ---------------------------------------------------------------------------

TOOL_CONFIGS: dict[str, dict[str, Any]] = {
    "run_command": {
        "defaults": {
            "timeout": 30,
            "max_output": 8000,
        },
        "required": ["command"],
        "allowed": [
            "command",
            "timeout",
            "max_output",
            "cwd",
        ],
    },
    "run_tests": {
        "defaults": {
            "timeout": 120,
            "path": ".",
            "max_output": 8000,
        },
        "required": [],
        "allowed": [
            "path",
            "timeout",
            "max_output",
        ],
    },
}


# ---------------------------------------------------------------------------
# STEP KEYS
# ---------------------------------------------------------------------------

# Clés de contrôle qui ne sont PAS des arguments
CONTROL_KEYS: frozenset[str] = frozenset({
    "type",
    "tool",
    "args",
})


# ---------------------------------------------------------------------------
# META
# ---------------------------------------------------------------------------

META_TIMELINE_KEY: str = "timeline"


# ---------------------------------------------------------------------------
# TIMELINE MESSAGES
# ---------------------------------------------------------------------------

TIMELINE_TOOL_NOT_FOUND_TEMPLATE: str = (
    "[Command] Tool not found: {tool_name}"
)

TIMELINE_TOOL_EXECUTED_TEMPLATE: str = (
    "[Command] Tool {tool_name} executed"
)

TIMELINE_TOOL_ERROR_TEMPLATE: str = (
    "[Command] Tool {tool_name} error: {error}"
)
