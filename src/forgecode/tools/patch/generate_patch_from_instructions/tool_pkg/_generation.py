# tools/patch/generate_patch_from_instructions/tool_pkg/_generation.py

"""Main generation flow (3 attempts: standard → reinforced → full-file).

This is the core of the tool: it coordinates the LLM calls,
normalization, and fallback strategy.
"""

from __future__ import annotations

from forgecode.core.logger import LoggerManager
from forgecode.models.core.base import BaseLLM
from forgecode.tools.base_tool import ToolResult

from ._final_validation import validate_and_return
from ._llm_calls import call_llm_full_file, call_llm_standard
from ._normalization import normalize_or_fail

logger = LoggerManager.get_logger(__name__)


# Reinforced prompt suffix (used when the LLM produces a fragment).
_REINFORCED_PROMPT_SUFFIX = (
    "\n\n"
    "⚠️⚠️⚠️ RÈGLE ABSOLUE ⚠️⚠️⚠️\n"
    "Ta réponse PRÉCÉDENTE était un FRAGMENT (trop courte).\n"
    "Tu DOIS renvoyer le FICHIER COMPLET, TOUTES LES LIGNES, "
    "du premier caractère au dernier.\n"
    "Si tu renvoies seulement le fragment modifié, ta réponse sera REJETÉE.\n"
    "Recopie tout le fichier original, ajoute ta modification, "
    "et renvoie le TOUT.\n"
)


async def generate_code(
    llm: BaseLLM,
    path: str,
    old_code: str,
    instructions: str,
    language: str,
) -> str | ToolResult:
    """Generate new code (format-agnostic) with 3-attempt fallback.

    Strategy:
        1. Standard prompt → normalize.
        2. Reinforced prompt (if 1 failed) → normalize.
        3. Full-file fallback (if 2 failed).

    Args:
        llm: LLM instance.
        path: File path.
        old_code: Current file content.
        instructions: Modification instructions.
        language: Programming language.

    Returns:
        Generated code (str), or ToolResult error.
    """
    # --- Attempt 1: standard prompt ---
    new_code = await _attempt_standard(
        llm, path, old_code, instructions, language,
    )
    if isinstance(new_code, str):
        return validate_and_return(new_code, language, path)

    # --- Attempt 2: reinforced prompt ---
    logger.warning(
        "⚠️ [GeneratePatch] Normalization failed, "
        "retrying with reinforced prompt (attempt 2/3)"
    )
    new_code = await _attempt_standard(
        llm, path, old_code,
        instructions + _REINFORCED_PROMPT_SUFFIX,
        language,
    )
    if isinstance(new_code, str):
        return validate_and_return(new_code, language, path)

    # --- Attempt 3: full-file fallback ---
    logger.warning(
        "⚠️ [GeneratePatch] Reinforced prompt failed, "
        "falling back to full-file generation (attempt 3/3)"
    )
    new_code = await call_llm_full_file(
        llm, path, old_code, instructions, language,
    )
    if isinstance(new_code, str):
        return validate_and_return(new_code, language, path)

    return new_code


async def _attempt_standard(
    llm: BaseLLM,
    path: str,
    old_code: str,
    instructions: str,
    language: str,
) -> str | ToolResult:
    """Single attempt: standard LLM call + normalization."""
    raw_output = await call_llm_standard(
        llm, path, old_code, instructions, language,
    )
    if isinstance(raw_output, ToolResult):
        return raw_output

    return normalize_or_fail(raw_output, old_code)


__all__ = ["generate_code"]
