# agents/orchestrator/tool_registry/catalog.py

"""
Catalogue des tools disponibles, organisés par catégorie.

Centralise tous les imports de tools pour que registry.py
n'ait pas à connaître les 40+ classes concrètes.
"""

from __future__ import annotations

from typing import Any, Callable

# ============================================================================
# PATCH
# ============================================================================

from forgecode.tools.patch.apply_patch import ApplyPatchTool
from forgecode.tools.patch.generate_diff import GenerateDiffTool
from forgecode.tools.patch.generate_patch_from_instructions import (
    GeneratePatchFromInstructionsTool,
)
from forgecode.tools.system.extract_to_file import ExtractToFileTool
from forgecode.tools.system.auto_refactor import AutoRefactorTool

# ============================================================================
# SYSTEM
# ============================================================================

from forgecode.tools.system.append_file import AppendFileTool
from forgecode.tools.system.create_directory import CreateDirectoryTool
from forgecode.tools.system.delete_file import DeleteFileTool
from forgecode.tools.system.edit_file import EditFileTool
from forgecode.tools.system.file_exists import FileExistsTool
from forgecode.tools.system.list_files import ListFilesTool
from forgecode.tools.system.read_file import ReadFileTool
from forgecode.tools.system.run_command import RunCommandTool
from forgecode.tools.system.run_tests import RunTestsTool
from forgecode.tools.system.run_pylint import RunPylintTool
from forgecode.tools.system.run_xenon import RunXenonTool
from forgecode.tools.system.search_in_files import SearchInFilesTool
from forgecode.tools.system.write_file import WriteFileTool

# ============================================================================
# GIT
# ============================================================================

from forgecode.tools.git.git_commit import GitCommitTool
from forgecode.tools.git.git_diff import GitDiffTool
from forgecode.tools.git.git_revert import GitRevertTool
from forgecode.tools.git.git_status import GitStatusTool

# ============================================================================
# AST
# ============================================================================

from forgecode.tools.ast.tool import ASTEditTool
from forgecode.tools.ast.symbol_finder import SymbolFinderTool
from forgecode.tools.ast.rename_symbol import RenameSymbolTool
from forgecode.tools.ast.extract_functions import ExtractFunctionsTool
from forgecode.tools.ast.code_mapper import CodeMapperTool

# ============================================================================
# PROJECT
# ============================================================================

from forgecode.tools.project.summarize_project import SummarizeProjectTool
from forgecode.tools.project.analyze_dependencies import AnalyzeDependenciesTool
from forgecode.tools.project.generate_architecture import GenerateArchitectureTool
from forgecode.tools.project.find_symbol import FindSymbolTool
from forgecode.tools.project.project_summary import ProjectSummaryTool

# ============================================================================
# SHELL
# ============================================================================

from forgecode.tools.shell.process_manager import ProcessManagerTool
from forgecode.tools.shell.shell_security import ShellSecurityTool

# ============================================================================
# WEB
# ============================================================================

from forgecode.tools.web.search_web import SearchWebTool
from forgecode.tools.web.scrape_url import ScrapeUrlTool


# ============================================================================
# FACTORY TYPE
# ============================================================================

# Une entrée du catalogue est une fonction qui prend (llm) et retourne
# une instance du tool. L'argument llm peut être ignoré par les tools
# qui n'en ont pas besoin.
ToolFactory = Callable[[Any], Any]


def _no_llm(cls: type) -> ToolFactory:
    """Retourne une factory qui ignore `llm`."""
    def factory(_llm: Any) -> Any:
        return cls()
    return factory


def _with_llm(cls: type) -> ToolFactory:
    """Retourne une factory qui passe `llm` au constructeur."""
    def factory(llm: Any) -> Any:
        return cls(llm=llm)
    return factory


# ============================================================================
# CATALOGUE
# ============================================================================

# Ordre d'enregistrement = ordre de chargement dans le registry.
# Chaque catégorie est une liste de factories.
CATALOG: dict[str, tuple[ToolFactory, ...]] = {
    "patch": (
        _with_llm(GeneratePatchFromInstructionsTool),
        _no_llm(ApplyPatchTool),
        _no_llm(GenerateDiffTool),
    ),
    "extract": (
        _with_llm(ExtractToFileTool),
    ),
    "refactor": (
        _no_llm(AutoRefactorTool),
    ),
    "ast": (
        _no_llm(ASTEditTool),
        _no_llm(SymbolFinderTool),
        _no_llm(RenameSymbolTool),
        _no_llm(ExtractFunctionsTool),
        _no_llm(CodeMapperTool),
    ),
    "project": (
        _no_llm(SummarizeProjectTool),
        _no_llm(AnalyzeDependenciesTool),
        _no_llm(GenerateArchitectureTool),
        _no_llm(FindSymbolTool),
        _no_llm(ProjectSummaryTool),
    ),
    "shell": (
        _no_llm(ProcessManagerTool),
        _no_llm(ShellSecurityTool),
    ),
    "web": (
        _no_llm(SearchWebTool),
        _no_llm(ScrapeUrlTool),
    ),
    "filesystem": (
        _no_llm(ReadFileTool),
        _no_llm(WriteFileTool),
        _no_llm(EditFileTool),
        _no_llm(ListFilesTool),
        _no_llm(AppendFileTool),
        _no_llm(DeleteFileTool),
        _no_llm(SearchInFilesTool),
        _no_llm(FileExistsTool),
        _no_llm(CreateDirectoryTool),
    ),
    "quality": (
        _no_llm(RunPylintTool),
        _no_llm(RunXenonTool),
    ),
    "system": (
        _no_llm(RunCommandTool),
        _no_llm(RunTestsTool),
    ),
    "git": (
        _no_llm(GitStatusTool),
        _no_llm(GitDiffTool),
        _no_llm(GitCommitTool),
        _no_llm(GitRevertTool),
    ),
}


__all__ = ["CATALOG", "ToolFactory"]
