# tools/system/list_files.py

from __future__ import annotations

from pathlib import Path
from typing import Any, Iterator

from pydantic import BaseModel, Field

from forgecode.core.exceptions import SandboxError
from forgecode.tools.base_tool import Tool, ToolResult


# ============================================================================
# ARGUMENTS
# ============================================================================


class ListFilesArgs(BaseModel):
    path: str = Field(
        default=".",
        description="Chemin relatif dans la sandbox",
    )

    max_depth: int = Field(
        default=4,
        ge=0,
        description="Profondeur maximale de recherche",
    )

    include_dirs: bool = Field(
        default=False,
        description="Inclure les dossiers dans les résultats",
    )


# ============================================================================
# TOOL
# ============================================================================


class ListFilesTool(Tool):
    name = "list_files"

    description = (
        "Liste les fichiers dans la sandbox avec profondeur limitée."
    )

    # ------------------------------------------------------------------
    # PUBLIC API
    # ------------------------------------------------------------------

    async def run(self, **kwargs: Any) -> ToolResult:
        """Liste les fichiers d'un répertoire de la sandbox."""
        args = ListFilesArgs(**kwargs)

        sandbox = self.get_sandbox()

        if sandbox is None:
            return self._error(
                "ListFilesTool: sandbox is not initialized",
            )

        base = self._resolve_base(
            sandbox=sandbox,
            path=args.path,
        )

        if isinstance(base, ToolResult):
            return base

        root = self._get_root(sandbox)

        if isinstance(root, ToolResult):
            return root

        results = self._collect_entries(
            base=base,
            root=root,
            max_depth=args.max_depth,
            include_dirs=args.include_dirs,
        )

        if isinstance(results, ToolResult):
            return results

        return self._build_result(
            results=results,
            args=args,
        )

    # ------------------------------------------------------------------
    # PATH
    # ------------------------------------------------------------------

    @staticmethod
    def _resolve_base(
        sandbox: Any,
        path: str,
    ) -> Path | ToolResult:
        """Résout et valide le répertoire de départ."""
        try:
            base = sandbox.resolve(path)

        except SandboxError as exc:
            return ListFilesTool._error(
                str(exc),
                metadata={"path": path},
            )

        except Exception as exc:
            return ListFilesTool._error(
                f"Failed to resolve path: {exc}",
                metadata={"path": path},
            )

        if not base.exists():
            return ListFilesTool._error(
                f"Path not found: {path}",
                metadata={"path": path},
            )

        if not base.is_dir():
            return ListFilesTool._error(
                f"Not a directory: {path}",
                metadata={"path": path},
            )

        return base

    @staticmethod
    def _get_root(
        sandbox: Any,
    ) -> Path | ToolResult:
        """Récupère la racine de la sandbox."""
        root = getattr(sandbox, "root", None)

        if root is None:
            return ListFilesTool._error(
                "ListFilesTool: sandbox root is not initialized",
            )

        return root

    # ------------------------------------------------------------------
    # COLLECTION
    # ------------------------------------------------------------------

    @staticmethod
    def _collect_entries(
        base: Path,
        root: Path,
        max_depth: int,
        include_dirs: bool,
    ) -> list[str] | ToolResult:
        """Parcourt le répertoire et collecte les chemins."""
        results: list[str] = []

        try:
            for path in ListFilesTool._iter_entries(base):
                if not ListFilesTool._within_depth(
                    path=path,
                    base=base,
                    max_depth=max_depth,
                ):
                    continue

                if not ListFilesTool._is_allowed_type(
                    path=path,
                    include_dirs=include_dirs,
                ):
                    continue

                relative_path = ListFilesTool._relative_to_root(
                    path=path,
                    root=root,
                )

                if relative_path is None:
                    continue

                results.append(str(relative_path))

        except OSError as exc:
            return ListFilesTool._error(
                f"Failed to list files: {exc}",
            )

        results.sort()
        return results

    @staticmethod
    def _iter_entries(base: Path) -> Iterator[Path]:
        """Retourne les entrées du répertoire récursivement."""
        yield from base.rglob("*")

    # ------------------------------------------------------------------
    # FILTERS
    # ------------------------------------------------------------------

    @staticmethod
    def _within_depth(
        path: Path,
        base: Path,
        max_depth: int,
    ) -> bool:
        """Vérifie que l'entrée respecte la profondeur demandée."""
        relative_path = path.relative_to(base)

        return len(relative_path.parts) <= max_depth + 1

    @staticmethod
    def _is_allowed_type(
        path: Path,
        include_dirs: bool,
    ) -> bool:
        """Détermine si l'entrée doit apparaître dans le résultat."""
        if path.is_file():
            return True

        return include_dirs and path.is_dir()

    # ------------------------------------------------------------------
    # ROOT SAFETY
    # ------------------------------------------------------------------

    @staticmethod
    def _relative_to_root(
        path: Path,
        root: Path,
    ) -> Path | None:
        """Retourne le chemin relatif à la racine de la sandbox."""
        try:
            return path.relative_to(root)

        except ValueError:
            return None

    # ------------------------------------------------------------------
    # RESULT
    # ------------------------------------------------------------------

    @staticmethod
    def _build_result(
        results: list[str],
        args: ListFilesArgs,
    ) -> ToolResult:
        """Construit le résultat standardisé."""
        return ToolResult(
            success=True,
            output=results,
            error=None,
            metadata={
                "count": len(results),
                "base": args.path,
                "max_depth": args.max_depth,
                "include_dirs": args.include_dirs,
            },
        )

    # ------------------------------------------------------------------
    # ERROR
    # ------------------------------------------------------------------

    @staticmethod
    def _error(
        message: str,
        metadata: dict[str, Any] | None = None,
    ) -> ToolResult:
        """Construit un résultat d'erreur uniforme."""
        return ToolResult(
            success=False,
            output=None,
            error=message,
            metadata=metadata or {},
        )
