# chat/core/chat_modes.py

"""Chat modes (auto + normal) for ForgeCode.

This module is a thin re-export layer. The actual implementation
lives in the ``chat_modes_pkg`` package::

    - ``_summary_extraction`` : extract metadata from bus events
    - ``_summary_builder``    : build the structured summary
    - ``_legacy_extraction``  : extract legacy [Timeline]/[Tools Used]
    - ``_auto_mode``          : ``handle_auto_mode``
    - ``_normal_mode``        : ``handle_normal_mode``

Public API:
    - ``handle_auto_mode``  : run the orchestrator, update UI, summary
    - ``handle_normal_mode`` : simple streaming chat (no plan)
"""

from __future__ import annotations

from .chat_modes_pkg import (
    count_steps,
    extract_failure_details,
    extract_files_from_events,
    extract_review_verdict,
    extract_tools_from_events,
    get_plan_events,
    handle_auto_mode,
    handle_normal_mode,
    summarize_plan_result,
)

__all__ = [
    "count_steps",
    "extract_failure_details",
    "extract_files_from_events",
    "extract_review_verdict",
    "extract_tools_from_events",
    "get_plan_events",
    "handle_auto_mode",
    "handle_normal_mode",
    "summarize_plan_result",
]
