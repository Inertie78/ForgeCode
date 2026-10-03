# tools/patch/generate_patch_from_instructions/correctness/robustness_check.py

from __future__ import annotations

from forgecode.core.logger import LoggerManager

logger = LoggerManager.get_logger(__name__)


# Indicateurs de robustesse (nombre minimum requis)
ROBUST_INDICATORS = (
    "if n < 0",
    "if n <= 0",
    "raise ValueError",
    "raise TypeError",
    "isinstance",
    "return 1",
    "return 0",
)

MIN_INDICATORS = 3


def check_robustness(code: str, instructions_lower: str) -> bool | None:
    """
    Cas : "all cases" ou "all edge cases" dans les instructions.

    Retourne :
        True  → code suffisamment robuste
        None  → cas non applicable ou code pas assez robuste
    """
    if (
        "all cases" not in instructions_lower
        and "all edge cases" not in instructions_lower
    ):
        return None

    found = sum(1 for indicator in ROBUST_INDICATORS if indicator in code)

    if found >= MIN_INDICATORS:
        logger.info(
            "🔍 [GeneratePatch] Code appears robust (%d indicators found)",
            found,
        )
        return True

    return None
