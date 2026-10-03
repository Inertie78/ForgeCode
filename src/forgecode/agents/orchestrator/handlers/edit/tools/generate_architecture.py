# agents/orchestrator/handlers/edit/tools/generate_architecture.py

"""
Handler pour generate_architecture.
"""

from __future__ import annotations

import json
from typing import Any

from ..constants import (
    PATH_KEY,
    TIMELINE_GEN_ARCH_TEMPLATE,
)
from .base import BaseEditTool, ValidationError


class GenerateArchitectureHandler(BaseEditTool):
    """Handler pour generate_architecture."""

    @property
    def tool_name(self) -> str:
        return "generate_architecture"

    def validate(
        self,
        step: dict[str, Any],
    ) -> ValidationError | None:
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
        return TIMELINE_GEN_ARCH_TEMPLATE.format(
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
