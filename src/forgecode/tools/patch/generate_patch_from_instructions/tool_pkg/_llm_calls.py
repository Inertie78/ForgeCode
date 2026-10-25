# tools/patch/generate_patch_from_instructions/tool_pkg/_llm_calls.py

"""LLM calls for generate_patch_from_instructions.

Responsibilities:
    - Standard LLM call (returns raw text).
    - Full-file fallback LLM call (returns complete file).
"""

from __future__ import annotations

import ast

from forgecode.core.logger import LoggerManager
from forgecode.models.core.base import BaseLLM
from forgecode.tools.base_tool import ToolResult

from ..errors import error_result
from ..llm_output_cleaner import clean_llm_output
from ..prompt_builder import build_system_prompt, build_user_prompt

logger = LoggerManager.get_logger(__name__)


# Minimum size ratio for a "full file" output (vs old_code).
_FULL_FILE_MIN_RATIO = 0.8


async def call_llm_standard(
    llm: BaseLLM,
    path: str,
    old_code: str,
    instructions: str,
    language: str,
) -> str | ToolResult:
    """Single LLM call with the standard prompt.

    Args:
        llm: LLM instance.
        path: File path (for prompt context).
        old_code: Current file content.
        instructions: Modification instructions.
        language: Programming language.

    Returns:
        Raw LLM text (str), or ToolResult error.
    """
    system_prompt = build_system_prompt(language)
    user_prompt = build_user_prompt(
        path=path,
        old_code=old_code,
        instructions=instructions,
        language=language,
    )

    try:
        request = llm.build_request(
            system_prompt=system_prompt,
            messages=[{"role": "user", "content": user_prompt}],
            tools=None,
            tool_choice=None,
        )
        response = await llm.complete(request)
    except Exception as exc:  # noqa: BLE001
        return error_result(f"LLM error: {exc}")

    if response is None:
        return error_result("LLM returned no response.")

    response_text = getattr(response, "text", None)
    if not isinstance(response_text, str):
        return error_result("LLM response does not contain valid text.")

    return clean_llm_output(response_text)


async def call_llm_full_file(
    llm: BaseLLM,
    path: str,
    old_code: str,
    instructions: str,
    language: str,
) -> str | ToolResult:
    """Ask the LLM for the COMPLETE file (no patch, no diff).

    This is the last-resort fallback when both the standard and
    reinforced prompts produce fragments.

    Args:
        llm: LLM instance.
        path: File path (for prompt context).
        old_code: Current file content.
        instructions: Modification instructions.
        language: Programming language.

    Returns:
        Complete new file content (str), or ToolResult error.
    """
    prompt = _build_full_file_prompt(
        path=path,
        old_code=old_code,
        instructions=instructions,
        language=language,
    )

    try:
        request = llm.build_request(
            system_prompt=(
                "Tu es un assistant de refactoring. "
                "Tu renvoies TOUJOURS le fichier complet, "
                "jamais un diff, jamais un fragment."
            ),
            messages=[{"role": "user", "content": prompt}],
            tools=None,
            tool_choice=None,
        )
        response = await llm.complete(request)
    except Exception as exc:  # noqa: BLE001
        return error_result(f"LLM error (full-file fallback): {exc}")

    if response is None:
        return error_result("LLM returned no response (full-file fallback).")

    response_text = getattr(response, "text", None)
    if not isinstance(response_text, str):
        return error_result(
            "LLM response does not contain valid text (full-file fallback)."
        )

    new_code = clean_llm_output(response_text)

    return _validate_full_file(
        new_code=new_code,
        old_code=old_code,
        language=language,
    )


def _validate_full_file(
    new_code: str,
    old_code: str,
    language: str,
) -> str | ToolResult:
    """Validate that ``new_code`` is a full file (not a fragment)."""
    min_size = int(len(old_code) * _FULL_FILE_MIN_RATIO)
    if len(new_code) < min_size:
        return error_result(
            f"Full-file fallback returned a fragment "
            f"({len(new_code)} chars, expected >= {min_size} chars)"
        )

    if language == "python":
        try:
            ast.parse(new_code)
        except SyntaxError as exc:
            return error_result(
                f"Full-file fallback returned invalid Python: "
                f"{exc.msg} (line {exc.lineno})"
            )

    logger.info(
        "🔍 [GeneratePatch] Full-file fallback succeeded "
        "(new_code=%d chars, old_code=%d chars)",
        len(new_code),
        len(old_code),
    )
    return new_code


def _build_full_file_prompt(
    path: str,
    old_code: str,
    instructions: str,
    language: str,
) -> str:
    """Build the prompt for the full-file fallback."""
    min_size = int(len(old_code) * _FULL_FILE_MIN_RATIO)
    return (
        f"Voici le fichier actuel `{path}` "
        f"(langage: {language}, {len(old_code)} chars):\n\n"
        f"```{language}\n{old_code}\n```\n\n"
        f"Applique les modifications suivantes:\n\n"
        f"{instructions}\n\n"
        f"⚠️ RÈGLES ABSOLUES :\n"
        f"1. Renvoie le FICHIER COMPLET (toutes les lignes, "
        f"imports inclus).\n"
        f"2. NE renvoie PAS un diff, un patch, ou un fragment.\n"
        f"3. NE renvoie PAS de markdown fences (```).\n"
        f"4. Ton retour DOIT faire au moins {min_size} chars "
        f"(le fichier original fait {len(old_code)} chars).\n"
        f"5. Le code doit être syntaxiquement valide.\n\n"
        f"Renvoie UNIQUEMENT le contenu du fichier complet, "
        f"prêt à être écrit sur disque."
    )


__all__ = ["call_llm_full_file", "call_llm_standard"]
