# tools/project/repo_map/tool.py

"""Tool RepoMapTool — expose la Repo Map comme outil agent.

Génère une vue d'ensemble compacte du projet, pondérée par centralité
(PageRank sur les imports). Utilise pour comprendre l'architecture
globale avant d'éditer.

Params :
- ``root`` : racine du projet (défaut ``"workspace"``).
- ``format`` : ``"text"`` (défaut, prompt-ready LLM) ou ``"json"``.
- ``budget_tokens`` : budget en tokens (défaut 2000).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Literal

from forgecode.core.logger import LoggerManager
from forgecode.core.repo_map import (
    RepoMapBuilder,
    render_json,
    render_text,
)
from forgecode.tools.base_tool import Tool, ToolResult

logger = LoggerManager.get_logger(__name__)


OutputFormat = Literal["text", "json"]


class RepoMapTool(Tool):
    name = "repo_map"
    description = (
        "Produce a compact overview of a Python project, weighted by "
        "centrality (PageRank on imports). Shows the most important "
        "files and their top symbols, packed into a token budget. "
        "Use before editing to understand the architecture. "
        "Returns text (default, LLM-ready) or JSON."
    )

    async def run(self, **kwargs: Any) -> ToolResult:
        root = kwargs.get("root", "workspace")
        output_format: OutputFormat = kwargs.get("format", "text")
        budget_tokens = kwargs.get("budget_tokens", 2000)

        if output_format not in ("text", "json"):
            return ToolResult(
                success=False,
                output=None,
                error=(
                    f"Invalid 'format': {output_format!r}. "
                    f"Expected 'text' or 'json'."
                ),
            )

        if not isinstance(budget_tokens, int) or budget_tokens <= 0:
            return ToolResult(
                success=False,
                output=None,
                error=(
                    f"Invalid 'budget_tokens': {budget_tokens!r}. "
                    f"Expected a positive integer."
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
            builder = RepoMapBuilder(
                str(root_path), budget_tokens=budget_tokens
            )
            repo_map = await builder.build_async()
        except Exception as exc:  # noqa: BLE001 — tool boundary
            logger.warning("repo_map failed on %s: %s", root, exc)
            return ToolResult(
                success=False,
                output=None,
                error=f"Failed to build repo map: {exc}",
            )

        rendered = (
            render_text(repo_map)
            if output_format == "text"
            else render_json(repo_map)
        )

        return ToolResult(
            success=True,
            output=rendered,
            metadata={
                "root": str(root_path),
                "format": output_format,
                "files_included": len(repo_map.files_included),
                "files_dropped": len(repo_map.files_dropped),
                "tokens_used": repo_map.tokens_used,
                "tokens_budget": repo_map.tokens_budget,
            },
        )


__all__ = ["RepoMapTool"]
