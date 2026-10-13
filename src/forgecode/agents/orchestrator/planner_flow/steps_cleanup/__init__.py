# agents/orchestrator/planner_flow/steps_cleanup/__init__.py

"""
Nettoyage et normalisation des steps d'un plan.

Package découpé en sous-modules :
    - tools        : déduplication des tools idempotents
    - tests_norm   : normalisation run_command → run_tests
    - extraction   : extraction de source/target depuis un texte
    - extract_fix  : correction des steps mal routés (extract/auto_refactor)

L'API publique reste identique à l'ancien module steps_cleanup.py.
is_wrong_auto_refactor_step est réexporté (import local dans les tests).
"""

from __future__ import annotations

from .extract_fix import (
    clean_wrong_extract_steps,
    fix_wrong_extract_step,
    has_extraction_intent,
    is_wrong_auto_refactor_step,
    is_wrong_extract_step,
)
from .normalization import normalize_test_step, normalize_test_steps
from .tools import deduplicate_file_actions

__all__ = [
    "deduplicate_file_actions",
    "normalize_test_step",
    "normalize_test_steps",
    "clean_wrong_extract_steps",
    "is_wrong_extract_step",
    "fix_wrong_extract_step",
    "has_extraction_intent",
    "is_wrong_auto_refactor_step",
]
