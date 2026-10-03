# agents/orchestrator/handlers/edit/tools/delete_file.py

"""
Handler pour delete_file.
"""

from __future__ import annotations

import json
from typing import Any

from ..constants import (
    PATH_KEY,
    TIMELINE_DELETE_FILE_TEMPLATE,
)
from .base import BaseEditTool, ValidationError


class DeleteFileHandler(BaseEditTool):
    """Handler pour delete_file."""

    @property
    def tool_name(self) -> str:
        return "delete_file"

    def validate(
        self,
        step: dict[str, Any],
    ) -> ValidationError | None:
        path = step.get(PATH_KEY, "")

        if not path:
            return ValidationError(
                f"Missing 'path' for {self.tool_name}",
            )

        return None

    def get_tool_args(
        self,
        step: dict[str, Any],
    ) -> dict[str, Any]:
        return {"path": step.get(PATH_KEY, "")}

    def get_timeline_message(
        self,
        step: dict[str, Any],
    ) -> str:
        return TIMELINE_DELETE_FILE_TEMPLATE.format(
            path=step.get(PATH_KEY, ""),
        )

    def build_success(
        self,
        result: Any,
        step: dict[str, Any],
    ) -> str:
        path = step.get(PATH_KEY, "")
        return json.dumps(
            {
                "success": True,
                "message": f"File deleted: {path}",
                "path": path,
            },
            ensure_ascii=False,
        )

    def build_failure(
        self,
        result: Any,
        step: dict[str, Any],
    ) -> str:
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
        path = step.get(PATH_KEY, "")
        return json.dumps(
            {
                "success": True,
                "message": f"File deleted: {path}",
                "path": path,
            },
            ensure_ascii=False,
        )
