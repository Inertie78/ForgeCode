# agents/orchestrator/handlers/edit/registry.py

"""
Registre des handlers EDIT.

Responsabilité unique : maintenir la table tool_name → handler.
"""

from __future__ import annotations

from .tools.append_file import AppendFileHandler
from .tools.analyze_dependencies import AnalyzeDependenciesHandler
from .tools.base import BaseEditTool
from .tools.create_directory import CreateDirectoryHandler

from .tools.delete_file import DeleteFileHandler
from .tools.edit_file import EditFileHandler
from .tools.extract_to_file import ExtractToFileHandler
from .tools.file_exists import FileExistsHandler
from .tools.find_symbol import FindSymbolHandler
from .tools.auto_refactor import AutoRefactorHandler

from .tools.generate_architecture import GenerateArchitectureHandler
from .tools.generate_patch import GeneratePatchHandler
from .tools.git_diff import GitDiffHandler
from .tools.git_status import GitStatusHandler
from .tools.scrape_url import ScrapeUrlHandler
from .tools.search_web import SearchWebHandler
from .tools.summarize_project import SummarizeProjectHandler
from .tools.write_file import WriteFileHandler


# ---------------------------------------------------------------------------
# REGISTRY
# ---------------------------------------------------------------------------

_EDIT_HANDLERS: dict[str, BaseEditTool] = {
    "delete_file": DeleteFileHandler(),
    "create_directory": CreateDirectoryHandler(),
    "write_file": WriteFileHandler(),
    "generate_patch_from_instructions": GeneratePatchHandler(),
    "extract_to_file": ExtractToFileHandler(),
    "auto_refactor": AutoRefactorHandler(),
    "edit_file": EditFileHandler(),
    "append_file": AppendFileHandler(),
    "summarize_project": SummarizeProjectHandler(),
    "search_web": SearchWebHandler(),
    "scrape_url": ScrapeUrlHandler(),
    "analyze_dependencies": AnalyzeDependenciesHandler(),
    "generate_architecture": GenerateArchitectureHandler(),
    "find_symbol": FindSymbolHandler(),
    "file_exists": FileExistsHandler(),
    "git_status": GitStatusHandler(),
    "git_diff": GitDiffHandler(),
}


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

def get_edit_handler(tool_name: str) -> BaseEditTool | None:
    """
    Récupère le handler pour un tool_name.

    Args:
        tool_name: Nom du tool

    Returns:
        Le handler ou None si inconnu
    """
    return _EDIT_HANDLERS.get(tool_name)


def list_edit_tools() -> list[str]:
    """Retourne la liste des tools supportés."""
    return sorted(_EDIT_HANDLERS.keys())
