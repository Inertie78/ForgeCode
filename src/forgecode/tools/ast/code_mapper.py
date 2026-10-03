# tools/ast/code_mapper.py

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict

from forgecode.tools.base_tool import Tool, ToolResult
from forgecode.utils.code.ast_editor import ASTEditor


class CodeMapperTool(Tool):
    """
    Tool pour mapper le code d'un projet.
    """

    name = "code_mapper"
    description = "Map the codebase structure and dependencies."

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
        Mappe le code du projet.

        Args:
            root: Chemin racine (défaut: workspace)
            language: Langage (défaut: python)
            max_files: Nombre max de fichiers (défaut: 50)
        """
        root = kwargs.get("root", "workspace")
        language = kwargs.get("language", "python")
        max_files = kwargs.get("max_files", 50)

        try:
            mapping = await self._map(root, language, max_files)

            return ToolResult(
                success=True,
                output=mapping,
                metadata={"root": root, "files": len(mapping.get("files", []))},
            )

        except Exception as e:
            return ToolResult(
                success=False,
                output=None,
                error=f"Failed to map code: {e}",
            )

    async def _map(
        self,
        root: str,
        language: str,
        max_files: int,
    ) -> Dict[str, Any]:
        """Mappe le code du projet."""

        root_path = Path(root).resolve()

        if not root_path.exists():
            raise FileNotFoundError(f"Root directory not found: {root}")

        result = {
            "root": str(root_path),
            "files": [],
            "summary": {
                "total_files": 0,
                "total_functions": 0,
                "total_classes": 0,
            },
        }

        ext_map = {
            "python": [".py"],
            "javascript": [".js", ".ts", ".jsx", ".tsx"],
        }

        extensions = ext_map.get(language, ext_map["python"])

        files_processed = 0

        for file_path in root_path.rglob("*"):
            if files_processed >= max_files:
                break

            if file_path.is_dir():
                continue
            if file_path.name in self.IGNORE_DIRS:
                continue

            ext = file_path.suffix.lower()
            if ext not in extensions:
                continue

            try:
                with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                    code = f.read()
            except Exception:
                continue

            editor = ASTEditor(language)
            tree = editor.parse(code)

            functions = []
            for func in editor.find_functions(tree, code):
                functions.append({
                    "name": func["name"],
                    "line": func["node"].start_point[0] + 1,
                })

            result["files"].append({
                "path": str(file_path.relative_to(root_path)),
                "functions": functions,
                "lines": len(code.splitlines()),
            })

            result["summary"]["total_files"] += 1
            result["summary"]["total_functions"] += len(functions)

            files_processed += 1

        return result
