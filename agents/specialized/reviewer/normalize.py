# agents/specialized/reviewer/normalize.py

from typing import Dict, Any

def normalize_review(data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Normalise la sortie du reviewer strict :
    - support score/verdict
    - fallback approve/issues
    - compatibilité pipeline autonome
    """

    if not isinstance(data, dict):
        return {
            "score": 0,
            "verdict": "reject",
            "issues": ["Invalid JSON structure."],
            "approve": False
        }

    # Format moderne : score + verdict
    if "score" in data and "verdict" in data:
        score = data.get("score", 0)
        verdict = data.get("verdict", "reject")
        issues = data.get("issues", [])
        if not isinstance(issues, list):
            issues = ["Invalid 'issues' field."]

        approve = verdict == "accept"

        return {
            "score": score,
            "verdict": verdict,
            "issues": issues,
            "approve": approve
        }

    # Fallback ancien format
    approve = data.get("approve", False)
    issues = data.get("issues", [])
    if not isinstance(issues, list):
        issues = ["Invalid 'issues' field."]

    score = 90 if approve else 0
    verdict = "accept" if approve else "reject"

    return {
        "score": score,
        "verdict": verdict,
        "issues": issues,
        "approve": approve
    }
