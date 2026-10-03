# agents/orchestrator/handlers/finish/handler.py

"""
Handler FINISH.

Responsabilité unique : terminer le plan et retourner le message.
"""

from __future__ import annotations

from typing import Any


# ---------------------------------------------------------------------------
# CONSTANTS
# ---------------------------------------------------------------------------

DEFAULT_OUTPUT: str = "Done."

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
    """
    Handler FINISH.

    Retourne le message de fin de plan.
    """
    output = step.get(OUTPUT_KEY, DEFAULT_OUTPUT)

    meta.setdefault(META_TIMELINE_KEY, []).append(
        TIMELINE_FINISH
    )

    return output
