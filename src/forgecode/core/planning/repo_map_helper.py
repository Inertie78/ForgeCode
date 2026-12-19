# core/planning/repo_map_helper.py

"""Helper Repo Map pour AutonomousPlanner.

Extrait de ``autonomous_planner.py`` pour alléger le planner et
isoler la construction du texte Repo Map dans une fonction pure,
testable sans LLM.

Contrat :

- ``build_repo_map_text(analyses, summary, budget_tokens) -> str``
- **Fail-safe** : retourne ``""`` en cas d'erreur (jamais d'exception)
- **Une seule passe** : réutilise les ``FileAnalysis`` et le
  ``DependencyGraph`` déjà calculés par
  ``build_project_summary_with_analyses``
"""

from __future__ import annotations

from forgecode.core.indexer import FileAnalysis, ProjectSummary
from forgecode.core.logger import LoggerManager

logger = LoggerManager.get_logger(__name__)


def build_repo_map_text(
    analyses: list[FileAnalysis],
    summary: ProjectSummary,
    *,
    budget_tokens: int = 2000,
) -> str:
    """Construit le texte Repo Map (fail-safe).

    Args:
        analyses: Les ``FileAnalysis`` (chemins root-relative),
            typiquement issus de ``build_project_summary_with_analyses``.
        summary: Le ``ProjectSummary`` (fournit ``root`` et
            ``dependencies_internal`` pour le graphe d'imports).
        budget_tokens: Budget tokens de la Repo Map.

    Returns:
        Le texte Repo Map (prompt-ready), ou ``""`` en cas d'échec.

    Example:
        >>> summary, analyses = build_project_summary_with_analyses(root)
        >>> text = build_repo_map_text(analyses, summary)
    """
    try:
        from forgecode.core.repo_map import (
            render_text,
            select_symbols,
        )
        from forgecode.core.repo_map.graph import build_repo_map_graph
        from forgecode.core.repo_map.pagerank import pagerank

        graph = build_repo_map_graph(
            analyses, summary.dependencies_internal
        )
        scores = pagerank(graph.nodes, graph.import_edges())
        repo_map = select_symbols(
            summary.root,
            graph,
            scores,
            budget_tokens=budget_tokens,
        )
        return render_text(repo_map)
    except Exception as exc:  # noqa: BLE001 — boundary
        logger.warning("repo_map_helper failed: %s", exc)
        return ""


__all__ = ["build_repo_map_text"]
