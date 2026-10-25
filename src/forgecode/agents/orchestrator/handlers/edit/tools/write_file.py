# agents/orchestrator/handlers/edit/tools/write_file.py

"""Handler pour write_file.

The handler is a pure translator between the plan step and the tool
arguments. The overwrite guard lives in the tool itself (it needs the
filesystem); the handler only exposes ``force_overwrite`` so the
planner can opt in explicitly.
"""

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

        ``force_overwrite`` defaults to ``False``: the tool will refuse
        to overwrite an existing file and the planner must opt in
        explicitly to a full rewrite.
        """
        return {
            "path": step.get(PATH_KEY, ""),
            "content": step.get(NEW_CONTENT_KEY, ""),
            "force_overwrite": bool(
                step.get(FORCE_OVERWRITE_KEY, False)
            ),
        }

    def get_timeline_message(self, step: dict[str, Any]) -> str:
        """Timeline entry for a ``write_file`` step."""
        return TIMELINE_WRITE_FILE_TEMPLATE.format(
            path=step.get(PATH_KEY, ""),
        )

    def build_success(
        self,
        result: Any,
        step: dict[str, Any],
    ) -> str:
        """JSON payload for a successful write.

        ``existed_before`` is read from the tool metadata; when absent
        (legacy tool or test), it defaults to ``False``.
        """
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

    def build_failure(
        self,
        result: Any,
        step: dict[str, Any],
    ) -> str:
        """JSON payload for a failed write (including the overwrite guard)."""
        return json.dumps(
            {
                "success": False,
                "error": getattr(result, "error", "Unknown error"),
                "path": step.get(PATH_KEY, ""),
            },
            ensure_ascii=False,
        )

    def build_legacy(
        self,
        result: Any,
        step: dict[str, Any],
    ) -> str:
        """Legacy alias for :meth:`build_success`."""
        return self.build_success(result, step)
