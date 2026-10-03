# tools/ast/rename_symbol.py

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict

from forgecode.tools.base_tool import Tool, ToolResult
from forgecode.tools.ast.operations import ASTOperations


class RenameSymbolTool(Tool):
    """
    Tool pour renommer des symboles dans le code.
    """

    name = "rename_symbol"
    description = "Rename symbols in code using AST."

    IGNORE_DIRS = {
        ".git",
        "__pycache__",
        "node_modules",
        ".venv",
        "venv",
        "dist",
        "build",
        "target",
    }

    async def run(self, **kwargs: Any) -> ToolResult:
        """
        Renomme un symbole.

        Args:
            path: Chemin du fichier
            old_name: Ancien nom
            new_name: Nouveau nom
            language: Langage (défaut: python)
        """
        path = kwargs.get("path")
        old_name = kwargs.get("old_name")
        new_name = kwargs.get("new_name")
        language = kwargs.get("language", "python")

        if not path or not old_name or not new_name:
            return ToolResult(
                success=False,
                output=None,
                error="path, old_name, and new_name are required",
            )

        try:
            result = await self._rename(path, old_name, new_name, language)

            return ToolResult(
                success=True,
                output=result,
                metadata={"path": path, "old": old_name, "new": new_name},
            )

        except Exception as e:
            return ToolResult(
                success=False,
                output=None,
                error=f"Failed to rename symbol: {e}",
            )

    async def _rename(
        self,
        path: str,
        old_name: str,
        new_name: str,
        language: str,
    ) -> Dict[str, Any]:
        """Renomme un symbole dans un fichier."""

        file_path = Path(path).resolve()

        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {path}")

        with open(file_path, "r", encoding="utf-8") as f:
            code = f.read()

        # Utiliser ASTOperations pour le renommage
        ops = ASTOperations(language)
        new_code, summary = ops.rename_symbol(code, {"symbol": old_name, "new_name": new_name})

        with open(file_path, "w", encoding="utf-8") as f:
            f.write(new_code)

        return {
            "path": str(file_path),
            "old_name": old_name,
            "new_name": new_name,
            "summary": summary,
        }
