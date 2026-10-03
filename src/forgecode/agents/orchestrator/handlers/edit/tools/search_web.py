# agents/orchestrator/handlers/edit/tools/search_web.py

"""
Handler pour search_web.
"""

from __future__ import annotations

import json
from typing import Any

from ..constants import (
    QUERY_KEY,
    TIMELINE_SEARCH_WEB_TEMPLATE,
)
from .base import BaseEditTool, ValidationError


class SearchWebHandler(BaseEditTool):
    """Handler pour search_web."""

    @property
    def tool_name(self) -> str:
        return "search_web"

    def validate(
        self,
        step: dict[str, Any],
    ) -> ValidationError | None:
        query = step.get(QUERY_KEY, "")

        if not query:
            return ValidationError(
                f"Missing 'query' for {self.tool_name}",
            )

        return None

    def get_tool_args(
        self,
        step: dict[str, Any],
    ) -> dict[str, Any]:
        return {"query": step.get(QUERY_KEY, "")}

    def get_timeline_message(
        self,
        step: dict[str, Any],
    ) -> str:
        return TIMELINE_SEARCH_WEB_TEMPLATE.format(
            query=step.get(QUERY_KEY, ""),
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
                "query": step.get(QUERY_KEY, ""),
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
            "query": step.get(QUERY_KEY, ""),
        },
        ensure_ascii=False,
    )
