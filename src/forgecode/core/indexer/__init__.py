# core/indexer/__init__.py

"""Indexer — project-wide structural understanding (bloc 8).

Public API:

- ``ProjectScanner`` / ``ScannedFile``: file scan with metadata.
- ``ProjectAnalyzer`` / ``FileAnalysis`` / ``FunctionInfo`` /
  ``ClassInfo`` / ``ImportInfo``: AST extraction.
- ``DependencyMapper`` / ``DependencyGraph``: inter-module graph.
- ``ProjectSummary`` / ``build_project_summary`` / ``render_markdown``
  / ``render_json``: aggregated summary (markdown + JSON).
"""

from forgecode.core.indexer.analyzer import (
    ClassInfo,
    FileAnalysis,
    FunctionInfo,
    ImportInfo,
    ProjectAnalyzer,
)
from forgecode.core.indexer.dependency_mapper import (
    DependencyGraph,
    DependencyMapper,
)

from forgecode.core.indexer.project_summary import (
    ProjectSummary,
    build_project_summary,
    build_project_summary_async,
    build_project_summary_with_analyses,
    render_json,
    render_markdown,
)

from forgecode.core.indexer.scanner import ProjectScanner, ScannedFile

__all__ = [
    # Chantier 1
    "ProjectScanner",
    "ScannedFile",
    # Chantier 2
    "ProjectAnalyzer",
    "FileAnalysis",
    "FunctionInfo",
    "ClassInfo",
    "ImportInfo",
    # Chantier 3
    "DependencyMapper",
    "DependencyGraph",
    # Chantier 4
    "ProjectSummary",
    "build_project_summary",
    "build_project_summary_async",
    "build_project_summary_with_analyses",
    "render_markdown",
    "render_json",
]
