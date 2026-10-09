# tools/system/write_file.py

from __future__ import annotations

from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field

from forgecode.core.exceptions import SandboxError
from forgecode.tools.base_tool import Tool, ToolResult


# ============================================================================
# ARGUMENTS
# ============================================================================


class WriteFileArgs(BaseModel):
    path: str = Field(
        ...,
        min_length=1,
        description="Chemin relatif dans la sandbox",
    )

    content: str = Field(
        ...,
        description="Contenu à écrire dans le fichier",
    )


# ============================================================================
# TOOL
# ============================================================================


class WriteFileTool(Tool):
    name = "write_file"

    description = "Écrit ou remplace un fichier dans la sandbox."

    async def run(self, **kwargs: Any) -> ToolResult:
        args = WriteFileArgs(**kwargs)

        path: str = args.path
        content: str = args.content

        # ------------------------------------------------------------------
        # SANDBOX
        # ------------------------------------------------------------------

        sandbox = self.get_sandbox()

        if sandbox is None:
            return ToolResult(
                success=False,
                output=None,
                error="WriteFileTool: sandbox not initialized",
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

        if target.exists() and not target.is_file():
            return ToolResult(
                success=False,
                output=None,
                error=f"Target is not a file: {path}",
                metadata={
                    "path": path,
                },
            )

        # ------------------------------------------------------------------
        # CREATION DU DOSSIER PARENT
        # ------------------------------------------------------------------

        try:
            target.parent.mkdir(
                parents=True,
                exist_ok=True,
            )

        except OSError as exc:
            return ToolResult(
                success=False,
                output=None,
                error=f"Failed to create parent directory: {exc}",
                metadata={
                    "path": path,
                },
            )

        # ------------------------------------------------------------------
        # ECRITURE
        # ------------------------------------------------------------------

        # Capturé AVANT write_text : le fichier existait-il déjà ?
        # Utilisé par le reviewer pour décider d'auto-approuver ou non.
        existed_before = target.exists()

        try:
            target.write_text(
                content,
                encoding="utf-8",
            )

        except OSError as exc:
            return ToolResult(
                success=False,
                output=None,
                error=f"Failed to write file: {exc}",
                metadata={
                    "path": path,
                },
            )

        # ------------------------------------------------------------------
        # RESULTAT
        # ------------------------------------------------------------------

        content_bytes = len(content.encode("utf-8")) # pylint: disable=no-member  # pylint: disable=no-member

        # --- CORRECTION : Normaliser le path pour éviter workspace/workspace/ ---
        # Le sandbox.resolve() résout correctement le chemin
        # Mais on retourne le path relatif proprement
        try:
            # Obtenir le chemin relatif par rapport à la sandbox
            sandbox_root = Path(sandbox.root).resolve()
            relative_path = target.resolve().relative_to(sandbox_root)
            display_path = str(relative_path)
        except Exception:
            display_path = path

        return ToolResult(
            success=True,
            output=f"File written: {display_path}",
            error=None,
            metadata={
                "path": display_path,
                "bytes": content_bytes,
                "characters": len(content),
                "existed_before": existed_before,
            },
        )
