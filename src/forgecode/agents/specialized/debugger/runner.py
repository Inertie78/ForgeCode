# agents/specialized/debugger/runner.py

from __future__ import annotations

from typing import Any

from forgecode.core.logger import LoggerManager
from forgecode.utils.json.extract import extract_json

from .models import (
    invalid_result,
    valid_no_fix_result,
    validate_debugger_output,
)
from .prompt_builder import build_user_prompt
from .sanitizer import sanitize_llm_output
from .verdict_extractor import extract_verdict_from_last_result

logger = LoggerManager.get_logger(__name__)


def _resolve_verdict(ctx: Any) -> dict[str, Any] | None:
    """
    Récupère le verdict depuis ctx.metadata, ou le synthétise
    depuis last_result.

    Retourne None si rien n'est exploitable.
    """
    verdict = ctx.metadata.get("reviewer_verdict", {})

    if verdict:
        return verdict

    last_result = getattr(ctx, "last_result", "")
    synthesized = extract_verdict_from_last_result(last_result)

    return synthesized  # peut être None


async def _call_llm(
    llm: Any,
    system_prompt: str,
    user_prompt: str,
) -> Any | None:
    """Appelle le LLM et retourne la réponse brute, ou None si crash."""
    try:
        req = llm.build_request(
            system_prompt=system_prompt,
            messages=[{"role": "user", "content": user_prompt}],
            tools=None,
            tool_choice=None,
        )
        return await llm.complete(req)
    except Exception:
        logger.exception("💥 [DEBUGGER] LLM completion failed")
        return None


def _extract_raw_text(response: Any) -> str:
    """Extrait raw_text depuis la réponse LLM, en garantissant une str."""
    raw_text = getattr(response, "text", "")
    if not isinstance(raw_text, str):
        return str(raw_text)
    return raw_text


def _log_raw_response(raw_text: str) -> None:
    logger.debug("🔧 [DEBUGGER] Raw LLM response: %r", raw_text)
    logger.debug("🔧 [DEBUGGER] Raw LLM response suffix: %r", raw_text[-300:])


async def run_debugger(
    llm: Any,
    system_prompt: str,
    ctx: Any,
) -> dict[str, Any]:
    """
    Exécute la logique du DebuggerAgent.

    Suppose que la détection patch a déjà été faite en amont.
    """
    # LLM unavailable
    if llm is None:
        logger.error("🚨 [DEBUGGER] LLM is unavailable")
        return invalid_result("DebuggerAgent LLM is unavailable.")

    # Verdict
    verdict = _resolve_verdict(ctx)

    if not verdict:
        logger.debug("🔧 [DEBUGGER] No reviewer verdict available")
        return valid_no_fix_result()

    # Prompt
    last_result = getattr(ctx, "last_result", "")
    user_input = getattr(ctx, "user_input", "")
    user_prompt = build_user_prompt(user_input, last_result, verdict)

    # LLM
    response = await _call_llm(llm, system_prompt, user_prompt)
    if response is None:
        return invalid_result(
            "DebuggerAgent LLM completion failed."
        )

    # Raw text
    raw_text = _extract_raw_text(response)
    _log_raw_response(raw_text)

    # Sanitize
    cleaned_text = sanitize_llm_output(raw_text)
    logger.debug("🔧 [DEBUGGER] Sanitized LLM response: %r", cleaned_text)

    if not cleaned_text:
        logger.error("🚨 [DEBUGGER] LLM returned an empty response")
        return invalid_result(
            "DebuggerAgent returned an empty response.",
            raw_output=raw_text,
        )

    # JSON extraction
    try:
        data = extract_json(cleaned_text)
    except Exception as exc:
        logger.exception("💥 [DEBUGGER] JSON parsing failed")
        return invalid_result(
            f"DebuggerAgent returned invalid JSON: {type(exc).__name__}: {exc}",
            raw_output=raw_text,
        )

    # Validation
    result = validate_debugger_output(data)

    if not result.get("valid", False):
        logger.error("🚨 [DEBUGGER] Invalid debugger output: %r", result)
    else:
        logger.debug("🔧 [DEBUGGER] Valid debugger result: %r", result)

    return result
