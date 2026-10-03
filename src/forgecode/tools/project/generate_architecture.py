# tools/project/generate_architecture.py

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List

from forgecode.tools.base_tool import Tool, ToolResult


class GenerateArchitectureTool(Tool):
    """
    Tool pour générer une représentation de l'architecture du projet.
    """

    name = "generate_architecture"
    description = "Generate a visual representation of the project architecture."

    # Extensions de fichiers à analyser
    IMPORTANT_EXTENSIONS = {
        ".py": "Python",
        ".js": "JavaScript",
        ".ts": "TypeScript",
        ".go": "Go",
        ".rs": "Rust",
        ".java": "Java",
    }

    IGNORE_DIRS = {
        ".git",
        "__pycache__",
        "node_modules",
        ".venv",
        "venv",
        "dist",
        "build",
        "target",
        "out",
    }

    async def run(self, **kwargs: Any) -> ToolResult:
        """
        Génère l'architecture du projet.

        Args:
            root: Chemin racine du projet (défaut: workspace)
            max_depth: Profondeur max (défaut: 5)
        """
        root = kwargs.get("root", "workspace")
        max_depth = kwargs.get("max_depth", 5)

        try:
            architecture = await self._generate(root, max_depth)

            return ToolResult(
                success=True,
                output=architecture,
                metadata={"root": root, "max_depth": max_depth},
            )

        except Exception as e:
            return ToolResult(
                success=False,
                output=None,
                error=f"Failed to generate architecture: {e}",
            )

    async def _generate(self, root: str, max_depth: int) -> Dict[str, Any]:
        """Génère l'architecture du projet."""

        root_path = Path(root).resolve()

        if not root_path.exists():
            raise FileNotFoundError(f"Root directory not found: {root}")

        result = {
            "name": root_path.name,
            "path": str(root_path),
            "structure": [],
            "summary": {
                "total_dirs": 0,
                "total_files": 0,
                "languages": {},
            },
        }

        # Construire l'arborescence
        await self._build_tree(
            root_path,
            root_path,
            result["structure"],
            depth=0,
            max_depth=max_depth,
        )

        # Compter les fichiers par langage
        for item in root_path.rglob("*"):
            if item.is_file():
                ext = item.suffix.lower()
                lang = self.IMPORTANT_EXTENSIONS.get(ext, "Other")
                result["summary"]["languages"][lang] = (
                    result["summary"]["languages"].get(lang, 0) + 1
                )

        return result

    async def _build_tree(
        self,
        root: Path,
        current: Path,
        structure: List,
        depth: int,
        max_depth: int,
    ):
        """Construit l'arborescence récursive."""

        if depth > max_depth:
            return

        try:
            items = sorted(current.iterdir(), key=lambda x: (not x.is_dir(), x.name))
        except PermissionError:
            return

        for item in items:
            if item.name in self.IGNORE_DIRS:
                continue

            if item.is_dir():
                entry = {
                    "name": item.name,
                    "type": "directory",
                    "children": [],
                }
                structure.append(entry)
                await self._build_tree(
                    root,
                    item,
                    entry["children"],
                    depth + 1,
                    max_depth,
                )
            else:
                ext = item.suffix.lower()
                entry = {
                    "name": item.name,
                    "type": "file",
                    "extension": ext,
                    "size": item.stat().st_size,
                }
                structure.append(entry)
