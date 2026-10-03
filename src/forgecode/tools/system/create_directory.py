# tools/system/create_directory.py

from __future__ import annotations

from pydantic import BaseModel, Field

from forgecode.tools.base_tool import Tool, ToolResult
from forgecode.core.exceptions import SandboxError


class CreateDirectoryArgs(BaseModel):
    path: str = Field(
        ...,
        description="Chemin relatif du dossier à créer dans la sandbox",
    )
    exist_ok: bool = Field(
        default=True,
        description="Ne pas échouer si le dossier existe déjà",
    )


class CreateDirectoryTool(Tool):
    name = "create_directory"
    description = "Crée un dossier dans la sandbox (sécurisé)."

    async def run(self, **kwargs) -> ToolResult:
        args = CreateDirectoryArgs(**kwargs)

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
                error="Sandbox not initialized for create_directory",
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
        # Création du dossier
        # ---------------------------------------------------------

        try:
            target.mkdir(
                parents=True,
                exist_ok=args.exist_ok,
            )

            return ToolResult(
                success=True,
                output=f"Directory created: {args.path}",
                error=None,
                metadata={
                    "path": args.path,
                },
            )

        except Exception as exc:
            return ToolResult(
                success=False,
                output=None,
                error=str(exc),
            )
