# agents/orchestrator/planner_flow/steps_cleanup.py

"""Nettoyage et normalisation des steps d'un plan."""

from __future__ import annotations

from typing import Any

from core.logger import LoggerManager

logger = LoggerManager.get_logger(__name__)


# ---------------------------------------------------------------------------
# CLASSIFICATION DES TOOLS
# ---------------------------------------------------------------------------

# Tools qui MODIFIENT un fichier (dédupliquables entre eux)
_WRITE_TOOLS = {
    "write_file",
    "edit_file",
    "append_file",
    "delete_file",
    "apply_patch",
    "generate_patch_from_instructions",
    "generate_diff",
    "ast_edit",
}

# Tools en LECTURE (jamais dédupliqués — read + edit sur même fichier = OK)
_READ_TOOLS = {
    "read_file",
    "list_files",
    "search_in_files",
    "file_exists",
    "find_symbol",
    "code_mapper",
    "summarize_project",
    "analyze_dependencies",
    "generate_architecture",
    "git_status",
    "git_diff",
}


def _normalize_path(path: str) -> str:
    """Normalise un chemin : retire ./ et / initiaux."""
    normalized = path.strip()
    if normalized.startswith("./"):
        normalized = normalized[2:]
    if normalized.startswith("/"):
        normalized = normalized[1:]
    return normalized


def deduplicate_file_actions(
    steps: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """
    Élimine les actions redondantes sur le même fichier.
    PRÉSERVE L'ORDRE ORIGINAL des steps.
    """
    if not steps:
        return steps

    seen_write_paths: set[str] = set()
    result: list[dict[str, Any]] = []
    dedup_count = 0

    for step in steps:
        tool = step.get("tool", "")
        path = step.get("path") or step.get("target_file")

        # Steps sans fichier → toujours conservés
        if not path or not isinstance(path, str):
            result.append(step)
            continue

        # Steps de LECTURE → toujours conservés
        if tool in _READ_TOOLS:
            result.append(step)
            continue

        # Steps d'ÉCRITURE (ou tool inconnu) → dédup par path
        normalized_path = _normalize_path(path)

        if normalized_path not in seen_write_paths:
            seen_write_paths.add(normalized_path)
            result.append(step)
        else:
            dedup_count += 1
            logger.debug(
                f"🔧 [VALIDATE_PLAN] Deduplicated action on "
                f"{normalized_path} (tool={tool or 'unknown'})"
            )

    if dedup_count > 0:
        logger.info(
            f"🔍 [VALIDATE_PLAN] Deduplicated {dedup_count} file action(s), "
            f"🔍 {len(steps)} → {len(result)} steps"
        )

    return result


# (le reste du fichier : normalize_test_step, normalize_test_steps, __all__
#  — inchangé, garde ta version actuelle)


def normalize_test_step(step: dict[str, Any]) -> dict[str, Any]:
    """
    Convertit automatiquement run_command pytest en run_tests.

    C'est un filet de sécurité : si le planner utilise run_command
    pour exécuter des tests, on le convertit en run_tests.
    """
    if not isinstance(step, dict):
        return step

    if step.get("tool") != "run_command":
        return step

    command = step.get("command", "")

    if not isinstance(command, str):
        return step

    # Détecter les commandes de test
    test_keywords = ["pytest", "test", "unittest", "nosetests", "py.test"]

    if any(keyword in command.lower() for keyword in test_keywords):
        logger.info(
            f"🔍 [VALIDATE_PLAN] Converting run_command to run_tests: "
            f"🔍 '{command}' → run_tests"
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


__all__ = [
    "deduplicate_file_actions",
    "normalize_test_step",
    "normalize_test_steps",
]
