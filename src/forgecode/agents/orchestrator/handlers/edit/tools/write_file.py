# agents/orchestrator/handlers/edit/tools/write_file.py

"""Handler pour write_file."""

from __future__ import annotations

import json
from typing import Any

from ..constants import (
    FORCE_OVERWRITE_KEY,
    NEW_CONTENT_KEY,
    PATH_KEY,
    TIMELINE_WRITE_FILE_TEMPLATE,
)
from .base import BaseEditTool, ValidationError

#: Alias acceptés pour la clé de contenu (fallback LLM).
_CONTENT_KEYS = (NEW_CONTENT_KEY, "content", "text")


class WriteFileHandler(BaseEditTool):
    """Handler pour write_file."""

    @property
    def tool_name(self) -> str:
        """Tool name as exposed to the planner."""
        return "write_file"

    def validate(self, step: dict[str, Any]) -> ValidationError | None:
        """Reject steps that lack a target path."""
        if not step.get(PATH_KEY, ""):
            return ValidationError(
                f"Missing 'path' for {self.tool_name}",
            )
        return None

    def get_tool_args(self, step: dict[str, Any]) -> dict[str, Any]:
        """Map the plan step to ``WriteFileTool`` arguments.

        Accepte ``new_content`` (canonique) ou ``content`` (fallback
        LLM — le planner peut utiliser l'un ou l'autre).
        """
        return {
            "path": step.get(PATH_KEY, ""),
            "content": _extract_content(step),
            "force_overwrite": bool(
                step.get(FORCE_OVERWRITE_KEY, False)
            ),
        }

    def get_timeline_message(self, step: dict[str, Any]) -> str:
        """Timeline entry for a ``write_file`` step."""
        return TIMELINE_WRITE_FILE_TEMPLATE.format(
            path=step.get(PATH_KEY, ""),
        )

    def build_success(self, result: Any, step: dict[str, Any]) -> str:
        """JSON payload for a successful write."""
        path = step.get(PATH_KEY, "")
        metadata = getattr(result, "metadata", None) or {}
        existed_before = bool(metadata.get("existed_before", False))

        return json.dumps(
            {
                "success": True,
                "message": f"File written: {path}",
                "path": path,
                "existed_before": existed_before,
            },
            ensure_ascii=False,
        )

    def build_failure(self, result: Any, step: dict[str, Any]) -> str:
        """JSON payload for a failed write (including the overwrite guard)."""
        return json.dumps(
            {
                "success": False,
                "error": getattr(result, "error", "Unknown error"),
                "path": step.get(PATH_KEY, ""),
            },
            ensure_ascii=False,
        )

    def build_legacy(self, result: Any, step: dict[str, Any]) -> str:
        """Legacy alias for :meth:`build_success`."""
        return self.build_success(result, step)


def _extract_content(step: dict[str, Any]) -> str:
    """Extrait le contenu du step (``new_content`` ou ``content``).

    Ordre de priorité :
    1. ``new_content`` (canonique)
    2. ``content`` (fallback LLM)
    3. ``text`` (fallback LLM)
    4. ``""`` (vide)
    """
    for key in _CONTENT_KEYS:
        value = step.get(key)
        if value:
            return str(value)
    return ""
