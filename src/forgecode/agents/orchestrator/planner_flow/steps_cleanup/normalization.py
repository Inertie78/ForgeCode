# agents/orchestrator/planner_flow/steps_cleanup/normalization.py

"""Normalisation des steps de test (run_command → run_tests)."""

from __future__ import annotations

from typing import Any

from forgecode.core.logger import LoggerManager

logger = LoggerManager.get_logger(__name__)


def normalize_test_step(step: dict[str, Any]) -> dict[str, Any]:
    """
    Convertit automatiquement run_command pytest en run_tests.

    Filet de sécurité : si le planner utilise run_command pour
    exécuter des tests, on le convertit en run_tests.
    """
    if not isinstance(step, dict):
        return step

    if step.get("tool") != "run_command":
        return step

    command = step.get("command", "")

    if not isinstance(command, str):
        return step

    test_keywords = ["pytest", "test", "unittest", "nosetests", "py.test"]

    if any(keyword in command.lower() for keyword in test_keywords):
        if "--version" in command or " -V " in command:
            return step

        logger.info(
            "🔍 [VALIDATE_PLAN] Converting run_command to run_tests: "
            "'%s' → run_tests", command,
        )

        return {
            "type": "execute",
            "tool": "run_tests",
            "path": step.get("path", "."),
            "timeout": step.get("timeout", 60),
            "max_output": step.get("max_output", 8000),
        }

    return step


def normalize_test_steps(
    steps: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Applique la normalisation des tests à tous les steps."""
    return [normalize_test_step(step) for step in steps]
