# agents/orchestrator/patch_pipeline/quality_gate.py

"""
Quality gate ForgeCode.

Exécute pylint + xenon + tests sur les fichiers modifiés,
après validation LLM mais avant décision finale du pipeline.

Trois modes (QualityGateConfig) :
    - off    : aucun check, comportement historique préservé
    - warn   : check, warnings ajoutés au review sans bloquer
    - strict : check, échec → patch rejeté (approve=False + issues)

Aucune dépendance au reviewer ni à l'orchestrateur :
reçoit tools (ToolRegistry) + config + paths.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from forgecode.core.logger import LoggerManager
from forgecode.core.quality_config import QualityGateConfig
from forgecode.tools.base_tool import ToolResult

logger = LoggerManager.get_logger(__name__)


# ============================================================================
# RESULT
# ============================================================================


@dataclass
class QualityGateResult:
    """Résultat du quality gate."""

    passed: bool
    mode: str
    reason: str | None = None
    details: dict[str, Any] = field(default_factory=dict)
    skipped: bool = False


# ============================================================================
# CORE
# ============================================================================


async def run_quality_gate(
    tools: Any,
    config: QualityGateConfig,
    changed_paths: list[str],
) -> QualityGateResult:
    """
    Exécute pylint + xenon + tests sur les fichiers modifiés.

    Args:
        tools: ToolRegistry (avec .execute(name, **kwargs))
        config: QualityGateConfig (seuils + mode)
        changed_paths: chemins relatifs au workspace

    Returns:
        QualityGateResult — passed=True si tout est OK ou si mode=off.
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
    """Exécute un tool et garantit un ToolResult (jamais d'exception)."""
    try:
        # Cas 1 : ToolRegistry avec .execute()
        if hasattr(tools, "execute"):
            result = await tools.execute(name, **kwargs)
        # Cas 2 : dict {name: tool} — appeler tool.run(**kwargs)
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
        # Sécurité : résultat non-ToolResult (cas anormal)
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
    """
    Un run_tests est un échec SAUF si le statut est NO_TESTS.

    NO_TESTS = aucun test n'a été collecté (cas légitime en bench :
    pas de test_*.py dans le workspace). Ce n'est pas un échec de
    qualité, juste une absence de vérification.
    """
    if res.success:
        return False
    status = res.metadata.get("status", "") if res.metadata else ""
    return status != "NO_TESTS"

def _aggregate(
    config: QualityGateConfig,
    pylint_res: ToolResult,
    xenon_res: ToolResult,
    tests_res: ToolResult | None,
    changed_paths: list[str],
) -> QualityGateResult:
    """Agrège les résultats en un verdict unique."""
    failures: list[str] = []

    if not pylint_res.success:
        failures.append(_format_pylint_failure(pylint_res, config))

    if not xenon_res.success:
        failures.append(_format_xenon_failure(xenon_res, config))

    if tests_res is not None and _tests_are_failure(tests_res):
        failures.append(_format_tests_failure(tests_res))

    passed = not failures

    return QualityGateResult(
        passed=passed,
        mode=config.mode,
        reason="\n".join(failures) if failures else None,
        details={
            "pylint_score": _get_pylint_score(pylint_res),
            "xenon_max_rank": _get_xenon_max_rank(xenon_res),
            "tests_passed": tests_res.success if tests_res else None,
            "changed_paths": changed_paths,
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
    """
    Fusionne le résultat du quality gate dans le dict review.

    Comportement :
        - mode off (skipped) : review inchangée
        - mode warn  + échec : ajoute quality_warnings
        - mode strict + échec : ajoute quality_warnings + approve=False
                                 + issues
        - succès : ajoute quality_gate (info only)
    """
    if gate.skipped:
        return review

    # Info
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
    if isinstance(res.output, dict):
        score = res.output.get("score")
        if isinstance(score, (int, float)):
            return float(score)
    return None


def _get_xenon_max_rank(res: ToolResult) -> str | None:
    if isinstance(res.output, dict):
        rank = res.output.get("max_rank")
        if isinstance(rank, str):
            return rank
    return None


def _format_pylint_failure(res: ToolResult, cfg: QualityGateConfig) -> str:
    score = _get_pylint_score(res)
    score_str = f"{score:.2f}" if score is not None else "?"
    lines = [f"pylint score {score_str} < {cfg.pylint_min_score:.2f}"]
    if isinstance(res.output, dict):
        messages = res.output.get("messages", [])[:5]
        for msg in messages:
            if isinstance(msg, dict):
                sym = msg.get("symbol", "?")
                path = msg.get("path", "?")
                line = msg.get("line", "?")
                lines.append(f"  - {sym}: {path}:{line}")
    return "\n".join(lines)


def _format_xenon_failure(res: ToolResult, cfg: QualityGateConfig) -> str:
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
    err = res.error or "tests failed"
    return f"tests failed: {err}"


def _gate_to_dict(gate: QualityGateResult) -> dict[str, Any]:
    return {
        "passed": gate.passed,
        "mode": gate.mode,
        "skipped": gate.skipped,
        "reason": gate.reason,
        "details": gate.details,
    }


__all__ = [
    "QualityGateResult",
    "run_quality_gate",
    "merge_gate_into_review",
]
