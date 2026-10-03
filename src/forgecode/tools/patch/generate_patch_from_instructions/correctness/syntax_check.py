# tools/patch/generate_patch_from_instructions/correctness/syntax_check.py

from __future__ import annotations

import ast
from forgecode.core.logger import LoggerManager

logger = LoggerManager.get_logger(__name__)


def is_valid_python(code: str) -> bool:
    """Vérifie que le code est syntaxiquement valide."""
    try:
        ast.parse(code)
        return True
    except SyntaxError:
        return False


def check_fix_errors(code: str, instructions_lower: str) -> bool | None:
    """
    Cas : "fix errors" → si le code est syntaxiquement correct,
    on considère qu'il n'y a pas d'erreur à corriger.

    Retourne :
        True  → code considéré correct
        False → code avec erreurs de syntaxe
        None  → cas non applicable
    """
    if "fix" not in instructions_lower or "error" not in instructions_lower:
        return None

    if is_valid_python(code):
        logger.info(
            "🔍 [GeneratePatch] Code is syntactically correct, no fix needed"
        )
        return True

    return False
