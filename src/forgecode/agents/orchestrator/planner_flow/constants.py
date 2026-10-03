# agents/orchestrator/planner_flow/constants.py

"""Constantes partagées du package planner_flow."""

from __future__ import annotations

MAX_ITERATIONS = 3

# Mots-clés déclenchant un traitement AST
AST_OPERATIONS = (
    "rename",
    "refactor",
    "delete function",
    "remove function",
    "insert code",
    "replace body",
    "change return",
)

__all__ = ["MAX_ITERATIONS", "AST_OPERATIONS"]
