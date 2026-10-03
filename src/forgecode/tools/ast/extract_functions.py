# tools/ast/extract_functions.py

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List

from forgecode.tools.base_tool import Tool, ToolResult
from forgecode.utils.code.ast_editor import ASTEditor


class ExtractFunctionsTool(Tool):
    """
    Tool pour extraire les fonctions d'un fichier.
    """

    name = "extract_functions"
    description = "Extract functions from a file using AST."

    async def run(self, **kwargs: Any) -> ToolResult:
        """
        Extrait les fonctions d'un fichier.

        Args:
            path: Chemin du fichier
            language: Langage (défaut: python)
        """
        path = kwargs.get("path")
        language = kwargs.get("language", "python")

        if not path:
            return ToolResult(
                success=False,
                output=None,
                error="Path is required",
            )

        try:
            functions = await self._extract(path, language)

            return ToolResult(
                success=True,
                output=functions,
                metadata={"path": path, "count": len(functions)},
            )

        except Exception as e:
            return ToolResult(
                success=False,
                output=None,
                error=f"Failed to extract functions: {e}",
            )

    async def _extract(self, path: str, language: str) -> List[Dict[str, Any]]:
        """Extrait les fonctions d'un fichier."""

        file_path = Path(path).resolve()

        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {path}")

        with open(file_path, "r", encoding="utf-8") as f:
            code = f.read()

        editor = ASTEditor(language)
        tree = editor.parse(code)

        results = []
        for func in editor.find_functions(tree, code):
            node = func["node"]

            # Extraire le corps
            body_node = node.child_by_field_name("body")
            body = ""
            if body_node:
                body = code[body_node.start_byte:body_node.end_byte]

            # Extraire les paramètres
            params_node = node.child_by_field_name("parameters")
            params = ""
            if params_node:
                params = code[params_node.start_byte:params_node.end_byte]

            results.append({
                "name": func["name"],
                "params": params,
                "body": body[:500],  # Limiter la taille
                "start_line": node.start_point[0] + 1,
                "end_line": node.end_point[0] + 1,
            })

        return results
