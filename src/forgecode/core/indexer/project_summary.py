# core/indexer/project_summary.py

"""ProjectSummary — aggregate scanner + analyzer + mapper.

Produces a deterministic summary of a Python project:

- file counts, per-language breakdown
- entry points (convention-based heuristic, v1)
- internal dependencies (DependencyGraph)
- external dependencies (empty in v1 — see ``INDEXER.md``)
- top classes / functions (alphabetical, deduped, capped)

Renders to markdown (human) and JSON (machine).
"""

from __future__ import annotations

import dataclasses
import json
import os
from collections import Counter
from dataclasses import dataclass
from typing import Awaitable, Callable, Final

from forgecode.core.indexer.analyzer import (
    FileAnalysis,
    ProjectAnalyzer,
)
from forgecode.core.indexer.dependency_mapper import (
    DependencyGraph,
    DependencyMapper,
)
from forgecode.core.indexer.scanner import ProjectScanner, ScannedFile
from forgecode.core.logger import LoggerManager

logger = LoggerManager.get_logger(__name__)


# Entry-point filenames (v1 heuristic — no content I/O).
_ENTRY_POINT_NAMES: Final[frozenset[str]] = frozenset({
    "main.py",
    "__main__.py",
    "app.py",
    "cli.py",
})

# Cap on top_* lists.
_TOP_CAP: Final[int] = 20

DepsProvider = Callable[[str], Awaitable[dict[str, str]]]

# ─────────────────────────────────────────────────────────────────────
# Data model
# ─────────────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class ProjectSummary:
    """Deterministic, structured summary of a project."""

    root: str
    file_count: int
    languages: dict[str, int]
    entry_points: tuple[str, ...]
    dependencies_internal: DependencyGraph
    dependencies_external: dict[str, str]
    top_classes: tuple[str, ...]
    top_functions: tuple[str, ...]


# ─────────────────────────────────────────────────────────────────────
# Build
# ─────────────────────────────────────────────────────────────────────

def _absolutize(root: str, files: list[ScannedFile]) -> list[ScannedFile]:
    """Return copies of ``files`` with paths joined to ``root``."""
    return [
        ScannedFile(
            path=os.path.join(root, f.path),
            extension=f.extension,
            size_bytes=f.size_bytes,
            language=f.language,
        )
        for f in files
    ]


def _relativize(root: str, files: list[ScannedFile]) -> list[ScannedFile]:
    """Return copies of ``files`` with paths made relative to ``root``."""
    return [
        ScannedFile(
            path=os.path.relpath(f.path, root),
            extension=f.extension,
            size_bytes=f.size_bytes,
            language=f.language,
        )
        for f in files
    ]


def _detect_entry_points(scanned: list[ScannedFile]) -> tuple[str, ...]:
    """Return paths whose basename is a conventional entry point."""
    hits = [
        f.path
        for f in scanned
        if os.path.basename(f.path) in _ENTRY_POINT_NAMES
    ]
    return tuple(sorted(hits))


def _top_names(analyses: list[FileAnalysis]) -> tuple[tuple[str, ...], tuple[str, ...]]:
    """Return (top_classes, top_functions), alphabetical, deduped, capped."""
    class_names = sorted({
        cls.name
        for analysis in analyses
        for cls in analysis.classes
    })
    function_names = sorted({
        fn.name
        for analysis in analyses
        for fn in analysis.functions
    })
    return (
        tuple(class_names[:_TOP_CAP]),
        tuple(function_names[:_TOP_CAP]),
    )


def _build_summary_and_analyses(
    root: str,
) -> tuple[ProjectSummary, list[FileAnalysis]]:
    """Build the summary and return the (relative) analyses.

    Single pass: scan → AST → graph → aggregate. The returned
    ``FileAnalysis`` list is the same one used internally to build
    the ``DependencyGraph`` and the top-names lists. Paths are
    root-relative (same contract as ``ProjectSummary``).

    Used by both ``build_project_summary`` (which discards the
    analyses) and ``build_project_summary_with_analyses`` (which
    returns them).
    """
    scanner = ProjectScanner(root)
    relative_scanned = scanner.scan()

    analyzer = ProjectAnalyzer()
    absolute_scanned = _absolutize(root, relative_scanned)
    absolute_analyses = analyzer.analyze_files(absolute_scanned)

    # Bring analyses back to relative paths so the graph and the
    # summary stay root-relative (contract: paths are relative).
    relative_analyses = [
        dataclasses.replace(a, path=os.path.relpath(a.path, root))
        for a in absolute_analyses
    ]

    graph = DependencyMapper().build(relative_analyses)

    languages = Counter(
        f.language for f in relative_scanned if f.language is not None
    )

    top_classes, top_functions = _top_names(relative_analyses)

    summary = ProjectSummary(
        root=root,
        file_count=len(relative_scanned),
        languages=dict(languages),
        entry_points=_detect_entry_points(relative_scanned),
        dependencies_internal=graph,
        dependencies_external={},  # v1: AnalyzeDependenciesTool not wired
        top_classes=top_classes,
        top_functions=top_functions,
    )

    logger.debug(
        "ProjectSummary: %d file(s), %d internal edge(s), %d cycle(s)",
        summary.file_count,
        len(graph.edges),
        len(graph.cycles),
    )
    return summary, relative_analyses


def build_project_summary(root: str) -> ProjectSummary:
    """Build a :class:`ProjectSummary` for ``root``.

    Internal relative paths are preserved in the output. Absolute
    paths are used transiently to open files (the analyzer needs
    real filesystem access).

    For callers that also need the per-file :class:`FileAnalysis`
    list (e.g. the Repo Map), see :func:`build_project_summary_with_analyses`.
    """
    summary, _analyses = _build_summary_and_analyses(root)
    return summary


def build_project_summary_with_analyses(
    root: str,
) -> tuple[ProjectSummary, list[FileAnalysis]]:
    """Like :func:`build_project_summary`, plus the per-file analyses.

    Single pass over the filesystem. The returned ``ProjectSummary``
    is byte-for-byte identical to ``build_project_summary(root)``.
    The ``FileAnalysis`` list is the one used internally to build
    the dependency graph (paths are root-relative).

    Added for the Repo Map (avoids a second scan + AST pass).
    """
    return _build_summary_and_analyses(root)


async def build_project_summary_async(
    root: str,
    *,
    deps_provider: DepsProvider | None = None,
) -> ProjectSummary:
    """Async variant that can populate ``dependencies_external``.

    Args:
        root: Project root path.
        deps_provider: Optional async callable ``(root) -> {pkg: version}``
            used to fill ``dependencies_external``. ``None`` means the
            field stays empty (default — same as sync ``build_project_summary``).
    """
    summary = build_project_summary(root)

    if deps_provider is None:
        return summary

    try:
        external = await deps_provider(root)
    except Exception as exc:  # noqa: BLE001 — provider boundary
        logger.warning(
            "build_project_summary_async: deps_provider failed: %s", exc,
        )
        external = {}

    if not external:
        return summary

    return dataclasses.replace(summary, dependencies_external=dict(external))

# ─────────────────────────────────────────────────────────────────────
# Renderers
# ─────────────────────────────────────────────────────────────────────

def _render_overview(summary: ProjectSummary) -> list[str]:
    lines = [
        "## Overview\n",
        f"- **Files**: {summary.file_count}",
    ]
    if summary.languages:
        langs = ", ".join(
            f"{name} ({count})"
            for name, count in sorted(summary.languages.items())
        )
        lines.append(f"- **Languages**: {langs}")
    else:
        lines.append("- **Languages**: _(none detected)_")
    lines.append("")
    return lines


def _render_entry_points(summary: ProjectSummary) -> list[str]:
    lines = ["## Entry points\n"]
    if summary.entry_points:
        lines.extend(f"- `{ep}`" for ep in summary.entry_points)
    else:
        lines.append("_None detected._")
    lines.append("")
    return lines


def _render_internal_edges(graph: DependencyGraph) -> list[str]:
    lines = ["## Internal dependencies\n"]
    if graph.edges:
        lines.extend(f"- `{src}` → `{dst}`" for src, dst in graph.edges)
    else:
        lines.append("_No internal edges._")
    lines.append("")
    return lines


def _render_cycles(graph: DependencyGraph) -> list[str]:
    if not graph.cycles:
        return []
    lines = ["### Cycles\n"]
    for cycle in graph.cycles:
        rendered = " → ".join(f"`{p}`" for p in cycle)
        lines.append(f"- {rendered} → `{cycle[0]}`")
    lines.append("")
    return lines


def _render_external(summary: ProjectSummary) -> list[str]:
    lines = ["## External dependencies\n"]
    if summary.dependencies_external:
        lines.extend(
            f"- `{name}` = `{version}`"
            for name, version in sorted(summary.dependencies_external.items())
        )
    else:
        lines.append("_Not wired in v1 (see `docs/INDEXER.md`)._")
    lines.append("")
    return lines


def _render_symbols(title: str, names: tuple[str, ...]) -> list[str]:
    lines = [f"## {title}\n"]
    if names:
        lines.extend(f"- `{name}`" for name in names)
    else:
        lines.append("_None._")
    lines.append("")
    return lines


def render_markdown(summary: ProjectSummary) -> str:
    """Render ``summary`` as human-readable markdown."""
    lines: list[str] = [f"# Project Summary: `{summary.root}`\n"]
    lines.extend(_render_overview(summary))
    lines.extend(_render_entry_points(summary))
    lines.extend(_render_internal_edges(summary.dependencies_internal))
    lines.extend(_render_cycles(summary.dependencies_internal))
    lines.extend(_render_external(summary))
    lines.extend(_render_symbols("Top classes", summary.top_classes))
    lines.extend(_render_symbols("Top functions", summary.top_functions))
    return "\n".join(lines)


def render_json(summary: ProjectSummary) -> str:
    """Render ``summary`` as deterministic JSON."""
    payload = dataclasses.asdict(summary)
    return json.dumps(payload, indent=2, sort_keys=True, default=list)


__all__ = [
    "ProjectSummary",
    "build_project_summary",
    "build_project_summary_async",
    "render_markdown",
    "render_json",
]
