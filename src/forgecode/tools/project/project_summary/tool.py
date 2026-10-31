# tools/project/project_summary/tool.py

"""Tool ProjectSummaryTool — expose l'indexer comme outil agent.

Génère un résumé déterministe d'un projet Python (scan + AST + graphe
de dépendances + agrégation), rendu en markdown (humain/LLM) ou JSON
(machine).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Literal

from forgecode.core.indexer import (
    build_project_summary_async,
    render_json,
    render_markdown,
)

from forgecode.tools.project.analyze_dependencies import AnalyzeDependenciesTool
from forgecode.core.logger import LoggerManager
from forgecode.tools.base_tool import Tool, ToolResult

logger = LoggerManager.get_logger(__name__)


OutputFormat = Literal["markdown", "json"]

async def _default_deps_provider(root: str) -> dict[str, str]:
    """Default provider: wraps AnalyzeDependenciesTool.

    ``AnalyzeDependenciesTool`` returns structured values like
    ``{"version": "2.31.0", "source": "...", "operator": "=="}`` per
    package. We extract the ``version`` field so the public contract
    of ``ProjectSummary.dependencies_external`` stays ``dict[str, str]``.
    """
    tool = AnalyzeDependenciesTool()
    result = await tool.run(root=root)
    if not result.success or not isinstance(result.output, dict):
        return {}

    raw = result.output.get("dependencies") or {}
    resolved: dict[str, str] = {}
    for pkg, info in raw.items():
        if isinstance(info, dict):
            version = info.get("version")
            if version is not None:
                resolved[str(pkg)] = str(version)
        elif info is not None:
            # Defensive: parsers that return a plain string.
            resolved[str(pkg)] = str(info)
    return resolved


def _build_default_deps_provider():
    return _default_deps_provider


class ProjectSummaryTool(Tool):
    name = "project_summary"
    description = (
        "Produce a deterministic summary of a Python project: "
        "file counts, entry points, internal dependency graph, "
        "detected cycles, and top classes/functions. "
        "Returns markdown (default) or JSON."
    )

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self._deps_provider = _build_default_deps_provider()

    async def run(self, **kwargs: Any) -> ToolResult:
        root = kwargs.get("root", "workspace")
        output_format: OutputFormat = kwargs.get("format", "markdown")

        if output_format not in ("markdown", "json"):
            return ToolResult(
                success=False,
                output=None,
                error=(
                    f"Invalid 'format': {output_format!r}. "
                    f"Expected 'markdown' or 'json'."
                ),
            )

        root_path = Path(root).resolve()
        if not root_path.exists():
            return ToolResult(
                success=False,
                output=None,
                error=f"Root directory not found: {root}",
            )

        try:
            summary = await build_project_summary_async(
                str(root_path),
                deps_provider=self._deps_provider,
            )
        except Exception as exc:  # noqa: BLE001 — tool boundary
            logger.warning("project_summary failed on %s: %s", root, exc)
            return ToolResult(
                success=False,
                output=None,
                error=f"Failed to build project summary: {exc}",
            )

        rendered = (
            render_markdown(summary)
            if output_format == "markdown"
            else render_json(summary)
        )

        return ToolResult(
            success=True,
            output=rendered,
            metadata={
                "root": str(root_path),
                "format": output_format,
                "file_count": summary.file_count,
                "edges": len(summary.dependencies_internal.edges),
                "cycles": len(summary.dependencies_internal.cycles),
                "languages": summary.languages,
            },
        )


__all__ = ["ProjectSummaryTool"]
