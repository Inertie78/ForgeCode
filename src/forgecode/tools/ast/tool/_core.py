# tools/ast/tool/_core.py

from __future__ import annotations

import os
from typing import Any

from forgecode.core.logger import LoggerManager
from forgecode.tools.ast.diff import DiffGenerator
from forgecode.tools.ast.operations import ASTOperations
from forgecode.tools.ast.reader import AstFileReader

from ._async_result import _AsyncResult
from .code_mapper import code_mapper as code_mapper_fn
from .extractors import extract_functions, find_symbol
from .operation_executor import execute_operation
from .path_resolver import resolve_path_in_sandbox


class ASTEditTool:
    name = "ast_edit"
    description = (
        "AST-aware code editing tool. Supports: extract_functions, "
        "find_symbol, rename_symbol, code_mapper, replace_body, "
        "insert, delete."
    )

    def __init__(self):
        self._diff = DiffGenerator()
        self.context: Any | None = None
        self.logger = LoggerManager.get_logger(self.__class__.__name__)

    # ---------------------------------------------------------
    # run() — point d'entrée synchrone (retourne un _AsyncResult)
    # ---------------------------------------------------------
    def run(
        self,
        path: str,
        language: str,
        operation: str,
        target=None,
        code=None,
        **kwargs,
    ):
        target = target or {}

        # Résolution sandbox
        resolved_path = resolve_path_in_sandbox(self.context, path)

        coro = self._run(
            path=resolved_path,
            language=language,
            operation=operation,
            target=target,
            code=code,
            **kwargs,
        )
        return _AsyncResult(coro)

    # ---------------------------------------------------------
    # _run() — implémentation async
    # ---------------------------------------------------------
    async def _run(
        self,
        path: str,
        language: str,
        operation: str,
        target=None,
        code=None,
        **kwargs,
    ) -> dict[str, Any]:
        target = target or {}

        self.logger.debug(
            "🔧 [ASTEditTool] Running operation '%s' on %s",
            operation,
            path,
        )

        # --- code_mapper : gestion spéciale (dossier ou fichier) ---
        if operation == "code_mapper":
            return await self._handle_code_mapper(path, target)

        # --- extract_functions / find_symbol : lecture seule ---
        if operation in ("extract_functions", "find_symbol"):
            return await self._handle_read_operation(
                path, language, operation, target, code, kwargs
            )

        # --- opérations de modification ---
        return await self._handle_modification(
            path, language, operation, target, code, kwargs
        )

    # ---------------------------------------------------------
    # Handlers spécialisés
    # ---------------------------------------------------------
    async def _handle_code_mapper(
        self,
        path: str,
        target: dict[str, Any],
    ) -> dict[str, Any]:
        """Gère l'opération code_mapper (spéciale)."""
        reader = AstFileReader(context=self.context)

        try:
            resolved_path = reader._resolve_path(path)
            if os.path.isdir(resolved_path):
                return code_mapper_fn(resolved_path, self.logger)
        except Exception as exc:
            self.logger.debug(
                "🔧 [ASTEditTool] Path resolution for code_mapper: %s", exc
            )

        # Fallback : mapper le fichier directement
        return code_mapper_fn(path, self.logger)

    async def _handle_read_operation(
        self,
        path: str,
        language: str,
        operation: str,
        target: dict[str, Any],
        code: str | None,
        kwargs: dict[str, Any],
    ) -> dict[str, Any]:
        """Gère les opérations de lecture (extract_functions, find_symbol)."""
        reader = AstFileReader(context=self.context)
        try:
            old_code = await reader.read(path)
        except Exception as exc:
            self.logger.warning(
                "⚠️ [ASTEditTool] Could not read file: %s", exc
            )
            return {"success": False, "error": str(exc), "modified": False}

        ops = ASTOperations(language)
        return execute_operation(
            ops,
            operation,
            old_code,
            target,
            code,
            kwargs,
            extract_functions_fn=extract_functions,
            find_symbol_fn=find_symbol,
            context=self.context,
            logger=self.logger,
        )

    async def _handle_modification(
        self,
        path: str,
        language: str,
        operation: str,
        target: dict[str, Any],
        code: str | None,
        kwargs: dict[str, Any],
    ) -> dict[str, Any]:
        """Gère les opérations de modification."""
        reader = AstFileReader(context=self.context)
        try:
            old_code = await reader.read(path)
        except Exception as exc:
            self.logger.warning(
                "⚠️ [ASTEditTool] Could not read file for modification: %s", exc
            )
            return {"success": False, "error": str(exc), "modified": False}

        ops = ASTOperations(language)
        result = execute_operation(
            ops,
            operation,
            old_code,
            target,
            code,
            kwargs,
            extract_functions_fn=extract_functions,
            find_symbol_fn=find_symbol,
            context=self.context,
            logger=self.logger,
        )

        if isinstance(result, dict) and "error" in result:
            return result

        new_code, summary = result
        diff = self._diff.generate(old_code, new_code, path)
        await self._write_result(path, new_code)

        return {
            "success": True,
            "patch": diff,
            "preview": new_code[:800],
            "summary": summary,
            "modified": True,
        }

    async def _write_result(self, path: str, new_code: str) -> None:
        """Écrit le nouveau contenu (via ``write_file`` ou fallback).

        ``ast_edit`` modifie **intentionnellement** un fichier existant
        (opération AST vérifiée), donc on passe ``force_overwrite=True``
        pour contourner le guard par défaut de ``write_file``.

        Le ``ToolResult`` est vérifié : un refus du tool (guard, sandbox,
        I/O) est propagé comme ``RuntimeError`` au lieu d'être ignoré
        silencieusement. Le fallback ``open()`` ne s'exécute que si le
        registre n'expose **pas** de ``write_file``.
        """
        if self.context and hasattr(self.context, "registry"):
            write_tool = self.context.registry.get("write_file")
            if write_tool:
                result = await write_tool.run(
                    path=path,
                    content=new_code,
                    force_overwrite=True,
                )
                if not result.success:
                    raise RuntimeError(
                        f"ast_edit: write_file failed for '{path}': "
                        f"{result.error}"
                    )
                return

        with open(path, "w", encoding="utf-8") as f:
            f.write(new_code)
