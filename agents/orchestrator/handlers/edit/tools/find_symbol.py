# agents/orchestrator/handlers/edit/tools/find_symbol.py

"""
Handler pour find_symbol.
"""

from __future__ import annotations

import json
from typing import Any

from ..constants import (
    PATH_KEY,
    SYMBOL_KEY,
    TIMELINE_FIND_SYMBOL_TEMPLATE,
)
from .base import BaseEditTool, ValidationError


class FindSymbolHandler(BaseEditTool):
    """Handler pour find_symbol."""

    @property
    def tool_name(self) -> str:
        return "find_symbol"

    def validate(
        self,
        step: dict[str, Any],
    ) -> ValidationError | None:
        symbol = step.get(SYMBOL_KEY, "")

        if not symbol:
            return ValidationError(
                f"Missing 'symbol' for {self.tool_name}",
            )

        return None

    def get_tool_args(
        self,
        step: dict[str, Any],
    ) -> dict[str, Any]:
        return {
            "path": step.get(PATH_KEY, "."),
            "symbol": step.get(SYMBOL_KEY, ""),
        }

    def get_timeline_message(
        self,
        step: dict[str, Any],
    ) -> str:
        return TIMELINE_FIND_SYMBOL_TEMPLATE.format(
            symbol=step.get(SYMBOL_KEY, ""),
            path=step.get(PATH_KEY, "."),
        )

    def build_success(
        self,
        result: Any,
        step: dict[str, Any],
    ) -> str:
        return _build_symbol_response(result, step)

    def build_legacy(
        self,
        result: Any,
        step: dict[str, Any],
    ) -> str:
        return _build_symbol_response(result, step)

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
                "symbol": step.get(SYMBOL_KEY, ""),
            },
            ensure_ascii=False,
        )


def _build_symbol_response(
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
            "symbol": step.get(SYMBOL_KEY, ""),
        },
        ensure_ascii=False,
    )
