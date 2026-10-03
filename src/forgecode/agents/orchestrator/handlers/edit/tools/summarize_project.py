# agents/orchestrator/handlers/edit/tools/summarize_project.py

"""
Handler pour summarize_project.
"""

from __future__ import annotations

import json
from typing import Any

from ..constants import (
    PATH_KEY,
    TIMELINE_SUMMARIZE_TEMPLATE,
)
from .base import BaseEditTool, ValidationError


class SummarizeProjectHandler(BaseEditTool):
    """Handler pour summarize_project."""

    @property
    def tool_name(self) -> str:
        return "summarize_project"

    def validate(
        self,
        step: dict[str, Any],
    ) -> ValidationError | None:
        return None  # path optionnel (default ".")

    def get_tool_args(
        self,
        step: dict[str, Any],
    ) -> dict[str, Any]:
        return {"path": step.get(PATH_KEY, ".")}

    def get_timeline_message(
        self,
        step: dict[str, Any],
    ) -> str:
        return TIMELINE_SUMMARIZE_TEMPLATE.format(
            path=step.get(PATH_KEY, "."),
        )

    def build_success(
        self,
        result: Any,
        step: dict[str, Any],
    ) -> str:
        return _build_output_response(result, step)

    def build_legacy(
        self,
        result: Any,
        step: dict[str, Any],
    ) -> str:
        return _build_output_response(result, step)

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


def _build_output_response(
    result: Any,
    step: dict[str, Any],
) -> str:
    """Formate une réponse avec output."""
    output = (
        result.output
        if hasattr(result, "output")
        else result
    )

    return json.dumps(
        {
            "success": True,
            "output": output,
            "path": step.get(PATH_KEY, "."),
        },
        ensure_ascii=False,
    )
