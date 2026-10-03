# agents/orchestrator/executor/retry/verification.py

"""Vérification de fix appliqué par le debugger."""

from __future__ import annotations

from typing import Any

from forgecode.core.logger import LoggerManager

from ..constants import (
    META_DEBUG_RESULT_KEY,
    META_FIX_APPLIED_AND_SKIPPED_KEY,
    META_FIX_APPLIED_AND_VERIFIED_KEY,
    META_FIX_VERIFICATION_FAILED_KEY,
)
from ..verification.files_checker import verify_fix_files
from ..verification.fix_verifier import verify_fix_by_test
from ..verification.syntax_checker import verify_fix_syntax
from .types import VerificationOutcome

logger = LoggerManager.get_logger(__name__)


async def verify_fix(
    orch: Any,
    dispatcher: Any,
    ctx: Any,
    exec_ctx: Any,
    steps: list[dict[str, Any]],
) -> VerificationOutcome:
    """
    Vérifie qu'un fix appliqué par le debugger est effectif.

    Pipeline :
        1. vérifier la syntaxe
        2. vérifier les fichiers
        3. ré-exécuter les tests
    """
    debug_result = exec_ctx.meta.get(META_DEBUG_RESULT_KEY) or {}

    if not debug_result.get("fix_applied", False):
        return VerificationOutcome()

    logger.info(
        "🔍 [EXECUTOR] Fix applied by DebuggerAgent - "
        "running verification..."
    )

    # 1. SYNTAX
    if not await verify_fix_syntax(ctx):
        logger.warning(
            "⚠️ [EXECUTOR] Fix syntax verification failed - will retry"
        )
        exec_ctx.meta[META_FIX_VERIFICATION_FAILED_KEY] = True
        return VerificationOutcome()

    logger.info("🔍 [EXECUTOR] Fix syntax verification passed")

    # 2. FILES
    if not await verify_fix_files(ctx):
        logger.warning(
            "⚠️ [EXECUTOR] Fix files verification failed - will retry"
        )
        exec_ctx.meta[META_FIX_VERIFICATION_FAILED_KEY] = True
        return VerificationOutcome()

    logger.info("🔍 [EXECUTOR] Fix files verification passed")

    # 3. TESTS
    if await verify_fix_by_test(
        orch,
        dispatcher,
        ctx,
        exec_ctx,
        steps,
    ):
        logger.info(
            "🔍 [EXECUTOR] Fix fully verified - tests passed!"
        )
        exec_ctx.meta[META_FIX_APPLIED_AND_VERIFIED_KEY] = True
        exec_ctx.meta[META_FIX_APPLIED_AND_SKIPPED_KEY] = True

        return VerificationOutcome(
            finished=True,
            result=ctx.last_result,
        )

    logger.warning(
        "⚠️ [EXECUTOR] Fix verification: tests still failing"
    )
    exec_ctx.meta[META_FIX_VERIFICATION_FAILED_KEY] = True

    return VerificationOutcome()


__all__ = ["verify_fix"]
