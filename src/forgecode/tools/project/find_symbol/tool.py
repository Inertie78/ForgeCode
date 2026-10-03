# tools/project/find_symbol/tool.py

from __future__ import annotations

from typing import Any

from forgecode.tools.base_tool import Tool, ToolResult

from .scanner import scan_project


class FindSymbolTool(Tool):
    """
    Tool pour rechercher des symboles dans le projet.

    Façade : la logique de scan est déléguée au module `scanner`.
    """

    name = "find_symbol"
    description = (
        "Find symbols (functions, classes, variables) in the project."
    )

    async def run(self, **kwargs: Any) -> ToolResult:
        """
        Recherche des symboles dans le projet.

        Args:
            symbol: Nom du symbole à rechercher
            root: Chemin racine (défaut: workspace)
            type: Type de symbole (function, class, variable, all)
            language: Langage (python, javascript, all)
        """
        symbol_name = kwargs.get("symbol")
        if not symbol_name:
            return ToolResult(
                success=False,
                output=None,
                error="Symbol name is required",
            )

        root = kwargs.get("root", "workspace")
        symbol_type = kwargs.get("type", "all")
        language = kwargs.get("language", "all")

        try:
            results = await self._find(
                symbol_name=symbol_name,
                root=root,
                symbol_type=symbol_type,
                language=language,
            )

            return ToolResult(
                success=True,
                output=results,
                metadata={
                    "symbol": symbol_name,
                    "matches": len(results),
                },
            )

        except Exception as e:
            return ToolResult(
                success=False,
                output=None,
                error=f"Failed to find symbol: {e}",
            )

    async def _find(
        self,
        symbol_name: str,
        root: str,
        symbol_type: str,
        language: str,
    ) -> list[dict[str, Any]]:
        """
        Recherche les symboles.

        Conservée pour compatibilité avec d'éventuels tests directs.
        Délègue au module `scanner`.
        """
        return scan_project(
            root=root,
            symbol_name=symbol_name,
            symbol_type=symbol_type,
            language=language,
        )
