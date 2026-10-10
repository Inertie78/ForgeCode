# agents/specialized/reviewer/models.py

from __future__ import annotations

from typing import Any, Dict, List, Union


def _approve_from_score(data: dict[str, Any]) -> bool:
    """Détermine l'approbation à partir du score (>= 80)."""
    score = data.get("score", 0)
    try:
        return float(score) >= 80
    except (TypeError, ValueError):
        return False


def _approve_from_verdict(data: dict[str, Any]) -> bool:
    """Détermine l'approbation à partir du verdict."""
    verdict = str(data.get("verdict", "")).strip().lower()
    return verdict == "accept"


def _resolve_approve(data: dict[str, Any]) -> bool:
    """
    Détermine le booléen 'approve' à partir des champs disponibles.
    """
    approve = data.get("approve")

    if isinstance(approve, bool):
        return approve

    if "score" in data:
        return _approve_from_score(data)

    if "verdict" in data:
        return _approve_from_verdict(data)

    return False


def _normalize_issues(issues: Any, data: dict[str, Any]) -> list[str]:
    """
    Normalise le champ 'issues' en liste de strings non-vides.
    """
    if isinstance(issues, list):
        return [str(i).strip() for i in issues if i and str(i).strip()]

    if isinstance(issues, str) and issues.strip():
        return [issues.strip()]

    # Fallback : chercher "error" ou "message"
    error = data.get("error")
    if isinstance(error, str) and error.strip():
        return [error.strip()]

    if "message" in data:
        return [str(data["message"])]

    return ["ReviewerAgent returned no issues."]


def _invalid(non_object: bool = False) -> dict[str, Any]:
    """Résultat par défaut pour une entrée invalide."""
    if non_object:
        return {
            "approve": False,
            "issues": ["ReviewerAgent returned non-object JSON."],
        }
    return {
        "approve": False,
        "issues": ["ReviewerAgent returned empty list."],
    }


def validate_review(
    data: Union[Dict[str, Any], List, Any],
) -> Dict[str, Any]:
    """
    Valide et corrige le schéma du ReviewerAgent.
    Tolère plus de formats pour éviter les faux rejets.
    """
    # Cas non-dict
    if not isinstance(data, dict):
        if isinstance(data, list):
            issues = [str(i) for i in data if i]
            if issues:
                return {"approve": False, "issues": issues}
            return _invalid(non_object=False)
        return _invalid(non_object=True)

    # Cas dict
    approve = _resolve_approve(data)
    issues = _normalize_issues(data.get("issues"), data)

    result: Dict[str, Any] = {"approve": approve, "issues": issues}

    # Préserver les clés additionnelles produites par le quality gate
    # (sinon elles sont jetées silencieusement)
    for key in ("quality_warnings", "quality_gate", "score", "verdict"):
        if key in data:
            result[key] = data[key]

    return result
