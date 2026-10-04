# agents/orchestrator/metadata.py

from __future__ import annotations

from typing import Any, Callable

EXPECTED_KEYS = {
    "timeline": list,
    "patches": list,
    "reviews": list,
    "patch_diff": str,
    "tools_used": list,
    "last_tool": (str, type(None)),

    # Execution / rollback
    "rollback": bool,
    "errors_detected": int,
    "debugger_fix_applied": bool,
    "retry_count": int,

    # Agent results
    "debug_result": object,
    "review_result": object,

    # Phase 5 — instrumentation agents (benchmark)
    "architect_used": bool,
    "analysis_used": bool,
    "architect_plan": object,
}

def new_meta() -> dict[str, Any]:
    return {
        "timeline": [],
        "patches": [],
        "reviews": [],
        "patch_diff": "",
        "tools_used": [],
        "last_tool": None,

        "rollback": False,
        "errors_detected": 0,
        "debugger_fix_applied": False,
        "retry_count": 0,

        "debug_result": None,
        "review_result": None,

        # Phase 5
        "architect_used": False,
        "analysis_used": False,
        "architect_plan": None,
    }

# ---------------------------------------------------------
# Stratégies de merge (une par sémantique)
# ---------------------------------------------------------

def _merge_bool_or(current: Any, incoming: Any) -> bool:
    """OR cumulatif : une fois True, ne repasse jamais à False."""
    return bool(current) or bool(incoming)


def _merge_int_sum(current: Any, incoming: Any) -> int:
    """Somme cumulative de compteurs."""
    return int(current) + int(incoming)


_MERGE_STRATEGIES: dict[str, Callable[[Any, Any], Any]] = {
    "rollback": _merge_bool_or,
    "debugger_fix_applied": _merge_bool_or,
    "errors_detected": _merge_int_sum,
    "retry_count": _merge_int_sum,
    # Phase 5
    "architect_used": _merge_bool_or,
    "analysis_used": _merge_bool_or,
}


# ---------------------------------------------------------
# Merge d'une clé unique
# ---------------------------------------------------------

def _merge_list(base: dict[str, Any], key: str, value: list[Any]) -> None:
    """Étend la liste existante (ou la crée si absente/mal typée)."""
    current = base.get(key)
    if not isinstance(current, list):
        base[key] = list(value)
    else:
        current.extend(value)


def _merge_scalar(base: dict[str, Any], key: str, value: Any) -> None:
    """Applique une stratégie dédiée si définie, sinon remplace."""
    strategy = _MERGE_STRATEGIES.get(key)
    if strategy is None:
        base[key] = value
        return
    base[key] = strategy(base.get(key), value)


def _merge_one(base: dict[str, Any], key: str, value: Any) -> None:
    """
    Fusionne une seule paire (key, value) dans base.

    Ignore les clés inconnues et les types invalides.
    """
    if key not in EXPECTED_KEYS:
        return

    expected_type = EXPECTED_KEYS[key]
    if not isinstance(value, expected_type):
        return

    if isinstance(value, list):
        _merge_list(base, key, value)
        return

    _merge_scalar(base, key, value)


# ---------------------------------------------------------
# API publique
# ---------------------------------------------------------

def merge_meta(
    base: dict[str, Any],
    extra: dict[str, Any],
) -> dict[str, Any]:
    """
    Fusionne les métadonnées de manière sécurisée.

    Règles :
    - les listes sont étendues ;
    - rollback est cumulatif (OR) ;
    - errors_detected est cumulatif (somme) ;
    - debugger_fix_applied est cumulatif (OR) ;
    - retry_count est cumulatif (somme) ;
    - les autres scalaires sont remplacés ;
    - les clés inconnues sont ignorées ;
    - les valeurs de mauvais type sont ignorées.
    """
    for key, value in extra.items():
        _merge_one(base, key, value)

    return base
