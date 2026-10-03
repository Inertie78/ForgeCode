# tools/system/append_file.py

from __future__ import annotations

from pathlib import Path
from typing import Any

import aiofiles
from pydantic import BaseModel, Field

from forgecode.core.exceptions import SandboxError
from forgecode.core.logger import LoggerManager
from forgecode.tools.base_tool import Tool, ToolContextProtocol, ToolResult


logger = LoggerManager.get_logger(__name__)


# ============================================================================
# ARGUMENTS
# ============================================================================


class AppendFileArgs(BaseModel):
    path: str = Field(
        ...,
        description="Chemin relatif dans la sandbox",
    )
    content: str = Field(
        ...,
        description="Contenu à ajouter à la fin du fichier",
    )


# ============================================================================
# HELPERS — RÉSULTATS
# ============================================================================


def _error(
    message: str,
    **metadata: Any,
) -> ToolResult:
    """Construit un ToolResult d'erreur uniforme."""
    return ToolResult(
        success=False,
        output=None,
        error=message,
        metadata=metadata,
    )


# ============================================================================
# HELPERS — SANDBOX
# ============================================================================


def _resolve_sandbox(
    tool: Tool,
) -> tuple[Any | None, ToolResult | None]:
    """
    Récupère la sandbox du tool.

    Returns:
        (sandbox, None) si OK, (None, ToolResult d'erreur) sinon.
    """
    context: ToolContextProtocol | None = tool.context

    if context is None:
        return None, _error("Tool context is not initialized")

    sandbox = getattr(context, "sandbox", None)

    if sandbox is None:
        return None, _error("Sandbox not initialized for append_file")

    return sandbox, None


def _resolve_target(
    sandbox: Any,
    path: str,
) -> tuple[Path | None, ToolResult | None]:
    """
    Résout le chemin cible dans la sandbox.

    Returns:
        (target, None) si OK, (None, ToolResult d'erreur) sinon.
    """
    try:
        target = sandbox.resolve(path)
    except SandboxError as exc:
        return None, _error(str(exc))

    return target, None


# ============================================================================
# HELPERS — CRÉATION
# ============================================================================


def _ensure_parent_dir(target: Path) -> None:
    """Crée le dossier parent si nécessaire."""
    target.parent.mkdir(parents=True, exist_ok=True)


async def _write_new_file(target: Path, content: str) -> None:
    """Écrit le contenu dans un nouveau fichier."""
    async with aiofiles.open(target, "w", encoding="utf-8") as file:
        await file.write(content)


async def _create_file(
    target: Path,
    content: str,
    path: str,
) -> ToolResult:
    """
    Crée le fichier cible (avec ses parents) et écrit le contenu.

    Comportement : si le fichier existe déjà, il est **écrasé**.
    C'est l'appelant (`run`) qui décide quand appeler cette
    fonction — ici on ne vérifie pas l'existence.
    """
    logger.info(
        "🔍 [AppendFile] File does not exist, creating: %s",
        path,
    )

    try:
        _ensure_parent_dir(target)
        await _write_new_file(target, content)
    except OSError as exc:
        return _error(
            f"Failed to create file: {exc}",
            path=path,
            action="create",
        )
    except Exception as exc:
        return _error(
            f"Failed to create file: {exc}",
            path=path,
            action="create",
        )

    return ToolResult(
        success=True,
        output=f"File created with content: {path}",
        error=None,
        metadata={
            "bytes_written": len(content),
            "action": "created",
        },
    )


# ============================================================================
# HELPERS — VALIDATION
# ============================================================================


def _validate_existing_file(
    target: Path,
    path: str,
) -> ToolResult | None:
    """
    Vérifie que le chemin existant est bien un fichier.

    Returns:
        None si OK, sinon ToolResult d'erreur.
    """
    if not target.is_file():
        return _error(f"Not a file: {path}", path=path)
    return None


# ============================================================================
# HELPERS — APPEND
# ============================================================================


async def _read_current_content(target: Path) -> str:
    """Lit le contenu actuel du fichier, ou '' en cas d'erreur."""
    try:
        async with aiofiles.open(target, "r", encoding="utf-8") as file:
            return await file.read()
    except Exception:
        return ""


def _prepare_append_content(current: str, new: str) -> str:
    """
    Ajoute un saut de ligne avant `new` si `current` ne finit
    pas déjà par un \\n (et n'est pas vide).
    """
    if current and not current.endswith("\n"):
        return "\n" + new
    return new


async def _write_append(target: Path, content: str) -> None:
    """Ajoute `content` à la fin du fichier."""
    async with aiofiles.open(target, "a", encoding="utf-8") as file:
        await file.write(content)


async def _append_to_file(
    target: Path,
    content: str,
    path: str,
) -> ToolResult:
    """Append le contenu au fichier cible."""
    current = await _read_current_content(target)
    to_write = _prepare_append_content(current, content)

    try:
        await _write_append(target, to_write)
    except Exception as exc:
        return _error(str(exc), path=path, action="append")

    logger.info(
        "🔍 [AppendFile] Content appended to: %s",
        path,
    )

    return ToolResult(
        success=True,
        output=f"Content appended to: {path}",
        error=None,
        metadata={
            "bytes_appended": len(to_write),
            "action": "appended",
        },
    )


# ============================================================================
# TOOL
# ============================================================================


class AppendFileTool(Tool):
    name = "append_file"
    description = (
        "Ajoute du contenu à la fin d'un fichier dans la sandbox."
    )

    async def run(self, **kwargs: Any) -> ToolResult:
        """
        Ajoute du contenu à un fichier.
        ...
        """
        args = AppendFileArgs(**kwargs)

        # 1. Sandbox
        sandbox, error = _resolve_sandbox(self)
        if error is not None:
            return error

        # 2. Résolution du chemin
        target, error = _resolve_target(sandbox, args.path)
        if error is not None:
            return error

        # ← AJOUT : narrowing pour Pylance
        assert target is not None

        # 3. Fichier existant ?
        if not target.exists():
            return await _create_file(
                target=target,
                content=args.content,
                path=args.path,
            )

        # 4. Fichier valide ?
        error = _validate_existing_file(target, args.path)
        if error is not None:
            return error

        # 5. Append
        return await _append_to_file(
            target=target,
            content=args.content,
            path=args.path,
        )
