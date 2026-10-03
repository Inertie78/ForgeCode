# agents/orchestrator/handlers/edit/tools/create_directory.py

"""
Handler pour create_directory.
"""

from __future__ import annotations

import json
from typing import Any

from ..constants import (
    PATH_KEY,
    TIMELINE_CREATE_DIR_TEMPLATE,
)
from .base import BaseEditTool, ValidationError


class CreateDirectoryHandler(BaseEditTool):
    """Handler pour create_directory."""

    @property
    def tool_name(self) -> str:
        return "create_directory"

    def validate(
        self,
        step: dict[str, Any],
    ) -> ValidationError | None:
        path = step.get(PATH_KEY, ".")

        if not path:
            return ValidationError(
                f"Missing 'path' for {self.tool_name}",
            )

        return None

    def get_tool_args(
        self,
        step: dict[str, Any],
    ) -> dict[str, Any]:
        return {"path": step.get(PATH_KEY, ".")}

    def get_timeline_message(
        self,
        step: dict[str, Any],
    ) -> str:
        return TIMELINE_CREATE_DIR_TEMPLATE.format(
            path=step.get(PATH_KEY, "."),
        )

    def build_success(
        self,
        result: Any,
        step: dict[str, Any],
    ) -> str:
        path = step.get(PATH_KEY, ".")
        return json.dumps(
            {
                "success": True,
                "message": f"Directory created: {path}",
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
                "path": step.get(PATH_KEY, "."),
            },
            ensure_ascii=False,
        )

    def build_legacy(
        self,
        result: Any,
        step: dict[str, Any],
    ) -> str:
        path = step.get(PATH_KEY, ".")
        return json.dumps(
            {
                "success": True,
                "message": f"Directory created: {path}",
                "path": path,
            },
            ensure_ascii=False,
        )
