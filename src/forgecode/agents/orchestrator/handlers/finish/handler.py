# agents/orchestrator/handlers/finish/handler.py

"""..."""

from __future__ import annotations

from typing import Any


# ---------------------------------------------------------------------------
# CONSTANTS
# ---------------------------------------------------------------------------

# NOTE: intentionally empty. The user-facing message ("Done.") used to
# live here, but it was always overwritten by the structured summary in
# --auto mode, and in normal mode it produced a meaningless "Done." in
# the chat. The finish handler now returns "" when the step provides no
# explicit output, and the chat mode is responsible for displaying the
# structured summary (or a fallback like "Plan terminé.").
DEFAULT_OUTPUT: str = ""

OUTPUT_KEY: str = "output"

META_TIMELINE_KEY: str = "timeline"

TIMELINE_FINISH: str = "[Finish] Plan finished"


# ---------------------------------------------------------------------------
# HANDLER
# ---------------------------------------------------------------------------

async def handle_finish(
    orch: Any,
    ctx: Any,
    step: dict[str, Any],
    meta: dict[str, Any],
) -> str:
    """Handler FINISH.

    Returns the end-of-plan message.

    If the step provides an explicit ``output``, it is returned as-is.
    Otherwise, an empty string is returned: the chat mode is expected
    to build a structured summary from the events.
    """
    explicit = step.get(OUTPUT_KEY)
    output: str = explicit if isinstance(explicit, str) else DEFAULT_OUTPUT

    meta.setdefault(META_TIMELINE_KEY, []).append(
        TIMELINE_FINISH
    )

    return output
