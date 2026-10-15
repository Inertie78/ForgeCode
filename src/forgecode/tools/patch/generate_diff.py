# tools/patch/generate_diff.py

from __future__ import annotations

import difflib
from typing import Any

from forgecode.tools.base_tool import Tool, ToolResult

# ---------------------------------------------------------------------------
# TREE-SITTER OPTIONNEL
# ---------------------------------------------------------------------------

try:
    from tree_sitter import Language, Parser

    TS_AVAILABLE = True
except ImportError:
    Language = None
    Parser = None
    TS_AVAILABLE = False


class GenerateDiffTool(Tool):
    """
    Génère un unified diff à partir de deux versions d'un fichier.

    Tree-sitter est optionnel.
    Le diff reste généré avec difflib afin de garantir
    un comportement portable et stable.

    Le contexte est injecté par ToolRegistry._register().
    """

    name = "generate_diff"

    description = (
        "Generate a unified diff patch "
        "(AST-aware if tree-sitter is available)."
    )

    def __init__(self) -> None:
        super().__init__(context=None)

        self.ts_enabled = False
        self.parser: Any = None

        if not TS_AVAILABLE:
            return

        if Language is None or Parser is None:
            return

        try:
            language = Language(
                "parsers/my-languages.so",
                "python",
            )

            parser = Parser()
            parser.set_language(language)

        except Exception:
            self.ts_enabled = False
            self.parser = None
            return

        self.parser = parser
        self.ts_enabled = True

    def _metadata(
        self,
        path: str,
        *,
        changed: bool | None = None,
        lines_added: int | None = None,
        lines_removed: int | None = None,
    ) -> dict[str, Any]:
        """Construit les métadonnées communes du résultat."""

        metadata: dict[str, Any] = {
            "tool": self.name,
            "path": path,
        }

        if changed is not None:
            metadata["changed"] = changed

        metadata["ts_enabled"] = self.ts_enabled

        if lines_added is not None:
            metadata["lines_added"] = lines_added

        if lines_removed is not None:
            metadata["lines_removed"] = lines_removed

        return metadata

    def _validate_input(
        self,
        path: str,
        old_code: str,
        new_code: str,
    ) -> ToolResult | None:
        """Valide les arguments et retourne une erreur si nécessaire."""

        if not isinstance(path, str) or not path.strip():
            return ToolResult(
                success=False,
                output=None,
                error="path must be a non-empty string.",
                metadata={"tool": self.name},
            )

        if not isinstance(old_code, str):
            return ToolResult(
                success=False,
                output=None,
                error="old_code must be a string.",
                metadata=self._metadata(path),
            )

        if not isinstance(new_code, str):
            return ToolResult(
                success=False,
                output=None,
                error="new_code must be a string.",
                metadata=self._metadata(path),
            )

        return None

    def _build_diff(
        self,
        path: str,
        old_code: str,
        new_code: str,
    ) -> str:
        """Génère le unified diff."""

        old_lines = old_code.splitlines(keepends=True)
        new_lines = new_code.splitlines(keepends=True)

        diff_lines = difflib.unified_diff(
            old_lines,
            new_lines,
            fromfile=path,
            tofile=path,
            lineterm="",
        )

        return "\n".join(diff_lines)

    @staticmethod
    def _count_changes(diff: str) -> tuple[int, int]:
        """Compte les lignes ajoutées et supprimées."""

        added = 0
        removed = 0

        for line in diff.splitlines():
            if line.startswith(("+++", "---")):
                continue

            if line.startswith("+"):
                added += 1
            elif line.startswith("-"):
                removed += 1

        return added, removed

    def _unchanged_result(self, path: str) -> ToolResult:
        """Construit le résultat lorsqu'aucune modification n'existe."""

        return ToolResult(
            success=True,
            output="",
            error=None,
            metadata=self._metadata(
                path,
                changed=False,
                lines_added=0,
                lines_removed=0,
            ),
        )

    def _success_result(
        self,
        path: str,
        diff: str,
        added: int,
        removed: int,
    ) -> ToolResult:
        """Construit le résultat final d'un diff."""

        return ToolResult(
            success=True,
            output=diff,
            error=None,
            metadata=self._metadata(
                path,
                changed=bool(diff),
                lines_added=added,
                lines_removed=removed,
            ),
        )

    async def run(
        self,
        path: str,
        old_code: str,
        new_code: str,
        **kwargs: Any,
    ) -> ToolResult:
        """
        Génère un unified diff.

        Args:
            path:
                Chemin du fichier utilisé dans les headers du diff.

            old_code:
                Contenu original.

            new_code:
                Nouveau contenu.

        Returns:
            ToolResult contenant le diff dans `output`.
        """

        validation_error = self._validate_input(
            path,
            old_code,
            new_code,
        )
        if validation_error is not None:
            return validation_error

        if old_code == new_code:
            return self._unchanged_result(path)

        diff = self._build_diff(
            path,
            old_code,
            new_code,
        )

        added, removed = self._count_changes(diff)

        return self._success_result(
            path,
            diff,
            added,
            removed,
        )
