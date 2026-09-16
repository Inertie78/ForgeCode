# tools/ast/tool/path_resolver.py

from __future__ import annotations

import os
from typing import Any


def resolve_path_in_sandbox(
    context: Any,
    path: str,
) -> str:
    """
    Résout un chemin dans la sandbox du contexte.

    Deux stratégies :
        1. sandbox.resolve(path) — API officielle
        2. Fallback : résolution manuelle avec workspace_root

    Raise PermissionError si le chemin sort de la sandbox.
    """
    if context is None:
        return path

    sandbox = getattr(context, "sandbox", None)
    workspace_root = getattr(context, "workspace_root", None)

    if sandbox is not None and hasattr(sandbox, "resolve"):
        try:
            resolved = sandbox.resolve(path)
            return str(resolved)
        except Exception as exc:
            raise PermissionError(f"Path escapes sandbox: {exc}") from exc

    if workspace_root is not None:
        return _resolve_via_workspace(workspace_root, path)

    return path


def _resolve_via_workspace(workspace_root: str, path: str) -> str:
    """Résolution manuelle du chemin dans le workspace."""
    real_root = os.path.realpath(workspace_root)

    if os.path.isabs(path):
        real_target = os.path.realpath(path)
    else:
        real_target = os.path.realpath(os.path.join(real_root, path))

    if not real_target.startswith(real_root):
        raise PermissionError(f"Path {path} escapes sandbox")

    return real_target
