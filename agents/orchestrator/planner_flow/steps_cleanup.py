# agents/orchestrator/planner_flow/steps_cleanup.py

"""Nettoyage et normalisation des steps d'un plan."""

from __future__ import annotations

from typing import Any

from forgecode.core.logger import LoggerManager

logger = LoggerManager.get_logger(__name__)


# ---------------------------------------------------------------------------
# CLASSIFICATION DES TOOLS
# ---------------------------------------------------------------------------

# Tools IDEMPOTENTS : même appel répété = même résultat.
# → dédupliquables sans risque.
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

# Tools SÉQUENTIELS : l'ordre et les arguments comptent.
# → NE JAMAIS dédupliquer.
#
# Note : `write_file` est volontairement dans cette liste.
# Le planner peut légitimement écrire 2x sur le même fichier
# (création puis mise à jour). Dédupliquer ferait perdre la
# 2ᵉ écriture. Le risque de doublon exact est faible.
_SEQUENTIAL_TOOLS = {
    "write_file",
    "edit_file",
    "append_file",
    "delete_file",
    "apply_patch",
    "generate_patch_from_instructions",
    "generate_diff",
    "ast_edit",
    "create_directory",
    "run_command",
    "run_tests",
    "finish",
    "shell_security",
    "search_web",
    "scrape_url",
    "git_commit",
    "git_revert",
    "process_manager",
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
    Élimine les actions de LECTURE redondantes sur le même fichier.

    ⚠️ IMPORTANT : ne déduplique QUE les tools idempotents
    (_READ_TOOLS). Les tools séquentiels (write, edit, run_command,
    generate_patch_from_instructions, …) sont TOUJOURS conservés,
    car :

      - l'ordre des patchs successifs sur un même fichier compte
        (ex: write_file "digraph {" + 11 patchs pour construire
        un .dot complet) ;
      - un run_command peut être lancé plusieurs fois
        (ex: build → test → build) ;
      - un write_file peut créer puis mettre à jour.

    Dédupliquer ces tools a causé un bug réel : les 11
    `generate_patch_from_instructions` sur `architecture.dot`
    étaient collapsés en 1, laissant le fichier tronqué et
    `dot` échouait avec "syntax error".

    PRÉSERVE L'ORDRE ORIGINAL des steps.
    """
    if not steps:
        return steps

    seen_read_paths: set[str] = set()
    result: list[dict[str, Any]] = []
    dedup_count = 0

    for step in steps:
        tool = step.get("tool", "")
        path = step.get("path") or step.get("target_file")

        # Tools séquentiels → TOUJOURS conservés (jamais dédupliqués)
        if tool in _SEQUENTIAL_TOOLS:
            result.append(step)
            continue

        # Steps sans fichier → toujours conservés
        if not path or not isinstance(path, str):
            result.append(step)
            continue

        # Tools idempotents avec path → dédup par (tool, path)
        if tool in _READ_TOOLS:
            # Inclure le tool dans la clé : read_file et list_files
            # sur le même path sont 2 opérations différentes.
            key = f"{tool}::{_normalize_path(path)}"

            if key not in seen_read_paths:
                seen_read_paths.add(key)
                result.append(step)
            else:
                dedup_count += 1
                logger.debug(
                    f"🔧 [VALIDATE_PLAN] Deduplicated idempotent "
                    f"action on {path} (tool={tool})"
                )
            continue

        # Tool inconnu → par prudence, on le CONSERVE
        # (mieux vaut exécuter 2× qu'effacer une action légitime)
        result.append(step)

    if dedup_count > 0:
        logger.info(
            f"🔍 [VALIDATE_PLAN] Deduplicated {dedup_count} "
            f"idempotent action(s), {len(steps)} → {len(result)} steps"
        )

    return result


# ---------------------------------------------------------------------------
# NORMALISATION DES TESTS
# ---------------------------------------------------------------------------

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
        # ⚠️ Ne PAS convertir `pytest --version` (info, pas exécution)
        if "--version" in command or " -V " in command:
            return step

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
