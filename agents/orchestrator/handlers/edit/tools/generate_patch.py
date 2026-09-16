# agents/orchestrator/handlers/edit/tools/generate_patch.py

"""
Handler pour generate_patch_from_instructions.
"""

from __future__ import annotations

import json
from typing import Any

from ..constants import (
    INSTRUCTIONS_KEY,
    PATH_KEY,
    TIMELINE_PATCH_GEN_TEMPLATE,
)
from .base import BaseEditTool, ValidationError


class GeneratePatchHandler(BaseEditTool):
    """Handler pour generate_patch_from_instructions."""

    @property
    def tool_name(self) -> str:
        return "generate_patch_from_instructions"

    def validate(
        self,
        step: dict[str, Any],
    ) -> ValidationError | None:
        path = step.get(PATH_KEY, "")

        if not path:
            return ValidationError(
                f"Missing 'path' for {self.tool_name}",
            )

        instructions = step.get(INSTRUCTIONS_KEY, "")

        if not instructions:
            return ValidationError(
                f"Missing 'instructions' for {self.tool_name}",
            )

        return None

    def get_tool_args(
        self,
        step: dict[str, Any],
    ) -> dict[str, Any]:
        return {
            "path": step.get(PATH_KEY, ""),
            "instructions": step.get(INSTRUCTIONS_KEY, ""),
        }

    def get_timeline_message(
        self,
        step: dict[str, Any],
    ) -> str:
        return TIMELINE_PATCH_GEN_TEMPLATE.format(
            path=step.get(PATH_KEY, ""),
        )

    def build_success(
        self,
        result: Any,
        step: dict[str, Any],
    ) -> str:
        return _build_patch_response(result, step)

    def build_legacy(
        self,
        result: Any,
        step: dict[str, Any],
    ) -> str:
        return _build_patch_response(result, step)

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


def _build_patch_response(
    result: Any,
    step: dict[str, Any],
) -> str:
    output = (
        result.output
        if hasattr(result, "output")
        else result
    )

    return json.dumps(
        {
            "success": True,
            "patch": output,
            "path": step.get(PATH_KEY, ""),
            "instructions": step.get(INSTRUCTIONS_KEY, ""),
        },
        ensure_ascii=False,
    )
