# tools/system/file_exists.py

from __future__ import annotations

from pydantic import BaseModel, Field

from forgecode.tools.base_tool import Tool, ToolResult
from forgecode.core.exceptions import SandboxError


class FileExistsArgs(BaseModel):
    path: str = Field(
        ...,
        description="Chemin relatif du fichier à vérifier dans la sandbox",
    )


class FileExistsTool(Tool):
    name = "file_exists"
    description = "Vérifie si un fichier existe dans la sandbox."

    async def run(self, **kwargs) -> ToolResult:
        args = FileExistsArgs(**kwargs)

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
                error="Sandbox not initialized for file_exists",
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
        # Vérification
        # ---------------------------------------------------------

        exists = target.exists() and target.is_file()

        return ToolResult(
            success=True,
            output=exists,
            error=None,
            metadata={
                "path": args.path,
                "exists": exists,
            },
        )
