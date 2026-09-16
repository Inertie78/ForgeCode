# agents/orchestrator/handlers/analysis/constants.py

"""
Constantes partagées pour le handler ANALYSIS.
"""

from __future__ import annotations


# ---------------------------------------------------------------------------
# STEP
# ---------------------------------------------------------------------------

EXPECTED_STEP_TYPE: str = "analysis"

ANALYSIS_KEY: str = "analysis"
CONTENT_KEY: str = "content"

# Clés interdites dans le retour (ce sont des plans)
FORBIDDEN_RESULT_KEYS: tuple[str, ...] = (
    "steps",
    "goal",
)


# ---------------------------------------------------------------------------
# AGENT
# ---------------------------------------------------------------------------

AGENT_NAME: str = "analysis"

FACTORY_METHOD: str = "create_analysis"


# ---------------------------------------------------------------------------
# META
# ---------------------------------------------------------------------------

META_TIMELINE_KEY: str = "timeline"
META_ANALYSIS_STEP_KEY: str = "analysis_step"
META_ANALYSIS_INPUT_KEY: str = "analysis_input"
META_LAST_INPUT_KEY: str = "last_analysis_input"


# ---------------------------------------------------------------------------
# TIMELINE MESSAGES
# ---------------------------------------------------------------------------

TIMELINE_AGENT_EXECUTED: str = (
    "[Analysis] AnalysisAgent executed"
)
