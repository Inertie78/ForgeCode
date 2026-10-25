# agents/orchestrator/patch_pipeline/quality_gate.py

"""Quality gate ForgeCode.

Runs pylint + xenon + tests on changed files after LLM validation
but before the pipeline's final decision.

Three modes (QualityGateConfig):
    - off    : no checks, historical behavior preserved
    - warn   : checks are run, warnings added to review (no block)
    - strict : checks are run, failure -> patch rejected

Critical vs cosmetic failures:
    - CRITICAL_PYLINT_SYMBOLS (undefined-variable, syntax-error, ...)
      are treated as failures even in `warn` mode, because they
      indicate the code is actually broken.
    - Cosmetic warnings (missing-docstring, line-too-long, ...) are
      only failures in `strict` mode.

No dependency on the reviewer or the orchestrator: receives
`tools` (ToolRegistry) + config + paths.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from forgecode.core.logger import LoggerManager
from forgecode.core.quality_config import QualityGateConfig
from forgecode.tools.base_tool import ToolResult

logger = LoggerManager.get_logger(__name__)


# ---------------------------------------------------------------------------
# CRITICAL PYLINT SYMBOLS
#
# These indicate the code is actually broken (not just "unpolished").
# They should cause a rejection even in `warn` mode, because shipping
# broken code is worse than shipping unpolished code.
# ---------------------------------------------------------------------------

CRITICAL_PYLINT_SYMBOLS: frozenset[str] = frozenset({
    "undefined-variable",
    "undefined-name",
    "syntax-error",
    "no-member",           # often a real bug (AttributeError)
    "not-callable",        # calling a non-callable
    "unused-import",       # NOT critical, but a strong signal of a broken patch
    "import-error",
    "invalid-name",        # not critical in general, but strong signal here
    "unused-variable",     # strong signal of a broken patch
})


# ============================================================================
# RESULT
# ============================================================================


@dataclass
class QualityGateResult:
    """Result of the quality gate."""

    passed: bool
    mode: str
    reason: str | None = None
    details: dict[str, Any] = field(default_factory=dict)
    skipped: bool = False
    critical_failures: list[str] = field(default_factory=list)


# ============================================================================
# CORE
# ============================================================================


async def run_quality_gate(
    tools: Any,
    config: QualityGateConfig,
    changed_paths: list[str],
) -> QualityGateResult:
    """Run pylint + xenon + tests on changed files.

    Args:
        tools: ToolRegistry (with .execute(name, **kwargs)).
        config: QualityGateConfig (thresholds + mode).
        changed_paths: Paths relative to the workspace.

    Returns:
        QualityGateResult (passed=True if all OK or mode=off).
    """
    if not config.enabled:
        return QualityGateResult(
            passed=True,
            mode="off",
            skipped=True,
            details={"reason": "quality gate disabled"},
        )

    if not changed_paths:
        return QualityGateResult(
            passed=True,
            mode=config.mode,
            skipped=True,
            details={"reason": "no changed paths to check"},
        )

    target = changed_paths[0] if len(changed_paths) == 1 else "."

    pylint_res = await _safe_execute(
        tools, "run_pylint",
        path=target, fail_under=config.pylint_min_score,
    )
    xenon_res = await _safe_execute(
        tools, "run_xenon",
        path=target, max_absolute=config.xenon_max_rank,
    )

    tests_res: ToolResult | None = None
    if config.require_tests_pass:
        tests_res = await _safe_execute(tools, "run_tests", path=".")

    return _aggregate(
        config, pylint_res, xenon_res, tests_res, changed_paths,
    )


async def _safe_execute(
    tools: Any,
    name: str,
    **kwargs: Any,
) -> ToolResult:
    """Run a tool and guarantee a ToolResult (never raises)."""
    try:
        if hasattr(tools, "execute"):
            result = await tools.execute(name, **kwargs)
        elif isinstance(tools, dict):
            tool = tools.get(name)
            if tool is None:
                return ToolResult(
                    success=False,
                    output=None,
                    error=f"Tool not found: {name}",
                    metadata={"tool": name},
                )
            result = await tool.run(**kwargs)
        else:
            return ToolResult(
                success=False,
                output=None,
                error=f"Unsupported tools type: {type(tools).__name__}",
                metadata={"tool": name},
            )
        if isinstance(result, ToolResult):
            return result
        return ToolResult(
            success=False,
            output=None,
            error=f"Tool '{name}' returned non-ToolResult",
            metadata={"tool": name, "raw_type": type(result).__name__},
        )
    except Exception as exc:  # noqa: BLE001
        logger.exception("💥 [QUALITY GATE] Tool '%s' raised: %s", name, exc)
        return ToolResult(
            success=False,
            output=None,
            error=f"Tool '{name}' crashed: {exc}",
            metadata={"tool": name, "exception_type": type(exc).__name__},
        )


def _tests_are_failure(res: ToolResult) -> bool:
    """A run_tests is a failure unless status is NO_TESTS."""
    if res.success:
        return False
    status = res.metadata.get("status", "") if res.metadata else ""
    return status != "NO_TESTS"


def _extract_pylint_messages(
    res: ToolResult,
) -> list[dict[str, Any]]:
    """Extract pylint messages from a ToolResult (safe)."""
    if not isinstance(res.output, dict):
        return []
    messages = res.output.get("messages", [])
    if not isinstance(messages, list):
        return []
    return [m for m in messages if isinstance(m, dict)]


def _detect_critical_failures(
    pylint_res: ToolResult,
) -> list[str]:
    """Return the critical pylint symbols found (undefined-variable, ...).

    These are treated as failures even in `warn` mode, because they
    indicate the code is actually broken (not just unpolished).

    Args:
        pylint_res: Pylint ToolResult.

    Returns:
        List of critical symbol names found (empty if none).
    """
    messages = _extract_pylint_messages(pylint_res)
    critical: list[str] = []
    for msg in messages:
        symbol = msg.get("symbol", "")
        if symbol in CRITICAL_PYLINT_SYMBOLS:
            path = msg.get("path", "?")
            line = msg.get("line", "?")
            critical.append(f"{symbol}: {path}:{line}")
    return critical


def _aggregate(
    config: QualityGateConfig,
    pylint_res: ToolResult,
    xenon_res: ToolResult,
    tests_res: ToolResult | None,
    changed_paths: list[str],
) -> QualityGateResult:
    """Aggregate results into a single verdict."""
    failures: list[str] = []
    critical_failures: list[str] = []

    if not pylint_res.success:
        failures.append(_format_pylint_failure(pylint_res, config))
        critical_failures = _detect_critical_failures(pylint_res)

    if not xenon_res.success:
        failures.append(_format_xenon_failure(xenon_res, config))

    if tests_res is not None and _tests_are_failure(tests_res):
        failures.append(_format_tests_failure(tests_res))

    passed = not failures

    # In `warn` mode, critical failures are still treated as failures
    if passed and critical_failures and not config.strict:
        passed = False
        failures.append(
            "critical pylint failures (broken code): "
            + ", ".join(critical_failures)
        )

    return QualityGateResult(
        passed=passed,
        mode=config.mode,
        reason="\n".join(failures) if failures else None,
        critical_failures=critical_failures,
        details={
            "pylint_score": _get_pylint_score(pylint_res),
            "xenon_max_rank": _get_xenon_max_rank(xenon_res),
            "tests_passed": tests_res.success if tests_res else None,
            "changed_paths": changed_paths,
            "critical_failures": critical_failures,
        },
    )


# ============================================================================
# MERGE INTO REVIEW
# ============================================================================


def merge_gate_into_review(
    review: dict[str, Any],
    gate: QualityGateResult,
    config: QualityGateConfig,
) -> dict[str, Any]:
    """Merge the quality gate result into the review dict.

    Behavior:
        - mode off (skipped)     : review unchanged
        - mode warn + failure    : add quality_warnings
        - mode strict + failure  : add quality_warnings + approve=False
        - success                : add quality_gate (info only)
    """
    if gate.skipped:
        return review

    review["quality_gate"] = _gate_to_dict(gate)

    if gate.passed:
        return review

    warnings = review.setdefault("quality_warnings", [])
    if gate.reason:
        warnings.append(gate.reason)

    if config.strict:
        review["approve"] = False
        issues = review.setdefault("issues", [])
        if gate.reason:
            issues.append(gate.reason)
        logger.warning(
            "🔴 [QUALITY GATE] Rejected patch (strict): %s",
            gate.reason,
        )
    elif gate.critical_failures:
        # Even in warn mode, critical failures reject
        review["approve"] = False
        issues = review.setdefault("issues", [])
        issues.append(
            "critical pylint failures: " + ", ".join(gate.critical_failures)
        )
        logger.error(
            "🔴 [QUALITY GATE] Rejected patch (critical failures, "
            "even in warn mode): %s",
            gate.critical_failures,
        )
    else:
        logger.info(
            "🟡 [QUALITY GATE] Warnings (warn): %s",
            gate.reason,
        )

    return review


# ============================================================================
# FORMATTERS
# ============================================================================


def _get_pylint_score(res: ToolResult) -> float | None:
    """Extract the pylint score from a ToolResult."""
    if isinstance(res.output, dict):
        score = res.output.get("score")
        if isinstance(score, (int, float)):
            return float(score)
    return None


def _get_xenon_max_rank(res: ToolResult) -> str | None:
    """Extract the xenon max rank from a ToolResult."""
    if isinstance(res.output, dict):
        rank = res.output.get("max_rank")
        if isinstance(rank, str):
            return rank
    return None


def _format_pylint_failure(res: ToolResult, cfg: QualityGateConfig) -> str:
    """Format a pylint failure message."""
    score = _get_pylint_score(res)
    score_str = f"{score:.2f}" if score is not None else "?"
    lines = [f"pylint score {score_str} < {cfg.pylint_min_score:.2f}"]
    messages = _extract_pylint_messages(res)[:5]
    for msg in messages:
        sym = msg.get("symbol", "?")
        path = msg.get("path", "?")
        line = msg.get("line", "?")
        lines.append(f"  - {sym}: {path}:{line}")
    return "\n".join(lines)


def _format_xenon_failure(res: ToolResult, cfg: QualityGateConfig) -> str:
    """Format a xenon failure message."""
    max_rank = _get_xenon_max_rank(res) or "?"
    lines = [f"xenon max rank {max_rank} > {cfg.xenon_max_rank}"]
    if isinstance(res.output, dict):
        blocks = res.output.get("blocks_above_b", [])[:5]
        for block in blocks:
            if isinstance(block, dict):
                lines.append(
                    f"  - {block.get('name', '?')}: "
                    f"{block.get('path', '?')}:{block.get('lineno', '?')} "
                    f"[{block.get('rank', '?')}, "
                    f"cc={block.get('complexity', '?')}]"
                )
    return "\n".join(lines)


def _format_tests_failure(res: ToolResult) -> str:
    """Format a tests failure message."""
    err = res.error or "tests failed"
    return f"tests failed: {err}"


def _gate_to_dict(gate: QualityGateResult) -> dict[str, Any]:
    """Serialize a QualityGateResult to a dict."""
    return {
        "passed": gate.passed,
        "mode": gate.mode,
        "skipped": gate.skipped,
        "reason": gate.reason,
        "critical_failures": gate.critical_failures,
        "details": gate.details,
    }


__all__ = [
    "CRITICAL_PYLINT_SYMBOLS",
    "QualityGateResult",
    "merge_gate_into_review",
    "run_quality_gate",
]
