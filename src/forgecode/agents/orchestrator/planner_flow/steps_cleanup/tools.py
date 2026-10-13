# agents/orchestrator/planner_flow/steps_cleanup/tools.py

"""Déduplication des tools idempotents."""

from __future__ import annotations

from typing import Any

from forgecode.core.logger import LoggerManager

logger = LoggerManager.get_logger(__name__)


# Tools IDEMPOTENTS : même appel répété = même résultat.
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
    (_READ_TOOLS). Les tools séquentiels sont TOUJOURS conservés.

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

        if tool in _SEQUENTIAL_TOOLS:
            result.append(step)
            continue

        if not path or not isinstance(path, str):
            result.append(step)
            continue

        if tool in _READ_TOOLS:
            key = f"{tool}::{_normalize_path(path)}"

            if key not in seen_read_paths:
                seen_read_paths.add(key)
                result.append(step)
            else:
                dedup_count += 1
                logger.debug(
                    "🔧 [VALIDATE_PLAN] Deduplicated idempotent "
                    "action on %s (tool=%s)", path, tool,
                )
            continue

        result.append(step)

    if dedup_count > 0:
        logger.info(
            "🔍 [VALIDATE_PLAN] Deduplicated %d idempotent "
            "action(s), %d → %d steps",
            dedup_count, len(steps), len(result),
        )

    return result
