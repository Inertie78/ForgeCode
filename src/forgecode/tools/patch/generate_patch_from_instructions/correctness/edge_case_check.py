# tools/patch/generate_patch_from_instructions/correctness/edge_case_check.py

from __future__ import annotations

from forgecode.core.logger import LoggerManager

logger = LoggerManager.get_logger(__name__)

# Indicateurs simples de gestion d'edge cases
_NEGATIVE_GUARDS = ("if n < 0", "if value < 0")
_RAISES = ("raise ValueError", "raise TypeError")
_TYPE_CHECKS = ("isinstance", "int")


def _has_negative_guard(code: str) -> bool:
    return any(indicator in code for indicator in _NEGATIVE_GUARDS)


def _has_raise(code: str) -> bool:
    return any(indicator in code for indicator in _RAISES)


def _has_type_check(code: str) -> bool:
    return all(indicator in code for indicator in _TYPE_CHECKS)


def check_edge_cases(code: str, instructions_lower: str) -> bool | None:
    """
    Cas : "edge case" ou "ensure" dans les instructions.

    Retourne :
        True  → edge cases déjà gérés
        None  → cas non applicable ou edge cases absents
    """
    if "edge case" not in instructions_lower and "ensure" not in instructions_lower:
        return None

    if _has_negative_guard(code):
        logger.info("🔍 [GeneratePatch] Edge cases already handled")
        return True

    if _has_raise(code):
        logger.info("🔍 [GeneratePatch] Error handling already present")
        return True

    if _has_type_check(code):
        logger.info("🔍 [GeneratePatch] Type checking already present")
        return True

    return None
