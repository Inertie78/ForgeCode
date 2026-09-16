# agents/orchestrator/handlers/analysis/errors.py

"""
Messages d'erreur standardisés du handler ANALYSIS.
"""

from __future__ import annotations


# ---------------------------------------------------------------------------
# ORCHESTRATOR
# ---------------------------------------------------------------------------

ERROR_ORCHESTRATOR_UNAVAILABLE: str = (
    "Orchestrator is unavailable"
)

ERROR_CONTEXT_UNAVAILABLE: str = (
    "AgentContext is unavailable"
)


# ---------------------------------------------------------------------------
# STEP
# ---------------------------------------------------------------------------

ERROR_STEP_NOT_DICT: str = (
    "Analysis step must be a dict"
)

ERROR_WRONG_STEP_TYPE: str = (
    "handle_analysis received step type={step_type!r}"
)


# ---------------------------------------------------------------------------
# AGENT
# ---------------------------------------------------------------------------

ERROR_AGENT_UNAVAILABLE: str = (
    "AnalysisAgent is unavailable. "
    "PlannerAgent and ArchitectAgent are forbidden "
    "as fallbacks for an analysis step."
)


# ---------------------------------------------------------------------------
# CONTRACT
# ---------------------------------------------------------------------------

ERROR_AGENT_RETURNED_PLAN: str = (
    "AnalysisAgent returned a plan. "
    "A plan must never be generated "
    "during an analysis step."
)

ERROR_INVALID_CONTRACT: str = (
    "AnalysisAgent returned an invalid "
    "analysis contract. Expected exactly "
    "{'analysis': '...'}."
)

ERROR_NON_STRING_ANALYSIS: str = (
    "AnalysisAgent returned a non-string "
    "'analysis' field."
)

ERROR_INVALID_RESULT: str = (
    "AnalysisAgent returned an invalid result. "
    "Expected a dict containing only 'analysis'."
)
