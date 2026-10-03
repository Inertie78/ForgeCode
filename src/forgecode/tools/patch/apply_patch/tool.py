# tools/patch/apply_patch/tool.py

from __future__ import annotations

import asyncio
from typing import Any

from forgecode.core.logger import LoggerManager
from forgecode.tools.base_tool import (
    Tool,
    ToolContextProtocol,
    ToolResult,
)

from .command_runner import run_patch_command
from .constants import LOG_TOOL_NAME
from .cwd_resolver import resolve_cwd
from .patch_validator import validate_patch
from .path_validator import validate_patch_paths
from .temp_writer import cleanup_temp, write_temp_patch


logger = LoggerManager.get_logger(__name__)


class ApplyPatchTool(Tool):
    """
    Applique un unified diff dans le workspace.

    Contrat :
        Tool.run(...) -> ToolResult

    Le patch est écrit dans un fichier temporaire puis appliqué
    avec la commande système `patch`.

    Les chemins contenus dans le patch sont contrôlés afin
    d'empêcher une écriture hors du workspace autorisé.
    """

    name = LOG_TOOL_NAME
    description = "Apply a unified diff patch to the workspace."

    def __init__(
        self,
        context: ToolContextProtocol | None = None,
    ) -> None:
        super().__init__(context=context)

    async def run(
        self,
        patch: str,
        cwd: str = ".",
        **kwargs: Any,
    ) -> ToolResult:
        validation_error = self._validate_patch(patch)
        if validation_error is not None:
            return self._error(
                message=validation_error,
                cwd=cwd,
            )

        resolved_cwd = self._resolve_cwd(cwd)
        if resolved_cwd is None:
            return self._error(
                message=f"Invalid patch working directory: {cwd}",
                cwd=cwd,
            )

        path_error = self._validate_patch_paths(patch, resolved_cwd)
        if path_error is not None:
            return self._error(
                message=path_error,
                cwd=resolved_cwd,
            )

        temp_path: str | None = None

        try:
            temp_path = write_temp_patch(patch)

            return await self._run_patch_command(
                temp_path=temp_path,
                cwd=resolved_cwd,
            )

        except FileNotFoundError:
            logger.critical(
                "[%s] 'patch' command not found on system",
                LOG_TOOL_NAME,
            )
            return self._error(
                message="patch command not found on system",
                cwd=cwd,
                extra={"returncode": -1},
            )

        except asyncio.TimeoutError:
            logger.error(
                "🚨 [%s] Patch command timed out",
                LOG_TOOL_NAME,
            )
            return self._error(
                message="Patch command timed out",
                cwd=cwd,
            )

        except Exception as exc:
            logger.exception(
                "💥 [%s] Unexpected error: %s",
                LOG_TOOL_NAME,
                exc,
            )
            return self._error(
                message=str(exc),
                cwd=cwd,
                extra={"exception_type": type(exc).__name__},
            )

        finally:
            cleanup_temp(temp_path)

    # ------------------------------------------------------------------
    # FAÇADES (compat tests existants)
    # ------------------------------------------------------------------

    def _validate_patch(self, patch: str) -> str | None:
        """Façade : délègue à patch_validator.validate_patch()."""
        return validate_patch(patch)

    def _validate_patch_paths(
        self,
        patch: str,
        cwd: str,
    ) -> str | None:
        """Façade : délègue à path_validator.validate_patch_paths()."""
        return validate_patch_paths(patch, cwd)

    def _resolve_cwd(self, cwd: str) -> str | None:
        """Façade : délègue à cwd_resolver.resolve_cwd()."""
        return resolve_cwd(self.get_sandbox(), cwd)

    # ------------------------------------------------------------------
    # HELPERS
    # ------------------------------------------------------------------

    async def _run_patch_command(
        self,
        temp_path: str,
        cwd: str,
    ) -> ToolResult:
        """Exécute le patch et convertit le résultat en ToolResult."""
        phase, returncode, stdout_text, stderr_text = (
            await run_patch_command(temp_path=temp_path, cwd=cwd)
        )

        if returncode != 0:
            error_message = (
                "Patch validation failed."
                if phase == "dry-run"
                else "Patch failed to apply."
            )
            return ToolResult(
                success=False,
                output={
                    "stdout": stdout_text,
                    "stderr": stderr_text,
                },
                error=error_message,
                metadata={
                    "tool": self.name,
                    "cwd": cwd,
                    "returncode": returncode,
                    "phase": phase,
                },
            )

        return ToolResult(
            success=True,
            output={
                "success": True,
                "stdout": stdout_text,
                "stderr": stderr_text,
                "returncode": 0,
            },
            error=None,
            metadata={
                "tool": self.name,
                "cwd": cwd,
                "returncode": 0,
                "phase": "apply",
            },
        )

    def _error(
        self,
        message: str,
        cwd: str,
        extra: dict[str, Any] | None = None,
    ) -> ToolResult:
        """Construit un ToolResult d'erreur uniforme."""
        metadata: dict[str, Any] = {
            "tool": self.name,
            "cwd": cwd,
        }
        if extra:
            metadata.update(extra)

        return ToolResult(
            success=False,
            output=None,
            error=message,
            metadata=metadata,
        )
