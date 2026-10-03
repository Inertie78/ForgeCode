# tools/system/search_in_files.py

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import aiofiles
from pydantic import BaseModel, Field

from forgecode.core.exceptions import SandboxError
from forgecode.tools.base_tool import Tool, ToolResult


# ============================================================================
# ARGUMENTS
# ============================================================================


class SearchInFilesArgs(BaseModel):
    query: str = Field(
        ...,
        min_length=1,
        description="Texte ou regex à rechercher",
    )

    path: str = Field(
        default=".",
        description="Chemin relatif dans la sandbox",
    )

    regex: bool = Field(
        default=False,
        description="Activer la recherche regex",
    )

    max_results: int = Field(
        default=50,
        ge=1,
        description="Nombre maximal de résultats",
    )


# ============================================================================
# TOOL
# ============================================================================


class SearchInFilesTool(Tool):
    name = "search_in_files"

    description = (
        "Recherche du texte ou une regex "
        "dans les fichiers de la sandbox."
    )

    # ------------------------------------------------------------------
    # PUBLIC API
    # ------------------------------------------------------------------

    async def run(self, **kwargs: Any) -> ToolResult:
        """Recherche une chaîne ou une regex dans les fichiers."""
        args = SearchInFilesArgs(**kwargs)

        sandbox = self.get_sandbox()

        if sandbox is None:
            return self._error(
                "SearchInFilesTool: sandbox not initialized",
            )

        base = self._resolve_path(
            sandbox=sandbox,
            path=args.path,
        )

        if isinstance(base, ToolResult):
            return base

        pattern = self._compile_pattern(args)

        if isinstance(pattern, ToolResult):
            return pattern

        results, stats = await self._search_files(
            base=base,
            sandbox_root=sandbox.root,
            args=args,
            pattern=pattern,
        )

        return self._build_result(
            args=args,
            results=results,
            stats=stats,
        )

    # ------------------------------------------------------------------
    # PATH
    # ------------------------------------------------------------------

    @staticmethod
    def _resolve_path(
        sandbox: Any,
        path: str,
    ) -> Path | ToolResult:
        """Résout et valide le chemin de recherche."""
        try:
            base = sandbox.resolve(path)

        except SandboxError as exc:
            return SearchInFilesTool._error(
                str(exc),
                metadata={"path": path},
            )

        except Exception as exc:
            return SearchInFilesTool._error(
                f"Failed to resolve path: {exc}",
                metadata={"path": path},
            )

        if not base.exists():
            return SearchInFilesTool._error(
                f"Path not found: {path}",
                metadata={"path": path},
            )

        return base

    # ------------------------------------------------------------------
    # PATTERN
    # ------------------------------------------------------------------

    @staticmethod
    def _compile_pattern(
        args: SearchInFilesArgs,
    ) -> re.Pattern[str] | None | ToolResult:
        """Compile la regex si la recherche regex est activée."""
        if not args.regex:
            return None

        try:
            return re.compile(args.query)

        except re.error as exc:
            return SearchInFilesTool._error(
                f"Invalid regular expression: {exc}",
                metadata={
                    "query": args.query,
                    "regex": True,
                },
            )

    # ------------------------------------------------------------------
    # FILE DISCOVERY
    # ------------------------------------------------------------------

    @staticmethod
    def _iter_files(base: Path):
        """Retourne les fichiers à inspecter."""
        if base.is_file():
            yield base
            return

        yield from (
            file
            for file in base.rglob("*")
            if file.is_file()
        )

    # ------------------------------------------------------------------
    # SEARCH
    # ------------------------------------------------------------------

    async def _search_files(
        self,
        base: Path,
        sandbox_root: Path,
        args: SearchInFilesArgs,
        pattern: re.Pattern[str] | None,
    ) -> tuple[list[dict[str, Any]], dict[str, int]]:
        """Parcourt les fichiers et collecte les correspondances."""
        results: list[dict[str, Any]] = []

        files_scanned = 0
        unreadable_files = 0

        for file in self._iter_files(base):
            if len(results) >= args.max_results:
                break

            files_scanned += 1

            try:
                lines = await self._read_lines(file)

            except (OSError, UnicodeError):
                unreadable_files += 1
                continue

            matches = self._find_matches(
                file=file,
                lines=lines,
                sandbox_root=sandbox_root,
                query=args.query,
                pattern=pattern,
                remaining=args.max_results - len(results),
            )

            results.extend(matches)

        stats = {
            "files_scanned": files_scanned,
            "unreadable_files": unreadable_files,
        }

        return results, stats

    # ------------------------------------------------------------------
    # READ
    # ------------------------------------------------------------------

    @staticmethod
    async def _read_lines(file: Path) -> list[str]:
        """Lit toutes les lignes d'un fichier en UTF-8."""
        async with aiofiles.open(
            file,
            "r",
            encoding="utf-8",
            errors="ignore",
        ) as handle:
            return await handle.readlines()

    # ------------------------------------------------------------------
    # MATCHING
    # ------------------------------------------------------------------

    @staticmethod
    def _find_matches(
        file: Path,
        lines: list[str],
        sandbox_root: Path,
        query: str,
        pattern: re.Pattern[str] | None,
        remaining: int,
    ) -> list[dict[str, Any]]:
        """Retourne les lignes correspondant à la recherche."""
        relative_path = SearchInFilesTool._relative_path(
            file=file,
            sandbox_root=sandbox_root,
        )

        if relative_path is None:
            return []

        results: list[dict[str, Any]] = []

        for lineno, line in enumerate(lines, start=1):
            if len(results) >= remaining:
                break

            if not SearchInFilesTool._matches(
                line=line,
                query=query,
                pattern=pattern,
            ):
                continue

            results.append(
                {
                    "file": str(relative_path),
                    "line": lineno,
                    "content": line.rstrip("\r\n"),
                }
            )

        return results

    @staticmethod
    def _matches(
        line: str,
        query: str,
        pattern: re.Pattern[str] | None,
    ) -> bool:
        """Détermine si une ligne correspond à la recherche."""
        if pattern is not None:
            return pattern.search(line) is not None

        return query in line

    # ------------------------------------------------------------------
    # PATH SAFETY
    # ------------------------------------------------------------------

    @staticmethod
    def _relative_path(
        file: Path,
        sandbox_root: Path,
    ) -> Path | None:
        """Retourne le chemin relatif si le fichier est dans la sandbox."""
        try:
            return file.relative_to(sandbox_root)

        except ValueError:
            return None

    # ------------------------------------------------------------------
    # RESULT
    # ------------------------------------------------------------------

    @staticmethod
    def _build_result(
        args: SearchInFilesArgs,
        results: list[dict[str, Any]],
        stats: dict[str, int],
    ) -> ToolResult:
        """Construit le résultat standardisé."""
        truncated = len(results) >= args.max_results

        return ToolResult(
            success=True,
            output=results,
            error=None,
            metadata={
                "query": args.query,
                "path": args.path,
                "regex": args.regex,
                "count": len(results),
                "files_scanned": stats["files_scanned"],
                "unreadable_files": stats["unreadable_files"],
                "truncated": truncated,
                "max_results": args.max_results,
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
