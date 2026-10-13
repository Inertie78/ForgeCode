# benchmarks/agentic/scorer/constants.py

"""Constantes du scorer agentique."""

from __future__ import annotations

import re

DEFAULT_THRESHOLD = 0.7

# Poids du score_final — VERSION SANS quality
WEIGHT_SANDBOX        = 0.40
WEIGHT_EXTERNAL_TESTS = 0.40
WEIGHT_TESTS_COUNT    = 0.10
WEIGHT_NAMING         = 0.05
WEIGHT_TYPES          = 0.05

# Poids du score_final — VERSION AVEC quality
WEIGHT_QUALITY          = 0.25
WEIGHT_SANDBOX_Q        = 0.30
WEIGHT_EXTERNAL_TESTS_Q = 0.30
WEIGHT_TESTS_COUNT_Q    = 0.05
WEIGHT_NAMING_Q         = 0.05
WEIGHT_TYPES_Q          = 0.05

# Alerte de régression
QUALITY_REGRESSION_THRESHOLD = 0.5

# Score plafond si aucun test externe
FALLBACK_NO_EXTERNAL_TESTS_MAX = 0.3

# Noms d'étapes canoniques
STEP_CODER = "coder"
STEP_DEBUGGER = "debugger"

# Regex minimalistes
_TYPE_HINT_RE = re.compile(r"def\s+\w+\s*\([^)]*:\s*\w+")
_DOCSTRING_RE = re.compile(r'""".+?"""', re.DOTALL)
_CLASS_NAME_RE_TEMPLATE = r"\bclass\s+{name}\b"
