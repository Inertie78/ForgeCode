# tools/git/git_diff.py

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field

from forgecode.tools.base_tool import Tool, ToolResult
from forgecode.core.exceptions import SandboxError


class GitDiffArgs(BaseModel):
    path: str = Field(
        default=".",
        description="Chemin relatif dans la sandbox où exécuter git diff",
    )

    staged: bool = Field(
        default=False,
        description="Si True, exécute git diff --cached",
    )

    max_output: int = Field(
        default=15000,
        description="Taille max du diff renvoyé",
    )


class GitDiffTool(Tool):
    name = "git_diff"
    description = "Retourne le diff Git (staged ou non) dans la sandbox."

    async def run(self, **kwargs: Any) -> ToolResult:
        args = GitDiffArgs(**kwargs)

        # --------------------------------------------------------------
        # Vérification du contexte
        # --------------------------------------------------------------

        context = self.context

        if context is None:
            return ToolResult(
                success=False,
                output=None,
                error="Context not initialized for git_diff",
            )

        # --------------------------------------------------------------
        # Vérification de la sandbox
        # --------------------------------------------------------------

        sandbox = getattr(context, "sandbox", None)

        if sandbox is None:
            return ToolResult(
                success=False,
                output=None,
                error="Sandbox not initialized for git_diff",
            )

        # --------------------------------------------------------------
        # Résolution du chemin dans la sandbox
        # --------------------------------------------------------------

        try:
            cwd = sandbox.resolve(args.path)
        except SandboxError as exc:
            return ToolResult(
                success=False,
                output=None,
                error=str(exc),
            )

        # --------------------------------------------------------------
        # Registry des tools
        # --------------------------------------------------------------

        registry = getattr(context, "registry", None)

        if registry is None:
            return ToolResult(
                success=False,
                output=None,
                error="Tool registry not initialized for git_diff",
            )

        try:
            run_cmd = registry.get("run_command")
        except Exception as exc:
            return ToolResult(
                success=False,
                output=None,
                error=f"Unable to get run_command tool: {exc}",
            )

        # --------------------------------------------------------------
        # Commande Git
        # --------------------------------------------------------------

        command = (
            "git diff --cached"
            if args.staged
            else "git diff"
        )

        # --------------------------------------------------------------
        # Exécution
        # --------------------------------------------------------------

        result = await run_cmd.run(
            command=command,
            timeout=20,
            max_output=args.max_output,
            cwd=str(cwd),
        )

        if not result.success:
            return result

        diff_text = result.output or ""

        # --------------------------------------------------------------
        # Résultat structuré
        # --------------------------------------------------------------

        has_changes = bool(diff_text.strip())

        return ToolResult(
            success=True,
            output={
                "has_changes": has_changes,
                "diff": diff_text,
            },
            error=None,
            metadata={
                "path": args.path,
                "staged": args.staged,
                "length": len(diff_text),
            },
        )
