# tools/project/analyze_dependencies/tool.py

"""Tool AnalyzeDependenciesTool — façade d'orchestration."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from forgecode.core.logger import LoggerManager
from forgecode.tools.base_tool import Tool, ToolResult

from .registry import build_registry

logger = LoggerManager.get_logger(__name__)


class AnalyzeDependenciesTool(Tool):
    name = "analyze_dependencies"
    description = (
        "Analyze project dependencies from requirements.txt, "
        "package.json, Cargo.toml, etc."
    )

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self._registry = build_registry()

    async def run(self, **kwargs: Any) -> ToolResult:
        root = kwargs.get("root", "workspace")

        try:
            dependencies = await self._analyze(root)
            return ToolResult(
                success=True,
                output=dependencies,
                metadata={
                    "root": root,
                    "files_found": len(dependencies.get("files", [])),
                },
            )
        except Exception as exc:
            return ToolResult(
                success=False,
                output=None,
                error=f"Failed to analyze dependencies: {exc}",
            )

    async def _analyze(self, root: str) -> dict[str, Any]:
        root_path = Path(root).resolve()
        if not root_path.exists():
            raise FileNotFoundError(f"Root directory not found: {root}")

        result: dict[str, Any] = {
            "files": [],
            "dependencies": {},
            "dev_dependencies": {},
            "summary": {},
        }

        for filename, parser in self._registry.items():
            file_path = root_path / filename
            if not file_path.exists():
                continue

            try:
                parsed = await parser.parse(file_path)
            except Exception as exc:
                logger.warning(
                    "⚠️ [AnalyzeDependencies] %s parse failed: %s",
                    filename, exc,
                )
                continue

            if parsed.is_empty():
                continue

            result["files"].append(filename)
            result["dependencies"].update(parsed.dependencies)
            result["dev_dependencies"].update(parsed.dev_dependencies)

        result["summary"] = {
            "total_dependencies": len(result["dependencies"]),
            "total_dev_dependencies": len(result["dev_dependencies"]),
            "total_files": len(result["files"]),
        }
        return result


__all__ = ["AnalyzeDependenciesTool"]
