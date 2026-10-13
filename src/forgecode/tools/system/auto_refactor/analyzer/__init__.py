# tools/system/auto_refactor/analyzer/__init__.py

"""
Analyse AST pour détecter les fonctions complexes splitables.

Package découpé en sous-modules :
    - constants  : seuils (ranks, guards, régions)
    - models     : FunctionContext, Guard, Region, FunctionPattern
    - complexity : _rank_from_complexity, _count_complexity
    - context    : _detect_context, _decorator_name
    - guards     : _is_guard, _detect_guard_block, ...
    - regions    : _detect_regions, _extract_*, _is_self_contained, ...
    - detection  : analyze_function, detect_complex_functions, normalize_ast

L'API publique reste identique à l'ancien module analyzer.py.
_count_complexity est réexporté pour compat test_analyzer.py.
"""

from __future__ import annotations

from .complexity import _count_complexity
from .detection import (
    analyze_function,
    detect_complex_functions,
    normalize_ast,
)
from .models import (
    FunctionContext,
    FunctionPattern,
    Guard,
    Region,
)

__all__ = [
    "FunctionContext",
    "FunctionPattern",
    "Guard",
    "Region",
    "detect_complex_functions",
    "analyze_function",
    "normalize_ast",
    # Réexport pour compat test_analyzer.py (import de privé)
    "_count_complexity",
]
