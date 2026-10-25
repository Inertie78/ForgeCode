# benchmarks/agentic/workflow_orch/quality_measure.py

"""Mesure des métriques qualité (pylint + xenon) avant/après workflow.

Dette #31-bis — alimente `task["_quality_metrics"]` pour activer la
dimension QUALITY (25% opt-in) du scorer agentique.

Règle de rétrocompat stricte :
    La mesure n'est effectuée QUE si `task["expected"]["quality"]`
    est défini. Sinon, `_quality_metrics = None` et le scorer garde
    son comportement historique.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Optional

from forgecode.core.logger import LoggerManager

from ..scorer import QualityMetrics


logger = LoggerManager.get_logger(__name__)


# ---------------------------------------------------------------------------
# API PUBLIQUE
# ---------------------------------------------------------------------------

def _filter_existing_py_files(
    files: list[str],
    workspace: Path,
) -> list[str]:
    """Filtre les fichiers .py qui existent réellement."""
    return [
        f for f in files
        if f.endswith(".py") and (workspace / f).exists()
    ]


async def _collect_metrics(
    files: list[str],
    pylint_tool: Any,
    xenon_tool: Any,
) -> tuple[list[float], list[str]]:
    """Collecte les scores pylint et rangs xenon sur les fichiers."""
    pylint_scores: list[float] = []
    xenon_ranks: list[str] = []

    for f in files:
        if pylint_tool is not None:
            score = await _run_pylint(pylint_tool, f)
            if score is not None:
                pylint_scores.append(score)

        if xenon_tool is not None:
            rank = await _run_xenon(xenon_tool, f)
            if rank is not None:
                xenon_ranks.append(rank)

    return pylint_scores, xenon_ranks


async def measure_quality(
    tools: Any,
    workspace: Path,
    files: list[str],
) -> tuple[Optional[float], Optional[str]]:
    """Mesure pylint (score moyen) et xenon (rang max)."""
    if not files:
        return None, None

    existing = _filter_existing_py_files(files, workspace)
    if not existing:
        logger.debug(
            "📊 [Quality] Aucun fichier existant parmi %s", files,
        )
        return None, None

    pylint_tool = _get_tool(tools, "run_pylint")
    xenon_tool = _get_tool(tools, "run_xenon")

    pylint_scores, xenon_ranks = await _collect_metrics(
        existing, pylint_tool, xenon_tool,
    )

    pylint_avg: Optional[float] = None
    if pylint_scores:
        pylint_avg = round(
            sum(pylint_scores) / len(pylint_scores), 3,
        )

    xenon_max: Optional[str] = None
    if xenon_ranks:
        xenon_max = _max_rank(xenon_ranks)

    logger.info(
        "📊 [Quality] files=%d pylint=%s xenon=%s",
        len(existing), pylint_avg, xenon_max,
    )
    return pylint_avg, xenon_max


def build_quality_metrics(
    before: tuple[Optional[float], Optional[str]],
    after: tuple[Optional[float], Optional[str]],
) -> Optional[dict[str, Any]]:
    """
    Construit le dict `_quality_metrics` à injecter dans le task.

    Retourne None si aucune métrique n'est disponible (ni avant,
    ni après).
    """
    pylint_before, xenon_before = before
    pylint_after, xenon_after = after

    has_data = any(
        v is not None
        for v in (pylint_before, pylint_after, xenon_before, xenon_after)
    )
    if not has_data:
        return None

    metrics = QualityMetrics(
        pylint_before=pylint_before,
        pylint_after=pylint_after,
        xenon_rank_before=xenon_before,
        xenon_rank_after=xenon_after,
    )
    return metrics.to_dict()


def list_quality_files(task: dict[str, Any]) -> list[str]:
    """
    Liste les fichiers .py à mesurer pour la dimension qualité.

    Rétrocompat stricte :
        Retourne [] si `expected.quality` n'est pas défini dans
        la tâche. Cela désactive la mesure (et donc la dimension
        QUALITY du scorer).

    Priorité :
        1. expected.quality.files
        2. [] (pas de fallback sur initial_files)
    """
    expected = task.get("expected")
    if not isinstance(expected, dict):
        return []

    quality = expected.get("quality")
    if not isinstance(quality, dict):
        return []

    files = quality.get("files")
    if isinstance(files, list) and files:
        return [str(f) for f in files if f]

    return []


# ---------------------------------------------------------------------------
# HELPERS INTERNES
# ---------------------------------------------------------------------------


def _get_tool(tools: Any, name: str) -> Any:
    """Récupère un tool par nom depuis le gestionnaire."""
    if tools is None:
        return None

    getter = getattr(tools, "get", None)
    if callable(getter):
        try:
            return getter(name)
        except Exception:  # noqa: BLE001 — pylint: disable=broad-except
            return None

    return None


async def _run_pylint(tool: Any, path: str) -> Optional[float]:
    """Exécute run_pylint sur un fichier, retourne le score [0, 10]."""
    try:
        result = await tool.run(path=path)
    except Exception as exc:  # noqa: BLE001
        logger.warning(
            "⚠️ [Quality] run_pylint(%s) crashed: %s", path, exc,
        )
        return None

    if not getattr(result, "success", False):
        return None

    output = getattr(result, "output", None)
    if not isinstance(output, dict):
        return None

    score = output.get("score")
    if isinstance(score, (int, float)):
        return float(score)
    return None


async def _run_xenon(tool: Any, path: str) -> Optional[str]:
    """Exécute run_xenon, retourne le rang max (A-F) du fichier."""
    try:
        result = await tool.run(path=path)
    except Exception as exc:  # noqa: BLE001
        logger.warning(
            "⚠️ [Quality] run_xenon(%s) crashed: %s", path, exc,
        )
        return None

    if not getattr(result, "success", False):
        return None

    output = getattr(result, "output", None)
    if not isinstance(output, dict):
        return None

    rank = output.get("max_rank") or output.get("rank")
    if isinstance(rank, str):
        return rank
    return None


def _max_rank(ranks: list[str]) -> Optional[str]:
    """Retourne le rang max (le plus mauvais) : F > E > ... > A."""
    order = "ABCDEF"
    valid = [r for r in ranks if r in order]
    if not valid:
        return None
    return max(valid, key=order.index)
