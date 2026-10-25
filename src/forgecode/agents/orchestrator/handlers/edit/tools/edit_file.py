# agents/orchestrator/handlers/edit/tools/edit_file.py

"""Handler pour edit_file.

Mirror of :class:`WriteFileHandler` for the anchored search/replace
tool. The handler is a pure translator: it validates the presence of
``path`` and ``old_string``, forwards all four arguments, and formats
the result. The anchor check itself happens in the tool.
"""

from __future__ import annotations

import json
from typing import Any

from ..constants import (
    NEW_STRING_KEY,
    OLD_STRING_KEY,
    PATH_KEY,
    REPLACE_ALL_KEY,
    TIMELINE_EDIT_FILE_TEMPLATE,
)
from .base import BaseEditTool, ValidationError


class EditFileHandler(BaseEditTool):
    """Handler pour edit_file."""

    @property
    def tool_name(self) -> str:
        """Tool name as exposed to the planner."""
        return "edit_file"

    def validate(self, step: dict[str, Any]) -> ValidationError | None:
        """Require both ``path`` and a non-empty ``old_string``."""
        if not step.get(PATH_KEY, ""):
            return ValidationError(
                f"Missing 'path' for {self.tool_name}"
            )
        if not step.get(OLD_STRING_KEY, ""):
            return ValidationError(
                f"Missing 'old_string' for {self.tool_name}"
            )
        return None

    def get_tool_args(self, step: dict[str, Any]) -> dict[str, Any]:
        """Map the plan step to ``EditFileTool`` arguments."""
        return {
            "path": step.get(PATH_KEY, ""),
            "old_string": step.get(OLD_STRING_KEY, ""),
            "new_string": step.get(NEW_STRING_KEY, ""),
            "replace_all": bool(step.get(REPLACE_ALL_KEY, False)),
        }

    def get_timeline_message(self, step: dict[str, Any]) -> str:
        """Timeline entry for an ``edit_file`` step."""
        return TIMELINE_EDIT_FILE_TEMPLATE.format(
            path=step.get(PATH_KEY, ""),
        )

    def build_success(self, result: Any, step: dict[str, Any]) -> str:
        """JSON payload for a successful edit (includes ``replaced``)."""
        metadata = getattr(result, "metadata", None) or {}
        return json.dumps(
            {
                "success": True,
                "message": f"File edited: {step.get(PATH_KEY, '')}",
                "path": step.get(PATH_KEY, ""),
                "replaced": metadata.get("replaced", 0),
            },
            ensure_ascii=False,
        )

    def build_failure(self, result: Any, step: dict[str, Any]) -> str:
        """JSON payload for a failed edit (anchor mismatch, ambiguity, I/O)."""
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
