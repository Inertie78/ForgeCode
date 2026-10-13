# tools/system/auto_refactor/analyzer/constants.py

"""Seuils et constantes de l'analyse."""

from __future__ import annotations

# Seuils radon (cyclomatic complexity → rank)
_RANK_THRESHOLDS: dict[str, int] = {
    "A": 5,
    "B": 10,
    "C": 20,
    "D": 30,
    "E": 40,
    "F": 10**9,
}

# Nombre minimal de guards consécutifs pour considérer un split
_MIN_GUARDS = 2

# Nombre minimal de statements dans la phase 2 (corps).
_MIN_PHASE2_STATEMENTS = 3

# Seuils pattern "régions" (fallback #29-bis)
_MIN_REGIONS = 2
_MIN_TOTAL_GUARDS_REGIONS = 3
_MAX_GUARDS_PER_REGION = 2
