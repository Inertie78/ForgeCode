# agents/orchestrator/executor/review/errors.py

"""
Messages d'erreur standardisés du module review.
"""

from __future__ import annotations


ERROR_ORCH_UNAVAILABLE: str = "Orchestrator is unavailable"
ERROR_REVIEWER_UNAVAILABLE: str = "ReviewerAgent is unavailable"


__all__ = [
    "ERROR_ORCH_UNAVAILABLE",
    "ERROR_REVIEWER_UNAVAILABLE",
]
