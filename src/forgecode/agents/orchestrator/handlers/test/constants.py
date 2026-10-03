# agents/orchestrator/handlers/test/constants.py

"""
Constantes partagées pour le handler TEST.
"""

from __future__ import annotations


# ---------------------------------------------------------------------------
# TOOL
# ---------------------------------------------------------------------------

DEFAULT_TOOL_NAME: str = "run_tests"


# ---------------------------------------------------------------------------
# ARGS KEYS (extraits du step directement)
# ---------------------------------------------------------------------------

DIRECT_ARG_KEYS: tuple[str, ...] = (
    "path",
    "timeout",
    "max_output",
)


# ---------------------------------------------------------------------------
# META
# ---------------------------------------------------------------------------

META_TIMELINE_KEY: str = "timeline"
META_TEST_RESULT_KEY: str = "test_result"


# ---------------------------------------------------------------------------
# CTX
# ---------------------------------------------------------------------------

CTX_TEST_OUTPUT_KEY: str = "test_output"
CTX_LAST_ERROR_KEY: str = "last_error"


# ---------------------------------------------------------------------------
# TIMELINE MESSAGES
# ---------------------------------------------------------------------------

TIMELINE_ORCH_UNAVAILABLE: str = (
    "[Test] Orchestrator unavailable"
)

TIMELINE_TOOLS_UNAVAILABLE: str = (
    "[Test] Tools unavailable"
)

TIMELINE_TOOL_UNAVAILABLE_TEMPLATE: str = (
    "[Test] Tool unavailable: {tool_name}"
)

TIMELINE_TOOL_EXECUTED: str = (
    "[Test] Test tool executed"
)
