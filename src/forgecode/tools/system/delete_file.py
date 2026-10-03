# tools/system/delete_file.py

from __future__ import annotations

import os

from pydantic import BaseModel, Field

from forgecode.tools.base_tool import Tool, ToolResult
from forgecode.core.exceptions import SandboxError


class DeleteFileArgs(BaseModel):
    path: str = Field(
        ...,
        description="Chemin relatif du fichier à supprimer dans la sandbox",
    )


class DeleteFileTool(Tool):
    name = "delete_file"
    description = "Supprime un fichier dans la sandbox (sécurisé)."

    async def run(self, **kwargs) -> ToolResult:
        args = DeleteFileArgs(**kwargs)

        # ---------------------------------------------------------
        # Vérification du contexte
        # ---------------------------------------------------------

        context = self.context

        if context is None:
            return ToolResult(
                success=False,
                output=None,
                error="Tool context is not initialized",
            )

        sandbox = getattr(context, "sandbox", None)

        if sandbox is None:
            return ToolResult(
                success=False,
                output=None,
                error="Sandbox not initialized for delete_file",
            )

        # ---------------------------------------------------------
        # Résolution sécurisée du chemin
        # ---------------------------------------------------------

        try:
            target = sandbox.resolve(args.path)

        except SandboxError as exc:
            return ToolResult(
                success=False,
                output=None,
                error=str(exc),
            )

        # ---------------------------------------------------------
        # Vérification de l'existence
        # ---------------------------------------------------------

        if not target.exists():
            return ToolResult(
                success=False,
                output=None,
                error=f"File not found: {args.path}",
            )

        # ---------------------------------------------------------
        # Vérification du type
        # ---------------------------------------------------------

        if not target.is_file():
            return ToolResult(
                success=False,
                output=None,
                error=f"Cannot delete directory: {args.path}",
            )

        # ---------------------------------------------------------
        # Suppression
        # ---------------------------------------------------------

        try:
            os.remove(target)

            return ToolResult(
                success=True,
                output=f"File deleted: {args.path}",
                error=None,
                metadata={
                    "path": args.path,
                },
            )

        except OSError as exc:
            return ToolResult(
                success=False,
                output=None,
                error=str(exc),
            )
