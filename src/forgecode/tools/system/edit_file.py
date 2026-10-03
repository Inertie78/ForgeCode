# tools/system/edit_file.py

from __future__ import annotations

from typing import Any

import aiofiles
from pydantic import BaseModel, Field

from forgecode.core.exceptions import SandboxError
from forgecode.tools.base_tool import Tool, ToolResult
from forgecode.tools.patch.apply_patch import ApplyPatchTool
from forgecode.tools.patch.generate_diff import GenerateDiffTool


# ============================================================================
# ARGUMENTS
# ============================================================================


class EditFileArgs(BaseModel):
    path: str = Field(
        ...,
        description="Chemin relatif dans la sandbox",
    )

    new_content: str = Field(
        ...,
        description="Nouveau contenu complet du fichier",
    )


# ============================================================================
# TOOL
# ============================================================================


class EditFileTool(Tool):
    name = "edit_file"

    description = (
        "Modifie un fichier via diff + patch "
        "(édition intelligente)."
    )

    # ------------------------------------------------------------------
    # PUBLIC API
    # ------------------------------------------------------------------

    async def run(self, **kwargs: Any) -> ToolResult:
        """Modifie un fichier via génération et application d'un patch."""

        args = EditFileArgs(**kwargs)

        target = self._resolve_target(args.path)
        if isinstance(target, ToolResult):
            return target

        old_content = await self._read_file(target=target, path=args.path)
        if isinstance(old_content, ToolResult):
            return old_content

        if old_content == args.new_content:
            return self._no_changes_result(
                path=args.path,
                content=old_content,
            )

        diff = await self._generate_diff(
            path=args.path,
            old_content=old_content,
            new_content=args.new_content,
        )
        if isinstance(diff, ToolResult):
            return diff

        patch_error = await self._apply_patch(diff=diff, cwd=target.parent)
        if isinstance(patch_error, ToolResult):
            return patch_error

        return await self._verify_result(
            target=target,
            path=args.path,
            old_content=old_content,
            diff=diff,
        )

    # ------------------------------------------------------------------
    # HELPER : UNWRAP TOOL RESULT
    # ------------------------------------------------------------------

    @staticmethod
    def _unwrap_tool_result(
        result: Any,
        *,
        default_error: str,
        metadata: dict[str, Any],
        expect_type: type,
    ) -> Any | ToolResult:
        """
        Normalise un résultat d'appel de tool.

        - ToolResult en échec  → ToolResult d'erreur
        - ToolResult en succès → result.output (avec vérif de type optionnelle)
        - Résultat direct      → résultat (avec vérif de type optionnelle)
        """
        # 1. Cas ToolResult
        if isinstance(result, ToolResult):
            if not result.success:
                return EditFileTool._error(
                    result.error or default_error,
                    metadata=metadata,
                )

            value: Any = result.output

        # 2. Cas résultat direct
        else:
            value = result

        # 3. Vérification de type optionnelle
        if expect_type is not Any and not isinstance(value, expect_type):
            return EditFileTool._error(
                f"Expected {expect_type.__name__}, "
                f"got {type(value).__name__}",
                metadata=metadata,
            )

        return value

    # ------------------------------------------------------------------
    # TARGET
    # ------------------------------------------------------------------

    def _resolve_target(self, path: str) -> Any | ToolResult:
        """Résout et valide le fichier dans la sandbox."""

        sandbox = self.get_sandbox()
        if sandbox is None:
            return self._error(
                "Sandbox not initialized for edit_file",
                metadata={"path": path},
            )

        try:
            target = sandbox.resolve(path)
        except SandboxError as exc:
            return self._error(str(exc), metadata={"path": path})
        except Exception as exc:
            return self._error(
                f"Failed to resolve file: {exc}",
                metadata={"path": path},
            )

        if not target.exists():
            return self._error(
                f"File not found: {path}",
                metadata={"path": path},
            )

        if not target.is_file():
            return self._error(
                f"Not a file: {path}",
                metadata={"path": path},
            )

        return target

    # ------------------------------------------------------------------
    # READ
    # ------------------------------------------------------------------

    @staticmethod
    async def _read_file(
        target: Any,
        path: str,
    ) -> str | ToolResult:
        """Lit le contenu actuel du fichier."""

        try:
            async with aiofiles.open(
                target,
                "r",
                encoding="utf-8",
            ) as file:
                return await file.read()

        except FileNotFoundError:
            return EditFileTool._error(
                f"File not found: {path}",
                metadata={"path": path},
            )

        except OSError as exc:
            return EditFileTool._error(
                str(exc),
                metadata={"path": path},
            )

    # ------------------------------------------------------------------
    # DIFF
    # ------------------------------------------------------------------

    @staticmethod
    async def _generate_diff(
        path: str,
        old_content: str,
        new_content: str,
    ) -> str | ToolResult:
        """Génère le diff entre l'ancien et le nouveau contenu."""

        try:
            diff_tool = GenerateDiffTool()
            result = await diff_tool.run(
                path=path,
                old_code=old_content,
                new_code=new_content,
            )
        except Exception as exc:
            return EditFileTool._error(
                f"Failed to generate diff: {exc}",
                metadata={"path": path},
            )

        return EditFileTool._unwrap_tool_result(
            result,
            default_error="Diff generation failed",
            metadata={"path": path},
            expect_type=str,
        )

    # ------------------------------------------------------------------
    # PATCH
    # ------------------------------------------------------------------

    @staticmethod
    async def _apply_patch(
        diff: str,
        cwd: Any,
    ) -> ToolResult | None:
        """
        Applique le patch généré.

        Retourne None en cas de succès,
        un ToolResult d'erreur en cas d'échec.
        """

        try:
            patch_tool = ApplyPatchTool()
            result = await patch_tool.run(
                patch=diff,
                cwd=str(cwd),
            )
        except Exception as exc:
            return EditFileTool._error(
                f"Failed to apply patch: {exc}",
                metadata={"cwd": str(cwd)},
            )

        # Format moderne : ToolResult
        if isinstance(result, ToolResult):
            if result.success:
                return None
            return EditFileTool._error(
                result.error or "Patch failed to apply",
                metadata={"cwd": str(cwd), "patch": diff},
            )

        # Ancien format : dict avec returncode
        if isinstance(result, dict):
            return EditFileTool._normalize_patch_result(
                result=result,
                diff=diff,
                cwd=cwd,
            )

        return EditFileTool._error(
            "Patch tool returned an invalid result",
            metadata={"cwd": str(cwd)},
        )

    # ------------------------------------------------------------------
    # PATCH RESULT
    # ------------------------------------------------------------------

    @staticmethod
    def _normalize_patch_result(
        result: dict[str, Any],
        diff: str,
        cwd: Any,
    ) -> ToolResult | None:
        """Normalise l'ancien format de retour d'ApplyPatchTool."""

        returncode = result.get("returncode", 0)
        if returncode == 0:
            return None

        error = result.get("error")
        if not error:
            error = result.get("stderr", "Patch failed to apply")

        return EditFileTool._error(
            f"Patch failed: {error}",
            metadata={
                "cwd": str(cwd),
                "diff": diff,
                "returncode": returncode,
            },
        )

    # ------------------------------------------------------------------
    # VERIFY
    # ------------------------------------------------------------------

    @staticmethod
    async def _verify_result(
        target: Any,
        path: str,
        old_content: str,
        diff: str,
    ) -> ToolResult:
        """Relit le fichier après application du patch."""

        try:
            async with aiofiles.open(
                target,
                "r",
                encoding="utf-8",
            ) as file:
                final_content = await file.read()

        except OSError as exc:
            return EditFileTool._error(
                f"Patch applied but result could not be read: {exc}",
                metadata={
                    "path": path,
                    "diff": diff,
                },
            )

        return ToolResult(
            success=True,
            output=f"File edited: {path}",
            error=None,
            metadata={
                "path": path,
                "bytes": len(final_content.encode("utf-8")),
                "diff": diff,
                "changed": final_content != old_content,
            },
        )

    # ------------------------------------------------------------------
    # NO CHANGES
    # ------------------------------------------------------------------

    @staticmethod
    def _no_changes_result(
        path: str,
        content: str,
    ) -> ToolResult:
        """Résultat lorsqu'aucune modification n'est nécessaire."""

        return ToolResult(
            success=True,
            output=f"No changes required: {path}",
            error=None,
            metadata={
                "path": path,
                "bytes": len(content.encode("utf-8")),
                "diff": "",
                "changed": False,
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
        """Construit un ToolResult d'échec uniforme."""

        return ToolResult(
            success=False,
            output=None,
            error=message,
            metadata=metadata or {},
        )
