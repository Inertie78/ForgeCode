# tools/system/read_file.py

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field

from forgecode.core.exceptions import SandboxError
from forgecode.tools.base_tool import Tool, ToolResult


# ============================================================================
# ARGUMENTS
# ============================================================================


class ReadFileArgs(BaseModel):
    path: str = Field(
        ...,
        min_length=1,
        description="Chemin relatif du fichier à lire dans la sandbox",
    )


# ============================================================================
# TOOL
# ============================================================================


class ReadFileTool(Tool):
    name = "read_file"

    description = "Lit un fichier dans la sandbox et renvoie son contenu."

    # ------------------------------------------------------------------
    # PUBLIC API
    # ------------------------------------------------------------------

    async def run(self, **kwargs: Any) -> ToolResult:
        """Lit un fichier et retourne un ToolResult standardisé."""

        args = ReadFileArgs(**kwargs)

        path: str = args.path

        # ------------------------------------------------------------------
        # SANDBOX
        # ------------------------------------------------------------------

        sandbox = self.get_sandbox()

        if sandbox is None:
            return ToolResult(
                success=False,
                output=None,
                error="ReadFileTool: sandbox not initialized",
                metadata={
                    "path": path,
                },
            )

        # ------------------------------------------------------------------
        # RESOLUTION SECURISEE
        # ------------------------------------------------------------------

        try:
            target = sandbox.resolve(path)

        except SandboxError as exc:
            return ToolResult(
                success=False,
                output=None,
                error=str(exc),
                metadata={
                    "path": path,
                },
            )

        except Exception as exc:
            return ToolResult(
                success=False,
                output=None,
                error=f"Failed to resolve path: {exc}",
                metadata={
                    "path": path,
                },
            )

        # ------------------------------------------------------------------
        # VALIDATION
        # ------------------------------------------------------------------

        if not target.exists():
            return ToolResult(
                success=False,
                output=None,
                error=f"File not found: {path}",
                metadata={
                    "path": path,
                },
            )

        if not target.is_file():
            return ToolResult(
                success=False,
                output=None,
                error=f"Not a file: {path}",
                metadata={
                    "path": path,
                },
            )

        # ------------------------------------------------------------------
        # LECTURE
        # ------------------------------------------------------------------

        try:
            content = target.read_text(
                encoding="utf-8",
            )

        except OSError as exc:
            return ToolResult(
                success=False,
                output=None,
                error=f"Failed to read file: {exc}",
                metadata={
                    "path": path,
                },
            )

        # ------------------------------------------------------------------
        # RESULTAT
        # ------------------------------------------------------------------

        return ToolResult(
            success=True,
            output=content,
            error=None,
            metadata={
                "path": path,
                "bytes": len(content.encode("utf-8")),
                "characters": len(content),
            },
        )
