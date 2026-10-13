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

from pathlib import Path
from typing import Any

import aiofiles

from forgecode.core.logger import LoggerManager
from forgecode.tools.base_tool import Tool, ToolResult

from .analyzer import (
    FunctionPattern,
    detect_complex_functions,
    normalize_ast,
)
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

    # ------------------------------------------------------------------
    # RUN
    # ------------------------------------------------------------------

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
        return self._refactor(args, source)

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

    def _refactor(
        self,
        args: AutoRefactorArgs,
        source: str,
    ) -> ToolResult:
        """Analyse + split + normalisation + retour."""
        # 1. Analyse initiale
        try:
            patterns = detect_complex_functions(
                source, max_rank=args.max_rank
            )
        except SyntaxError as exc:
            return error_result(
                f"Invalid Python source: {exc.msg} (line {exc.lineno})",
                metadata={"path": args.path},
            )

        skippable = [p for p in patterns if not p.is_splittable]

        # 2. Boucle récursive de split
        new_source, splits_info, iteration = self._run_splits_loop(
            source, args,
        )

        # 3. Normalisation AST globale
        new_source, normalized_applied = self._normalize_if_needed(
            new_source, args,
        )

        # 4. Aucun changement → early return
        if not splits_info and not normalized_applied:
            logger.info(
                "🔍 [AutoRefactor] No change for %s "
                "(no split, no normalization)",
                args.path,
            )
            return success_result(
                content=source,
                metadata=self._no_change_metadata(
                    args, source,
                    complex_count=len(patterns),
                    reason="no split, no normalization",
                ),
            )

        # 5. Résumé + retour
        logger.info(
            "✅ [AutoRefactor] Refactored %s : %d split(s) "
            "(iter=%d), normalized=%s, %d skipped",
            args.path, len(splits_info), iteration,
            normalized_applied, len(skippable),
        )

        return success_result(
            content=new_source,
            metadata=self._build_metadata(
                args=args,
                source=source,
                new_source=new_source,
                splits_info=splits_info,
                skippable=skippable,
                iteration=iteration,
                normalized_applied=normalized_applied,
            ),
        )

    # ------------------------------------------------------------------
    # BOUCLE RÉCURSIVE
    # ------------------------------------------------------------------

    def _run_splits_loop(
        self,
        source: str,
        args: AutoRefactorArgs,
    ) -> tuple[str, list[dict[str, Any]], int]:
        """
        Boucle récursive : applique les splits jusqu'à stabilité.

        Returns:
            (new_source, splits_info, iterations)
        """
        new_source = source
        splits_info: list[dict[str, Any]] = []
        iteration = 0

        while iteration < args.max_iterations:
            iteration += 1

            try:
                current_patterns = detect_complex_functions(
                    new_source, max_rank=args.max_rank
                )
            except SyntaxError:
                logger.warning(
                    "⚠️ [AutoRefactor] Invalid Python after iteration %d",
                    iteration,
                )
                break

            current_splittable = [
                p for p in current_patterns if p.is_splittable
            ]

            if not current_splittable:
                break

            iteration_splits = 0
            for pattern in current_splittable:
                result = self._apply_split(new_source, pattern)
                if result is None:
                    logger.warning(
                        "⚠️ [AutoRefactor] Split failed for %s",
                        pattern.qualname,
                    )
                    continue

                new_source = result
                iteration_splits += 1
                splits_info.append({
                    "qualname": pattern.qualname,
                    "helper": self._helper_name(pattern),
                    "rank_before": pattern.rank,
                    "complexity_before": pattern.complexity,
                    "iteration": iteration,
                })
                logger.info(
                    "🔧 [AutoRefactor] [iter %d] Split %s "
                    "(rank %s, cc=%d)",
                    iteration, pattern.qualname,
                    pattern.rank, pattern.complexity,
                )

            if iteration_splits == 0:
                break

        return new_source, splits_info, iteration

    # ------------------------------------------------------------------
    # NORMALISATION
    # ------------------------------------------------------------------

    @staticmethod
    def _normalize_if_needed(
        source: str,
        args: AutoRefactorArgs,
    ) -> tuple[str, bool]:
        """
        Normalise l'AST global si `args.normalize` est True.

        Retire les parenthèses superflues (return (True) → return True).

        Returns:
            (source_normalisé_ou_original, applied)
        """
        if not args.normalize:
            return source, False

        normalized = normalize_ast(source)
        if normalized is None:
            return source, False
        if normalized == source:
            return source, False
        if not normalized.strip():
            return source, False

        logger.info(
            "🔧 [AutoRefactor] AST normalized (%d chars)",
            len(normalized),
        )
        return normalized, True

    # ------------------------------------------------------------------
    # APPLICATION D'UN SPLIT
    # ------------------------------------------------------------------

    @staticmethod
    def _apply_split(
        source: str,
        pattern: FunctionPattern,
    ) -> str | None:
        """
        Applique un split en remplaçant les lignes originales de la
        fonction par le nouveau code.
        """
        new_func_code = split_function(source, pattern)
        if new_func_code is None:
            return None

        lines = source.splitlines(keepends=True)
        start_idx = pattern.lineno - 1
        end_idx = pattern.end_lineno

        if start_idx < 0 or end_idx > len(lines):
            logger.warning(
                "⚠️ [AutoRefactor] Line range out of bounds for %s "
                "(lineno=%d, end=%d, total=%d)",
                pattern.qualname,
                pattern.lineno, pattern.end_lineno, len(lines),
            )
            return None

        # Trailing newline sur le nouveau code
        new_func_with_nl = new_func_code
        if not new_func_with_nl.endswith("\n"):
            new_func_with_nl += "\n"

        before = lines[:start_idx]
        after = lines[end_idx:]

        # Ajouter une ligne vide de séparation si nécessaire
        if after and not after[0].startswith("\n"):
            new_func_with_nl += "\n"

        return "".join(before) + new_func_with_nl + "".join(after)

    # ------------------------------------------------------------------
    # METADATA
    # ------------------------------------------------------------------

    @staticmethod
    def _helper_name(pattern: FunctionPattern) -> str:
        """Construit le nom du helper (utilisé dans les metadata)."""
        if pattern.regions:
            return f"_check_1..{len(pattern.regions)}"
        if _is_bool_pat(pattern):
            return f"_{pattern.name}_check"
        return f"_{pattern.name}_impl"

    @staticmethod
    def _build_metadata(
        args: AutoRefactorArgs,
        source: str,
        new_source: str,
        splits_info: list[dict[str, Any]],
        skippable: list[FunctionPattern],
        iteration: int,
        normalized_applied: bool,
    ) -> dict[str, Any]:
        """Construit les metadata du ToolResult final."""
        return {
            "path": args.path,
            "changed": new_source != source,
            "source_length": len(source),
            "target_length": len(new_source),
            "operation": "auto_refactor",
            "split_count": len(splits_info),
            "skipped_count": len(skippable),
            "iterations": iteration,
            "normalized": normalized_applied,
            "splits": splits_info,
            "skipped": [
                {"qualname": p.qualname, "reason": p.skip_reason}
                for p in skippable
            ],
            "max_rank": args.max_rank,
        }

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
            "iterations": 0,
            "normalized": False,
            "complex_count": complex_count,
            "reason": reason or "no splittable function",
            "max_rank": args.max_rank,
        }


# ============================================================================
# HELPERS MODULE-LEVEL
# ============================================================================


def _is_bool_pat(pattern: FunctionPattern) -> bool:
    """Wrapper local pour is_bool_function."""
    from .splitter.common import is_bool_function  # pylint: disable=import-outside-toplevel
    return is_bool_function(pattern)

__all__ = ["AutoRefactorTool"]
