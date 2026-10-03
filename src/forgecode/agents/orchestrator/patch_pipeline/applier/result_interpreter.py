# agents/orchestrator/patch_pipeline/applier/result_interpreter.py

from __future__ import annotations

from typing import Any


def _interpret_bool(result: bool) -> str | None:
    """Retourne un message d'erreur si False, None sinon."""
    if not result:
        return "Patch application returned False"
    return None


def _interpret_object(result: Any) -> str | None:
    """Interprète un objet avec attribut .success."""
    if not getattr(result, "success", False):
        error = getattr(result, "error", None)
        if not error:
            output = getattr(result, "output", None)
            if isinstance(output, dict) and output.get("stderr"):
                error = output.get("stderr")
        return str(error) if error else "Unknown patch application error"
    return None


def _interpret_dict(result: dict[str, Any]) -> str | None:
    """Interprète un dict avec clé 'success'."""
    if result.get("success") is False:
        error = result.get("error")
        if not error:
            output = result.get("output") or {}
            if isinstance(output, dict):
                error = output.get("stderr")
        return str(error) if error else "Unknown error"
    return None


def interpret_apply_result(result: Any) -> str | None:
    """
    Interprète le résultat d'un apply_tool.run().

    Retourne None si succès, un message d'erreur sinon.
    """
    if isinstance(result, bool):
        return _interpret_bool(result)

    if hasattr(result, "success"):
        return _interpret_object(result)

    if isinstance(result, dict):
        return _interpret_dict(result)

    if result is None:
        # apply_patch peut retourner None → considéré comme succès
        return None

    return f"Invalid apply_patch tool result: {type(result).__name__}"
