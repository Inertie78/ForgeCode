# tools/patch/generate_patch_from_instructions/correctness/docstring_check.py

from __future__ import annotations

from forgecode.core.logger import LoggerManager

logger = LoggerManager.get_logger(__name__)


_DOCSTRING_QUOTES = ('"""', "'''")


def _has_docstring_after_def(code: str) -> bool:
    """
    Cherche une docstring juste après la première ligne 'def '.
    """
    lines = code.splitlines()

    for i, line in enumerate(lines):
        if not line.strip().startswith("def "):
            continue

        if i + 1 >= len(lines):
            continue

        next_line = lines[i + 1].strip()
        if next_line.startswith(_DOCSTRING_QUOTES):
            return True

    return False


def check_docstring(code: str, instructions_lower: str) -> bool | None:
    """
    Cas : "docstring" ou "documentation" dans les instructions.

    Retourne :
        True  → docstring déjà présente
        None  → cas non applicable ou docstring absente
    """
    if "docstring" not in instructions_lower and "documentation" not in instructions_lower:
        return None

    if "def " not in code:
        return None

    if not any(quote in code for quote in _DOCSTRING_QUOTES):
        return None

    if _has_docstring_after_def(code):
        logger.info("🔍 [GeneratePatch] Docstring already exists")
        return True

    return None
