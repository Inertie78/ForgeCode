# agents/specialized/planner/validators/edit/dispatcher.py

"""
Dispatcher principal pour les steps d'édition.

Responsabilité unique : router un step d'édition
vers le bon validateur spécialisé.

C'est le point d'entrée `validate_edit` (anciennement Ranking F).
"""

from __future__ import annotations

from typing import Any

from ...constants import (
    FILESYSTEM_TOOLS,
    GIT_TOOLS,
    PROJECT_TOOLS,
    WEB_TOOLS,
)
from ..ast_edit import validate_ast_edit
from .path_normalizer import normalize_edit_path
from .web_tools import (
    validate_scrape_url,
    validate_search_web,
)
from .git_tools import (
    validate_git_diff,
    validate_git_status,
)
from .project_tools import (
    validate_analyze_dependencies,
    validate_find_symbol,
    validate_generate_architecture,
    validate_summarize_project,
)
from .filesystem_tools import (
    validate_create_directory,
    validate_delete_file,
    validate_list_files,
)
from .search_tools import validate_search_in_files
from .read_tools import validate_read_file
from .write_tools import (
    validate_append_file,
    validate_apply_patch,
    validate_edit_file,
    validate_patch_instructions,
    validate_write_file,
)

PATCH_TOOLS = {
    "apply_patch",
    "generate_diff",
}

# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

def validate_edit(
    step: dict[str, Any],
    allowed_paths: list[str],
    logger: Any,
) -> dict[str, Any]:
    """
    Normalise un step d'édition.

    Args:
        step: Step à normaliser
        allowed_paths: Liste des chemins autorisés
        logger: Logger pour debug

    Returns:
        Step normalisé
    """
    tool_name = step.get("tool")
    path = _extract_path(step)

    # Étage 1 : tools identifiés par leur appartenance à un set
    result = _dispatch_known_tools(
        tool_name, step, path, allowed_paths, logger
    )
    if result is not None:
        return result

    # Étage 2 : détection souple (prédicats sur tool_name ou step)
    result = _dispatch_soft_detection(tool_name, step, path)
    if result is not None:
        return result

    # Étage 3 : write_file / edit_file
    result = _dispatch_write_edit(
        tool_name, step, path, allowed_paths, logger
    )
    if result is not None:
        return result

    # Fallback : generate_patch_from_instructions
    return validate_patch_instructions(step, path)


# ---------------------------------------------------------------------------
# ÉTAGES DE DISPATCH
# ---------------------------------------------------------------------------

def _dispatch_known_tools(
    tool_name: Any,
    step: dict[str, Any],
    path: str | None,
    allowed_paths: list[str],
    logger: Any,
) -> dict[str, Any] | None:
    """Route les tools identifiés par leur appartenance à un set."""
    # ast_edit : routage prioritaire vers son validateur dédié.
    # Le step peut avoir type="edit" avec tool="ast_edit", et dans ce cas
    # il faut préserver operation/target/language (sinon le pipeline
    # tombe dans generate_patch_from_instructions avec un prompt vide).
    if tool_name == "ast_edit":
        return validate_ast_edit(step, allowed_paths, logger)

    if tool_name in WEB_TOOLS:
        return _dispatch_web(tool_name, step)

    if tool_name in GIT_TOOLS:
        return _dispatch_git(tool_name, step)

    if tool_name in PROJECT_TOOLS:
        return _dispatch_project(tool_name, step, path)

    if tool_name == "find_symbol":
        return validate_find_symbol(step, path)

    if tool_name in PATCH_TOOLS:
        return _dispatch_patch(tool_name, step, path)

    if tool_name in FILESYSTEM_TOOLS:
        return _dispatch_filesystem(tool_name, step, path)

    return None

def _dispatch_patch(
    tool_name: str,
    step: dict[str, Any],
    path: str | None,
) -> dict[str, Any]:
    """Route apply_patch / generate_diff vers leur validateur."""
    if tool_name == "apply_patch":
        return validate_apply_patch(step, path)

    # generate_diff : on le laisse passer tel quel (pas d'édition directe)
    return step

def _dispatch_soft_detection(
    tool_name: Any,
    step: dict[str, Any],
    path: str | None,
) -> dict[str, Any] | None:
    """Route par détection souple (prédicats)."""
    if _is_list_tool(tool_name):
        return validate_list_files(step, path)

    if _is_search_tool(tool_name):
        return validate_search_in_files(step, path)

    if _is_read_tool(tool_name):
        return validate_read_file(step, path)

    if _is_append_tool(tool_name, step):
        return validate_append_file(step, path)

    return None


def _dispatch_write_edit(
    tool_name: Any,
    step: dict[str, Any],
    path: str | None,
    allowed_paths: list[str],
    logger: Any,
) -> dict[str, Any] | None:
    """Route write_file / edit_file (avec détection nouveau fichier)."""
    is_new_file = _is_new_file(tool_name, path, allowed_paths)

    if tool_name == "write_file" or _has_new_content(step):
        return validate_write_file(
            step,
            path,
            allowed_paths,
            logger,
            is_new_file,
        )

    if _is_edit_file_tool(tool_name, step):
        return validate_edit_file(
            step,
            path,
            allowed_paths,
            logger,
        )

    return None


# ---------------------------------------------------------------------------
# HELPERS - PATH
# ---------------------------------------------------------------------------

def _extract_path(step: dict[str, Any]) -> str | None:
    """Extrait et normalise le path du step."""
    path = step.get("path")

    if path and isinstance(path, str):
        return normalize_edit_path(path)

    return path


# ---------------------------------------------------------------------------
# HELPERS - DISPATCH WEB
# ---------------------------------------------------------------------------

def _dispatch_web(
    tool_name: str,
    step: dict[str, Any],
) -> dict[str, Any]:
    """Route vers le bon validator web."""
    if tool_name == "search_web":
        return validate_search_web(step)

    return validate_scrape_url(step)


# ---------------------------------------------------------------------------
# HELPERS - DISPATCH GIT
# ---------------------------------------------------------------------------

def _dispatch_git(
    tool_name: str,
    step: dict[str, Any],
) -> dict[str, Any]:
    """Route vers le bon validator git."""
    if tool_name == "git_status":
        return validate_git_status(step)

    return validate_git_diff(step)


# ---------------------------------------------------------------------------
# HELPERS - DISPATCH PROJECT
# ---------------------------------------------------------------------------

def _dispatch_project(
    tool_name: str,
    step: dict[str, Any],
    path: str | None,
) -> dict[str, Any]:
    """Route vers le bon validator projet."""
    if tool_name == "summarize_project":
        return validate_summarize_project(step, path)

    if tool_name == "analyze_dependencies":
        return validate_analyze_dependencies(step, path)

    return validate_generate_architecture(step, path)


# ---------------------------------------------------------------------------
# HELPERS - DISPATCH FILESYSTEM
# ---------------------------------------------------------------------------

def _dispatch_filesystem(
    tool_name: str,
    step: dict[str, Any],
    path: str | None,
) -> dict[str, Any]:
    """Route vers le bon validator filesystem."""
    if tool_name == "delete_file":
        return validate_delete_file(step, path)

    return validate_create_directory(step, path)


# ---------------------------------------------------------------------------
# HELPERS - DÉTECTION SOUPLE DES TOOLS
# ---------------------------------------------------------------------------

def _is_list_tool(tool_name: Any) -> bool:
    """Détecte un outil de listage (list_files ou contenant 'list')."""
    if tool_name == "list_files":
        return True

    return "list" in str(tool_name).lower()


def _is_search_tool(tool_name: Any) -> bool:
    """Détecte un outil de recherche."""
    if tool_name == "search_in_files":
        return True

    return "search" in str(tool_name).lower()


def _is_read_tool(tool_name: Any) -> bool:
    """Détecte un outil de lecture."""
    return tool_name in ("read_file", "read_file_content", "read")


def _is_append_tool(
    tool_name: Any,
    step: dict[str, Any],
) -> bool:
    """Détecte un outil d'append."""
    if tool_name == "append_file":
        return True

    if "append_content" in step:
        return True

    return "content" in step and tool_name not in ("write_file", "edit_file")


def _is_edit_file_tool(
    tool_name: Any,
    step: dict[str, Any],
) -> bool:
    """Détecte un outil edit_file."""
    if tool_name == "edit_file":
        return True

    return "new_content" in step and tool_name == "edit_file"


# ---------------------------------------------------------------------------
# HELPERS - DÉTECTION NOUVEAU FICHIER
# ---------------------------------------------------------------------------

def _is_new_file(
    tool_name: Any,
    path: str | None,
    allowed_paths: list[str],
) -> bool:
    """
    Détecte si un step write_file crée un nouveau fichier.

    Un fichier est nouveau si :
        - le tool est write_file
        - ET le path n'est PAS dans allowed_paths
    """
    if tool_name != "write_file":
        return False

    if not allowed_paths:
        return True

    return path not in allowed_paths


def _has_new_content(step: dict[str, Any]) -> bool:
    """Détecte si un step a un new_content."""
    return "new_content" in step
