# agents/specialized/reviewer/runner.py

from __future__ import annotations

from typing import Any, Dict

from forgecode.core.logger import LoggerManager
from forgecode.utils.json.extract import extract_json

from .auto_approve import should_auto_approve
from .constants import (
    CONTROL_STEP_TYPES,
    EDIT_STEP_TYPES,
    MAX_CONTENT_LENGTH,
    NON_EDIT_STEP_TYPES,
)
from .content_fetcher import get_review_content
from .models import validate_review
from .prompt_builder import build_user_prompt, truncate_content
from .step_info import get_step_info

logger = LoggerManager.get_logger(__name__)


_APPROVED: Dict[str, Any] = {"approve": True, "issues": []}


# ---------------------------------------------------------
# Garde-fous et cas particuliers
# ---------------------------------------------------------

def _has_patch(ctx: Any) -> bool:
    """Vérifie si un patch est présent dans le contexte."""
    metadata = getattr(ctx, "metadata", None)
    if not isinstance(metadata, dict):
        return False
    return bool(metadata.get("patch"))


def _auto_approve_control_step(ctx: Any) -> bool:
    """
    Auto-approuve les steps de contrôle (review, finish, ...)
    uniquement s'il n'y a pas de patch.
    """
    step_type, _ = get_step_info(ctx)
    if step_type not in CONTROL_STEP_TYPES:
        return False
    if _has_patch(ctx):
        return False
    logger.info("🔍 [REVIEWER] Auto-approving control step without patch")
    return True


def _auto_approve_no_llm(llm: Any) -> bool:
    """Auto-approuve en mode test (pas de LLM)."""
    if llm is not None:
        return False
    logger.debug("🔧 [REVIEWER] No LLM, auto-approving")
    return True


def _resolve_no_content(
    step_type: str,
    is_edit_step: bool,
) -> Dict[str, Any]:
    """Décide du verdict quand il n'y a pas de contenu à reviewer."""
    if step_type in NON_EDIT_STEP_TYPES:
        logger.info(
            "🔍 [REVIEWER] No content but non-edit step - auto-approving"
        )
        return _APPROVED

    logger.warning("⚠️ [REVIEWER] No content available for review")

    if is_edit_step:
        return {
            "approve": False,
            "issues": [
                "No content available to review. "
                "File may not have been written."
            ],
        }

    return _APPROVED


def _resolve_invalid_json(is_edit_step: bool) -> Dict[str, Any]:
    """Décide du verdict en cas de JSON invalide du LLM."""
    if is_edit_step:
        return {
            "approve": False,
            "issues": ["ReviewerAgent returned invalid JSON."],
        }
    return {
        "approve": True,
        "issues": ["ReviewerAgent returned invalid JSON, auto-approved."],
    }


# ---------------------------------------------------------
# Logging du contexte (isolé pour la lisibilité)
# ---------------------------------------------------------

def _log_context(ctx: Any) -> None:
    """Log l'état du contexte à l'entrée du reviewer.

    Note : les champs optionnels (last_step, patch, patch_diff)
    peuvent être absents de manière légitime. On log en DEBUG
    dans ce cas, pas en WARNING (évite le bruit dans les
    benchmarks normaux).
    """
    logger.info("🔍 [REVIEWER] RUN START")

    user_input = getattr(ctx, "user_input", None)
    logger.info(
        "🔍 [REVIEWER] ctx.user_input: %s",
        (user_input[:100] if user_input else "MISSING"),
    )

    last_result = getattr(ctx, "last_result", "MISSING")
    logger.info("🔍 [REVIEWER] ctx.last_result: %s", str(last_result)[:200])

    last_step = getattr(ctx, "last_step", None)
    if last_step:
        logger.info(
            "🔍 [REVIEWER] ctx.last_step: %s / %s",
            last_step.get("type", "UNKNOWN"),
            last_step.get("tool", "NO_TOOL"),
        )
    else:
        # Cas légitime : le step review n'a pas de last_step
        # (il est traité en premier par le dispatcher).
        logger.debug(
            "🔧 [REVIEWER] ctx.last_step is MISSING "
            "(normal for review step)"
        )

    metadata = getattr(ctx, "metadata", None)
    if isinstance(metadata, dict):
        logger.info(
            "🔍 [REVIEWER] ctx.metadata keys: %s",
            list(metadata.keys()),
        )
        if "patch" not in metadata:
            # Cas légitime : pas de patch pour ce step (ex:
            # auto-approve control step sans diff).
            logger.debug(
                "🔧 [REVIEWER] No 'patch' in ctx.metadata "
                "(normal for control step)"
            )
        if "patch_diff" not in metadata:
            # Cas légitime : pas de diff pour ce step (ex:
            # write_file qui ne génère pas de patch).
            logger.debug(
                "🔧 [REVIEWER] No 'patch_diff' in ctx.metadata "
                "(normal for write_file + review)"
            )
    else:
        logger.warning(
            "⚠️ [REVIEWER] ctx.metadata is MISSING or not a dict"
        )


# ---------------------------------------------------------
# Appel LLM
# ---------------------------------------------------------

async def _call_llm(
    llm: Any,
    system_prompt: str,
    user_prompt: str,
) -> str:
    """Appelle le LLM et retourne le texte brut."""
    req = llm.build_request(
        system_prompt=system_prompt,
        messages=[{"role": "user", "content": user_prompt}],
        tools=None,
        tool_choice=None,
    )
    response = await llm.complete(req)
    return response.text.strip()


def _parse_llm_response(text: str) -> Dict[str, Any] | None:
    """Parse et valide la réponse LLM. Retourne None si échec."""
    try:
        data = extract_json(text)
    except Exception:
        logger.error("🚨 [REVIEWER] Invalid JSON: %r", text[:200])
        return None

    result = validate_review(data)

    if not isinstance(result, dict):
        logger.warning(
            "⚠️ [REVIEWER] Result is not a dict: %s",
            type(result),
        )
        return None

    return result


# ---------------------------------------------------------
# Point d'entrée
# ---------------------------------------------------------

async def run_reviewer(
    llm: Any,
    system_prompt: str,
    ctx: Any,
) -> Dict[str, Any]:
    """
    Exécute la logique du ReviewerAgent.

    Étapes :
        1. Auto-approve control steps sans patch
        2. Auto-approve si should_auto_approve
        3. Auto-approve si pas de LLM
        4. Récupération du contenu
        5. Décision selon présence de contenu
        6. Appel LLM + parsing
    """
    _log_context(ctx)

    # 1. Control step sans patch
    if _auto_approve_control_step(ctx):
        return _APPROVED

    # 2. Auto-approve par signaux/type/tool
    if should_auto_approve(ctx):
        step_type, _ = get_step_info(ctx)
        logger.debug("🔧 [REVIEWER] Auto-approving step: %s", step_type)
        return _APPROVED

    # 3. Mode test
    if _auto_approve_no_llm(llm):
        return _APPROVED

    # 4. Récupération du contenu
    step_type, tool_name = get_step_info(ctx)
    is_edit_step = step_type in EDIT_STEP_TYPES

    logger.info(
        "🔍 [REVIEWER] step_type: %s, is_edit_step: %s",
        step_type,
        is_edit_step,
    )

    review_content = get_review_content(ctx)

    if review_content:
        logger.info(
            "🔍 [REVIEWER] review_content obtained (length: %d)",
            len(review_content),
        )
    else:
        logger.warning("⚠️ [REVIEWER] review_content is None")

    # 5. Pas de contenu
    if not review_content:
        return _resolve_no_content(step_type, is_edit_step)

    # 6. Troncation + prompt
    review_content = truncate_content(review_content, MAX_CONTENT_LENGTH)

    user_prompt = build_user_prompt(
        step_type=step_type,
        tool_name=tool_name,
        user_input=getattr(ctx, "user_input", ""),
        review_content=review_content,
    )

    logger.info(
        "🔍 [REVIEWER] Sending to LLM - prompt length: %d",
        len(user_prompt),
    )

    # 7. Appel LLM
    text = await _call_llm(llm, system_prompt, user_prompt)

    logger.info("🔍 [REVIEWER] LLM response length: %d", len(text))
    logger.info("🔍 [REVIEWER] LLM response preview: %s", text[:200])

    # 8. Parsing
    result = _parse_llm_response(text)
    if result is None:
        return _resolve_invalid_json(is_edit_step)

    logger.info(
        "🔍 [REVIEWER] Final verdict: approve=%s, issues=%s",
        result.get("approve"),
        result.get("issues"),
    )

    return result
