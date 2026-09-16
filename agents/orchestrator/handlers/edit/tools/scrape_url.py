# agents/orchestrator/handlers/edit/tools/scrape_url.py

"""
Handler pour scrape_url.
"""

from __future__ import annotations

import json
from typing import Any

from ..constants import (
    TIMELINE_SCRAPE_URL_TEMPLATE,
    URL_KEY,
)
from .base import BaseEditTool, ValidationError


class ScrapeUrlHandler(BaseEditTool):
    """Handler pour scrape_url."""

    @property
    def tool_name(self) -> str:
        return "scrape_url"

    def validate(
        self,
        step: dict[str, Any],
    ) -> ValidationError | None:
        url = step.get(URL_KEY, "")

        if not url:
            return ValidationError(
                f"Missing 'url' for {self.tool_name}",
            )

        return None

    def get_tool_args(
        self,
        step: dict[str, Any],
    ) -> dict[str, Any]:
        return {"url": step.get(URL_KEY, "")}

    def get_timeline_message(
        self,
        step: dict[str, Any],
    ) -> str:
        return TIMELINE_SCRAPE_URL_TEMPLATE.format(
            url=step.get(URL_KEY, ""),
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
                "url": step.get(URL_KEY, ""),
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
            "url": step.get(URL_KEY, ""),
        },
        ensure_ascii=False,
    )
