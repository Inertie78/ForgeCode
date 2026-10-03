# tools/ast/symbol_finder.py

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List

from forgecode.tools.base_tool import Tool, ToolResult


class SymbolFinderTool(Tool):
    """
    Tool pour trouver des symboles dans le code AST.
    """

    name = "symbol_finder"
    description = "Find symbols in code using AST parsing."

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
        Trouve des symboles dans le code.

        Args:
            symbol: Nom du symbole à trouver
            root: Chemin racine (défaut: workspace)
            language: Langage (python, javascript, all)
        """
        symbol = kwargs.get("symbol")
        if not symbol:
            return ToolResult(
                success=False,
                output=None,
                error="Symbol name is required",
            )

        root = kwargs.get("root", "workspace")
        language = kwargs.get("language", "python")

        try:
            results = await self._find_symbols(symbol, root, language)

            return ToolResult(
                success=True,
                output=results,
                metadata={"symbol": symbol, "matches": len(results)},
            )

        except Exception as e:
            return ToolResult(
                success=False,
                output=None,
                error=f"Failed to find symbols: {e}",
            )

    async def _find_symbols(
        self,
        symbol: str,
        root: str,
        language: str,
    ) -> List[Dict[str, Any]]:
        """Recherche les symboles."""

        root_path = Path(root).resolve()
        if not root_path.exists():
            raise FileNotFoundError(f"Root directory not found: {root}")

        results = []

        # Déterminer l'extension en fonction du langage
        ext_map = {
            "python": [".py"],
            "javascript": [".js", ".ts", ".jsx", ".tsx"],
            "all": [".py", ".js", ".ts", ".jsx", ".tsx", ".go", ".rs", ".java"],
        }

        extensions = ext_map.get(language, ext_map["all"])

        for file_path in root_path.rglob("*"):
            if file_path.is_dir():
                continue
            if file_path.name in self.IGNORE_DIRS:
                continue

            ext = file_path.suffix.lower()
            if ext not in extensions:
                continue

            try:
                with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                    content = f.read()
            except Exception:
                continue

            # Recherche simple par ligne pour l'instant
            # (AST complet nécessite tree-sitter)
            lines = content.splitlines()
            for line_num, line in enumerate(lines, 1):
                if symbol in line:
                    results.append({
                        "file": str(file_path.relative_to(root_path)),
                        "line": line_num,
                        "content": line.strip(),
                    })

        return results
