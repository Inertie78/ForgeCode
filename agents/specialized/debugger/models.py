# agents/specialized/debugger/models.py

from __future__ import annotations

from typing import Any


def invalid_result(
    reason: str,
    raw_output: str | None = None,
) -> dict[str, Any]:
    """
    Construit un résultat d'échec uniforme du DebuggerAgent.
    """
    result: dict[str, Any] = {
        "valid": False,
        "fix_required": True,
        "fix_applied": False,
        "suggested_fix": "",
        "error": reason,
    }

    if raw_output:
        result["raw_output"] = raw_output[:4000]

    return result


def valid_no_fix_result() -> dict[str, Any]:
    """Résultat quand rien n'est à faire (pas d'erreur détectée)."""
    return {
        "valid": True,
        "fix_required": False,
        "fix_applied": False,
        "suggested_fix": "",
        "error": None,
    }


def _check_bool_field(
    data: dict[str, Any],
    field: str,
    required: bool = True,
) -> tuple[bool, Any]:
    """
    Vérifie qu'un champ booléen est bien un bool.

    Retourne (is_valid, value).
    """
    value = data.get(field)
    if value is None and not required:
        return True, False
    if not isinstance(value, bool):
        return False, value
    return True, value


def validate_debugger_output(data: Any) -> dict[str, Any]:
    """
    Valide strictement la sortie du DebuggerAgent.
    """
    if not isinstance(data, dict):
        return invalid_result(
            "DebuggerAgent returned a non-object JSON value."
        )

    # fix_required : obligatoire, booléen
    ok, fix_required = _check_bool_field(data, "fix_required")
    if not ok:
        return invalid_result(
            "DebuggerAgent field 'fix_required' must be a boolean."
        )

    # suggested_fix : optionnel, str
    suggested_fix = data.get("suggested_fix", "")
    if suggested_fix is None:
        suggested_fix = ""
    if not isinstance(suggested_fix, str):
        return invalid_result(
            "DebuggerAgent field 'suggested_fix' must be a string."
        )

    # fix_applied : optionnel, bool (défaut False)
    ok, fix_applied = _check_bool_field(data, "fix_applied", required=False)
    if not ok:
        return invalid_result(
            "DebuggerAgent field 'fix_applied' must be a boolean."
        )

    return {
        "valid": True,
        "fix_required": fix_required,
        "fix_applied": fix_applied,
        "suggested_fix": suggested_fix,
        "error": None,
    }
