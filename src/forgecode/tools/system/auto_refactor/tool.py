# tools/system/auto_refactor/tool.py

"""Tool AutoRefactorTool — refactorisation déterministe Python.

Lit un fichier, détecte les fonctions complexes (rank > max_rank),
les split en 2 (guards + helper), et retourne le nouveau contenu.

Contrairement à extract_to_file, ce tool :
    - N'appelle AUCUN LLM (déterministe)
    - Retourne le contenu refactoré prêt à être écrit
    - Est idempotent (refaire tourner = pas de changement)

Le pipeline (handler) écrit le contenu dans le fichier cible.
"""

from __future__ import annotations

import ast
from pathlib import Path
from typing import Any

import aiofiles

from forgecode.core.logger import LoggerManager
from forgecode.tools.base_tool import Tool, ToolResult

from .analyzer import FunctionPattern, detect_complex_functions
from .args import AutoRefactorArgs
from .errors import error_result, success_result
from .splitter import split_function


logger = LoggerManager.get_logger(__name__)


# ============================================================================
# TOOL
# ============================================================================


class AutoRefactorTool(Tool):
    """
    Refactorise un fichier Python pour réduire la complexité
    cyclomatique des fonctions.

    Ne touche QUE les fonctions avec un pattern "guards + corps"
    bien identifié. Les autres fonctions complexes sont laissées
    intactes (skip).

    Ne fait PAS d'appel LLM.
    """

    name = "auto_refactor"

    description = (
        "Refactorise un fichier Python en splitant les fonctions "
        "complexes (rank > max_rank) selon le pattern 'guards + corps'. "
        "Aucun LLM utilisé : les transformations sont déterministes. "
        "Retourne le contenu refactoré dans output."
    )

    async def run(self, **kwargs: Any) -> ToolResult:
        """Point d'entrée : analyse + split + retour du contenu."""
        # 1. Valider args
        try:
            args = AutoRefactorArgs(**kwargs)
        except Exception as exc:  # noqa: BLE001 — pylint: disable=broad-except
            return error_result(f"Invalid arguments: {exc}")

        # 2. Sandbox
        sandbox = self.get_sandbox()
        if sandbox is None:
            return error_result(
                "auto_refactor: sandbox is not initialized"
            )

        # 3. Résoudre le chemin
        try:
            target_path = Path(sandbox.resolve(args.path)).resolve()
        except Exception as exc:  # noqa: BLE001 — pylint: disable=broad-except
            return error_result(
                f"Invalid path '{args.path}': {exc}",
                metadata={"path": args.path},
            )

        if not target_path.exists():
            return error_result(
                f"Path does not exist: {args.path}",
                metadata={"path": args.path},
            )

        if not target_path.is_file():
            return error_result(
                f"Path is not a file: {args.path}",
                metadata={"path": args.path},
            )

        # 4. Lire le source
        source = await self._read_file(target_path, args.path)
        if isinstance(source, ToolResult):
            return source

        # 5. Analyser + refactorer
        return await self._refactor(args, source)

    # ------------------------------------------------------------------
    # LECTURE
    # ------------------------------------------------------------------

    async def _read_file(
        self,
        target: Path,
        display_path: str,
    ) -> str | ToolResult:
        """Lit le fichier en UTF-8."""
        try:
            async with aiofiles.open(
                target, "r", encoding="utf-8"
            ) as file:
                return await file.read()
        except UnicodeDecodeError as exc:
            return error_result(
                f"File is not valid UTF-8: {exc}",
                metadata={"path": display_path},
            )
        except OSError as exc:
            return error_result(
                f"Failed to read file: {exc}",
                metadata={"path": display_path},
            )

    # ------------------------------------------------------------------
    # REFACTORISATION
    # ------------------------------------------------------------------

    async def _refactor(
        self,
        args: AutoRefactorArgs,
        source: str,
    ) -> ToolResult:
        """Analyse + split + retourne le résultat."""
        # 1. Analyse
        try:
            patterns = detect_complex_functions(
                source, max_rank=args.max_rank
            )
        except SyntaxError as exc:
            return error_result(
                f"Invalid Python source: {exc.msg} (line {exc.lineno})",
                metadata={"path": args.path},
            )

        if not patterns:
            logger.info(
                "🔍 [AutoRefactor] No complex function found in %s",
                args.path,
            )
            return success_result(
                content=source,
                metadata=self._no_change_metadata(args, source),
            )

        # 2. Filtrer les splittables
        splittable = [p for p in patterns if p.is_splittable]
        skippable = [p for p in patterns if not p.is_splittable]

        if not splittable:
            logger.info(
                "🔍 [AutoRefactor] %d complex function(s) but none "
                "splittable in %s",
                len(patterns), args.path,
            )
            return success_result(
                content=source,
                metadata=self._no_change_metadata(
                    args, source, complex_count=len(patterns),
                ),
            )

        # 3. Appliquer les splits
        new_source = source
        splits_info: list[dict[str, Any]] = []

        for pattern in splittable:
            result = self._apply_split(new_source, pattern)
            if result is None:
                logger.warning(
                    "⚠️ [AutoRefactor] Split failed for %s",
                    pattern.qualname,
                )
                continue

            new_source = result
            splits_info.append({
                "qualname": pattern.qualname,
                "helper": f"_{pattern.name}_check"
                          if _is_bool_pat(pattern)
                          else f"_{pattern.name}_impl",
                "rank_before": pattern.rank,
                "complexity_before": pattern.complexity,
            })
            logger.info(
                "🔧 [AutoRefactor] Split %s (rank %s, cc=%d)",
                pattern.qualname, pattern.rank, pattern.complexity,
            )

        if not splits_info:
            return success_result(
                content=source,
                metadata=self._no_change_metadata(
                    args, source,
                    complex_count=len(patterns),
                    reason="all splits failed",
                ),
            )

        # 4. Valider la syntaxe du résultat
        try:
            ast.parse(new_source)
        except SyntaxError as exc:
            return error_result(
                f"Refactoring produced invalid Python: "
                f"{exc.msg} (line {exc.lineno})",
                metadata={
                    "path": args.path,
                    "splits_attempted": len(splits_info),
                },
            )

        logger.info(
            "✅ [AutoRefactor] Refactored %s : %d split(s), "
            "%d skipped (not splittable)",
            args.path, len(splits_info), len(skippable),
        )

        return success_result(
            content=new_source,
            metadata={
                "path": args.path,
                "changed": new_source != source,
                "source_length": len(source),
                "target_length": len(new_source),
                "operation": "auto_refactor",
                "split_count": len(splits_info),
                "skipped_count": len(skippable),
                "splits": splits_info,
                "skipped": [
                    {"qualname": p.qualname, "reason": p.skip_reason}
                    for p in skippable
                ],
                "max_rank": args.max_rank,
            },
        )

    @staticmethod
    def _apply_split(
        source: str,
        pattern: FunctionPattern,
    ) -> str | None:
        """
        Applique un split sur le source en remplaçant les lignes
        originales de la fonction par le nouveau code.

        Utilise les lignes `pattern.lineno` à `pattern.end_lineno`.
        """
        new_func_code = split_function(source, pattern)
        if new_func_code is None:
            return None

        lines = source.splitlines(keepends=True)

        # Indices 0-based : lineno est 1-based
        start_idx = pattern.lineno - 1
        end_idx = pattern.end_lineno  # exclu (slice)

        if start_idx < 0 or end_idx > len(lines):
            logger.warning(
                "⚠️ [AutoRefactor] Line range out of bounds for %s "
                "(lineno=%d, end=%d, total=%d)",
                pattern.qualname,
                pattern.lineno, pattern.end_lineno, len(lines),
            )
            return None

        # Attention : le source contient la ligne avec sa newline.
        # Le nouveau code est produit SANS newline finale → on en ajoute.
        new_func_with_nl = new_func_code
        if not new_func_with_nl.endswith("\n"):
            new_func_with_nl += "\n"

        # Vérifier que la ligne suivante dans lines est vide ou
        # n'appartient pas à la fonction (sécurité)
        before = lines[:start_idx]
        after = lines[end_idx:]

        # Ajustement : si la ligne après la fonction n'est pas vide,
        # on insère une newline supplémentaire pour la séparation.
        if after and not after[0].startswith("\n"):
            new_func_with_nl += "\n"

        return "".join(before) + new_func_with_nl + "".join(after)

    # ------------------------------------------------------------------
    # METADATA
    # ------------------------------------------------------------------

    @staticmethod
    def _no_change_metadata(
        args: AutoRefactorArgs,
        source: str,
        complex_count: int = 0,
        reason: str = "",
    ) -> dict[str, Any]:
        """Metadata quand aucun changement n'est appliqué."""
        return {
            "path": args.path,
            "changed": False,
            "source_length": len(source),
            "target_length": len(source),
            "operation": "auto_refactor",
            "split_count": 0,
            "skipped_count": 0,
            "complex_count": complex_count,
            "reason": reason or "no splittable function",
            "max_rank": args.max_rank,
        }


# ============================================================================
# HELPERS
# ============================================================================


def _is_bool_pat(pattern: FunctionPattern) -> bool:
    """Wrapper local pour _is_bool_function."""
    from .splitter import _is_bool_function  # pylint: disable=import-outside-toplevel
    return _is_bool_function(pattern)


__all__ = ["AutoRefactorTool"]
