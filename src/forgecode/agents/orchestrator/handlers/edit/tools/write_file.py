# agents/orchestrator/handlers/edit/tools/write_file.py

"""
Handler pour write_file.
"""

from __future__ import annotations

import json
from typing import Any

from ..constants import (
    NEW_CONTENT_KEY,
    PATH_KEY,
    TIMELINE_WRITE_FILE_TEMPLATE,
)
from .base import BaseEditTool, ValidationError


class WriteFileHandler(BaseEditTool):
    """Handler pour write_file."""

    @property
    def tool_name(self) -> str:
        return "write_file"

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
        return {
            "path": step.get(PATH_KEY, ""),
            "content": step.get(NEW_CONTENT_KEY, ""),
        }

    def get_timeline_message(
        self,
        step: dict[str, Any],
    ) -> str:
        return TIMELINE_WRITE_FILE_TEMPLATE.format(
            path=step.get(PATH_KEY, ""),
        )

    def build_success(
        self,
        result: Any,
        step: dict[str, Any],
    ) -> str:
        path = step.get(PATH_KEY, "")

        # Le tool write_file expose existed_before dans son metadata.
        # S'il est absent (ancien tool ou test), on considère False
        # (comportement historique : auto-approve).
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
