# tools/project/summarize_project.py

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict

from forgecode.tools.base_tool import Tool, ToolResult


class SummarizeProjectTool(Tool):
    """
    Tool pour générer un résumé du projet.
    """

    name = "summarize_project"
    description = "Generate a summary of the project structure and key files."

    # Extensions de fichiers à analyser
    EXTENSIONS = {
        ".py": "Python",
        ".js": "JavaScript",
        ".ts": "TypeScript",
        ".jsx": "React JSX",
        ".tsx": "React TSX",
        ".go": "Go",
        ".rs": "Rust",
        ".java": "Java",
        ".c": "C",
        ".cpp": "C++",
        ".h": "C/C++ Header",
        ".hpp": "C++ Header",
        ".rb": "Ruby",
        ".php": "PHP",
        ".html": "HTML",
        ".css": "CSS",
        ".scss": "SCSS",
        ".json": "JSON",
        ".yaml": "YAML",
        ".yml": "YAML",
        ".toml": "TOML",
        ".md": "Markdown",
        ".txt": "Text",
        ".sh": "Shell",
        ".sql": "SQL",
    }

    # Dossiers à ignorer
    IGNORE_DIRS = {
        ".git",
        "__pycache__",
        "node_modules",
        ".venv",
        "venv",
        ".env",
        "dist",
        "build",
        "target",
        "out",
        ".idea",
        ".vscode",
        ".pytest_cache",
        ".mypy_cache",
        ".ruff_cache",
        "logs",
    }

    # Fichiers à ignorer
    IGNORE_FILES = {
        ".DS_Store",
        "Thumbs.db",
        "*.pyc",
        "*.pyo",
        "*.so",
        "*.dylib",
        "*.dll",
    }

    async def run(self, **kwargs: Any) -> ToolResult:
        """
        Génère un résumé du projet.

        Args:
            root: Chemin racine du projet (défaut: workspace)
            max_files: Nombre max de fichiers à lister (défaut: 100)
            include_content: Inclure le contenu des fichiers (défaut: False)
        """
        root = kwargs.get("root", "workspace")
        max_files = kwargs.get("max_files", 100)
        include_content = kwargs.get("include_content", False)

        try:
            summary = await self._summarize(
                root=root,
                max_files=max_files,
                include_content=include_content,
            )

            return ToolResult(
                success=True,
                output=summary,
                metadata={"root": root, "files_analyzed": len(summary.get("files", []))},
            )

        except Exception as e:
            return ToolResult(
                success=False,
                output=None,
                error=f"Failed to summarize project: {e}",
            )

    # ---------------------------------------------------------
    # Helpers (complexité A)
    # ---------------------------------------------------------

    @staticmethod
    def _empty_summary(root_path: Path) -> Dict[str, Any]:
        """Structure vide du résumé."""
        return {
            "name": root_path.name,
            "path": str(root_path),
            "total_files": 0,
            "total_lines": 0,
            "file_types": {},
            "files": [],
            "directories": [],
        }

    def _should_skip_dir(self, item: Path) -> bool:
        """True si le dossier est dans IGNORE_DIRS."""
        return item.name in self.IGNORE_DIRS

    def _should_skip_file(self, item: Path) -> bool:
        """True si le fichier matche un pattern de IGNORE_FILES."""
        return any(item.match(pattern) for pattern in self.IGNORE_FILES)

    def _read_file_info(
        self, item: Path, include_content: bool
    ) -> tuple[int, str | None]:
        """
        Lit le fichier, retourne (line_count, content).

        Retourne (0, None) si la lecture échoue.
        """
        try:
            with open(item, "r", encoding="utf-8", errors="ignore") as f:
                lines = f.readlines()
            line_count = len(lines)
            content = "".join(lines) if include_content else None
            return line_count, content
        except Exception:
            return 0, None

    def _build_file_entry(
        self,
        item: Path,
        root_path: Path,
        include_content: bool,
    ) -> Dict[str, Any]:
        """Construit le dict file_info pour un fichier."""
        line_count, content = self._read_file_info(item, include_content)
        ext = item.suffix.lower()

        entry: Dict[str, Any] = {
            "path": str(item.relative_to(root_path)),
            "name": item.name,
            "extension": ext,
            "type": self.EXTENSIONS.get(ext, "Unknown"),
            "lines": line_count,
            "size": item.stat().st_size,
        }

        if include_content and content:
            entry["content"] = content[:2000]

        return entry

    @staticmethod
    def _accumulate(summary: Dict[str, Any], entry: Dict[str, Any]) -> None:
        """Met à jour les compteurs du résumé avec une entrée fichier."""
        summary["files"].append(entry)
        summary["total_files"] += 1
        summary["total_lines"] += entry["lines"]

        file_type = entry["type"]
        summary["file_types"][file_type] = summary["file_types"].get(file_type, 0) + 1

    # ---------------------------------------------------------
    # Orchestrateur
    # ---------------------------------------------------------

    async def _summarize(
        self,
        root: str,
        max_files: int,
        include_content: bool,
    ) -> Dict[str, Any]:
        """Génère le résumé du projet."""
        root_path = Path(root).resolve()

        if not root_path.exists():
            raise FileNotFoundError(f"Root directory not found: {root}")

        summary = self._empty_summary(root_path)
        dirs: list[str] = []
        files_processed = 0

        for item in root_path.rglob("*"):
            if files_processed >= max_files:
                break

            if item.is_dir():
                if not self._should_skip_dir(item):
                    dirs.append(str(item.relative_to(root_path)))
                continue

            if self._should_skip_file(item):
                continue

            entry = self._build_file_entry(item, root_path, include_content)
            self._accumulate(summary, entry)
            files_processed += 1

        summary["directories"] = sorted(set(dirs))
        return summary
